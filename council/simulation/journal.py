"""Private scenario receipts. Replay needs the original operator-held plan."""

from hashlib import sha256
import hmac
import json
from secrets import token_hex
from time import monotonic

from .. import decision, jobs, mandate, revocations, settlement
from ..policy import key, require_save
from .market import timestamp, currency
from . import customers, engine

SCHEMA = (
    """CREATE TABLE scenarios (
        id TEXT PRIMARY KEY, case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
        version INTEGER NOT NULL, created TEXT NOT NULL, expires TEXT NOT NULL,
        binding TEXT NOT NULL, secret TEXT NOT NULL, closed TEXT
    )""",
    """CREATE TABLE scenario_turns (
        scenario TEXT NOT NULL REFERENCES scenarios(id) ON DELETE CASCADE,
        turn INTEGER NOT NULL, recorded TEXT NOT NULL, digest TEXT NOT NULL,
        PRIMARY KEY(scenario,turn)
    )""",
    "PRAGMA user_version=17",
)
POLICY = "local-market/4"


def historical_digest(paths, plan):
    """Verify v3 receipt bytes only. Never return the old demand proxy as retention."""
    legacy = {}
    for world, branches in paths.items():
        legacy[world] = {}
        for action, result in branches.items():
            old = dict(result)
            # v3 serialized the event list in input order. The v4 projection
            # allocates shared reserves in date order. Never reorder its output.
            flows = plan["worlds"][world]["cash"]["flows"]
            order = {f["id"]: i for i, f in enumerate(flows)}
            events = sorted(result["finance"]["events"], key=lambda e: order[e["id"]])
            old["finance"] = dict(result["finance"], events=events)
            old.pop("platform_in_payoff")
            old["retained"] = old.pop("final_requested")
            if old["payoff"] is None:
                old["payoff"] = old["retained"]
                old["blocked"] = [v for v in old["blocked"] if v != "missing_renewal_cohort"]
            legacy[world][action] = old
    return digest(legacy)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return sha256(canonical(value)).hexdigest()


def authority(store, case, plan, now):
    db, ref = store.db, case["id"]
    cutoff = timestamp(plan["cutoff"])
    if not case["created"] <= cutoff <= now:
        raise ValueError("Check scenario knowledge time")
    owner = mandate._current(db, case)
    if owner and (
        owner["version"] != case["version"]
        or owner["mode"] != "private"
        or owner["recorded"] > now
        or owner["objective"] != plan["objective"]
    ):
        raise ValueError("Reconfirm a current private objective")
    weekly = None
    if (
        decision.protected(db, ref)
        or db.execute("SELECT 1 FROM weekly_limits WHERE case_id=?", (ref,)).fetchone()
    ):
        weekly = decision.handle(db, case, now, action="status", if_version=case["version"])
    view = store._view("view", now, case_id=ref)
    if view.get("corrections_missing"):
        raise ValueError("Recover missing corrections")
    active = {n["note_id"]: n for n in view["notes"]}
    notes = {}
    for row in db.execute(
        """SELECT source_id,note_id FROM memory_sources WHERE case_id=?
                           AND state='admitted' AND origin='observed'""",
        (ref,),
    ):
        n = active.get(row["note_id"])
        if (
            n
            and n["kind"] == "observation"
            and n["mechanism"] == "scenario"
            and n["recorded"] <= cutoff
        ):
            notes[row["source_id"]] = n
    if "customers" in plan:
        customers.permissions(db, ref, plan["customers"], cutoff, now)
    entries = settlement._entries(db, ref)
    terms = settlement._active(entries, cutoff, active)
    rules = [r for r in terms if r["kind"] == "notice"]
    dependencies = {r["evidence"] for r in terms}
    expiries = [
        n["valid_until"]
        for k, n in active.items()
        if (k in dependencies or n["kind"] == "constraint") and n["valid_until"]
    ]
    veto = []
    if weekly and weekly["violations"]:
        veto.append("weekly")
    if any(n["kind"] == "constraint" for n in active.values()):
        veto.append("review_constraints")
    if any(r["recorded"] > cutoff for r in entries):
        veto.append("later_settlement_evidence")
    if entries and settlement.handle(store, case, now, action="review")["review_required"]:
        veto.append("settlement")
    constraints = sorted(
        (n["note_id"], n["version"]) for n in active.values() if n["kind"] == "constraint"
    )
    return notes, rules, veto, [weekly, constraints], expiries


def _packets(row, paths):
    packets = []
    for state, options in paths.items():
        for action, result in options.items():
            turn = result["turns"][-1]
            for move in turn["moves"]:
                packet = dict(view=turn["views"][move["slot"]], move=move)
                data = canonical([row["id"], state, action, packet])
                packet["token"] = (
                    "sim-" + hmac.new(row["secret"].encode(), data, sha256).hexdigest()[:48]
                )
                packets.append(packet)
    return packets


def _rejections(expected, submissions):
    if not isinstance(submissions, list) or len(submissions) != len(expected):
        return ["incomplete_or_duplicate_batch"]
    allowed = {r["token"]: r for r in expected}
    errors = []
    for p in submissions:
        frozen = allowed.pop(p.get("token"), None) if isinstance(p, dict) else None
        if not frozen:
            errors.append("invalid_or_used_slot")
        elif canonical(frozen) != canonical(p):
            errors.append("changed_view_identity_clock_citation_or_quantity")
    return errors


def _close(db, row, now, reason):
    db.execute("UPDATE scenarios SET closed=? WHERE id=?", (reason, row["id"]))
    revocations.remember(db, "scenario-fence", row["case_id"], row["id"], now, row["version"])


def invalidate(db, case_id, now):
    # New observations and constraints need not have their own withdrawal marker.
    rows = db.execute(
        "SELECT * FROM scenarios WHERE case_id=? AND closed IS NULL", (case_id,)
    ).fetchall()
    for row in rows:
        _close(db, row, now, "case_changed")


def handle(store, case, now, *, action, if_version, plan, **args):
    try:
        if len(canonical([plan, args])) > 512000:
            raise ValueError("Reduce scenario size")
        return _operate(store, case, now, action, if_version, plan, args)
    except (
        ZeroDivisionError,
        TypeError,
        KeyError,
        AttributeError,
        OverflowError,
        IndexError,
        RecursionError,
    ):
        raise ValueError("Check private scenario inputs and bounds") from None


def _operate(store, case, now, action, version, plan, args):
    db, ref = store.db, case["id"]
    if type(version) is not int or version != case["version"]:
        raise ValueError("Stale scenario version")
    plan = dict(plan, unit=currency(plan["unit"]))
    if "customers" in plan:
        plan["customers"] = dict(plan["customers"], unit=currency(plan["customers"]["unit"]))
    deadline = monotonic() + 3
    dates = engine.validate(plan)
    row = None
    if action != "prepare":
        sid = key(args.pop("scenario_id"), "scenario_id")
        row = db.execute("SELECT * FROM scenarios WHERE id=? AND case_id=?", (sid, ref)).fetchone()
        if not row or row["closed"] or row["version"] != version:
            raise ValueError("Scenario unavailable")
        history = db.execute(
            "SELECT * FROM scenario_turns WHERE scenario=? ORDER BY turn", (sid,)
        ).fetchall()
        current = len(history)
        earliest = history[-1]["recorded"] if history else row["created"]
        if not earliest <= now < row["expires"]:
            _close(db, row, now, "expired")
            return jobs.RefusedJob("Scenario clock or consent expired")
    notes, rules, veto, limits, dependencies = authority(store, case, plan, now)
    views, audit = engine.signals(plan, dates, notes)
    def bind(policy):
        return digest([
            policy,
            ref,
            version,
            case["purpose"],
            case["scope"],
            plan,
            audit,
            rules,
            limits,
            veto,
            sorted(dependencies),
        ])
    binding = bind(POLICY)
    legacy = row is not None and row["binding"] == bind("local-market/3")
    if action == "prepare":
        require_save(args.pop("save_local"))
        expires = timestamp(args.pop("expires_at"))
        # A recorded expiry closes even a run whose local clock subsequently moves back.
        expiries = [notes[s["source_id"]]["valid_until"] for s in plan["signals"]]
        if "customers" in plan:
            expiries.append(timestamp(plan["customers"]["expires_at"]))
        expires = min([expires] + dependencies + [t for t in expiries if t])
        if expires <= now or args.pop("confirm") != "explore-local" or args:
            raise ValueError("Confirm private scenario and expiry")
        # Validate all branches before issuing a capability. Do not retain the projection.
        if "customers" in plan:
            customers.study(plan["customers"])
        engine.simulate(plan, dates, views, rules, deadline)
        if monotonic() > deadline or not now <= timestamp(store.clock().isoformat()) < expires:
            raise ValueError("Preparation exceeded consent or local budget")
        sid = "sim-" + token_hex(16)
        db.execute(
            "INSERT INTO scenarios VALUES(?,?,?,?,?,?,?,NULL)",
            (sid, ref, version, now, expires, binding, token_hex(32)),
        )
        return dict(
            scenario_id=sid,
            turn=0,
            expires_at=expires,
            policy=POLICY,
            authority="private_local_only",
            decision_authorized=False,
            blockers=veto,
        )
    if not legacy and binding != row["binding"]:
        raise ValueError("Scenario or current permissions changed")
    if action in ("cancel", "run", "simulate_step"):
        turn = args.pop("if_turn")
        if type(turn) is not int or turn != current:
            raise ValueError("Read the latest committed turn")
    if action == "cancel" and not args:
        _close(db, row, now, "cancelled")
        return dict(cancelled=True)
    if action not in ("run", "simulate_step", "inspect", "compare", "replay"):
        raise ValueError("Unknown scenario operation")
    if action != "simulate_step" and args or args.keys() - {"packets"}:
        raise ValueError("Unexpected scenario arguments")
    if action == "compare" and current != len(dates):
        raise ValueError("Complete the horizon first")
    target = {
        "run": len(dates),
        "simulate_step": current + 1,
        "inspect": min(current + 1, len(dates)),
    }.get(action, current)
    if not target or target > len(dates) or (action == "run" and target == current):
        raise ValueError("No such transition. Inspect the scenario")
    pending = []
    for t in range(1, target + 1):
        paths = engine.simulate(plan, dates[:t], views, rules, deadline)
        receipt = historical_digest(paths, plan) if legacy else digest(paths)
        if t <= current:
            if history[t - 1]["turn"] != t or history[t - 1]["digest"] != receipt:
                raise ValueError("Cannot reproduce committed transition")
        elif action != "inspect":
            pending.append((sid, t, receipt))
    packets = (
        _packets(row, paths) if target > current and action in ("inspect", "simulate_step") else []
    )
    # Historical receipts attest inventory, not the economics of an
    # unattributed return. Apply the safety veto after digest verification
    # so both v3 and v4 receipts stay reproducible.
    for options in paths.values():
        for branch in options.values():
            if any(t["returns"] and "reversals" not in t for t in branch["turns"]):
                branch["blocked"].append("unpriced_return")
    if action == "simulate_step":
        errors = _rejections(packets, args.get("packets"))
        if errors:
            return dict(rejected=errors, turn=current, committed=False)
    if action == "inspect":
        result = dict(turn=current, packets=packets, complete=current == len(dates))
    else:
        result = dict(
            turn=target,
            paths=paths if action != "compare" else None,
            provenance=audit,
            rejected=[],
            assumptions=dict(
                unknowns=plan["unknowns"],
                policies=POLICY, receipt_policy="local-market/3" if legacy else POLICY,
                calendar="UTC",
                unit=plan["unit"],
                simultaneous="sealed_requests",
            ),
            complete=target == len(dates),
        )
        if result["complete"]:
            if "customers" in plan:
                result["customers"] = customers.study(plan["customers"])
            result["comparison"] = engine.compare(plan, paths, case["language"], veto)
    # Recheck after the computation inside the writer transaction. No partial batches.
    end = timestamp(store.clock().isoformat())
    if not now <= end < row["expires"] or monotonic() > deadline:
        _close(db, row, end, "expired")
        return jobs.RefusedJob("Time budget or scenario permission expired")
    latest = authority(store, case, plan, end)
    if (notes, rules, veto, limits, dependencies) != latest:
        _close(db, row, end, "stale")
        return jobs.RefusedJob("Scenario dependency expired")
    for run, t, receipt in pending:
        db.execute("INSERT INTO scenario_turns VALUES(?,?,?,?)", (run, t, end, receipt))
        revocations.remember(db, "scenario-fence", ref, run, end, version)
    return dict(
        result,
        scenario_id=sid,
        level="Exploratory",
        decision_authorized=False,
        generated=True,
        model_calls=0,
        pruned=0,
    )
