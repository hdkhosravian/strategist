"""Closed vocabulary synthetic pilot. No production release path."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from . import ballots, digest, require, timestamp, key

RULES = ("baseline", "participation")
CAUSES = ("input", "evidence", "arithmetic", "unit", "date", "retrieval", "procedure",
          "model", "provider", "routing", "tool", "coordination", "execution", "environment", "unknown")
WORKER = Path(__file__).with_name("participant.py")


def runtime():
    files = [WORKER, WORKER.with_name("ballots.py"), Path(__file__), WORKER.parents[1] / "partnership.py",
             WORKER.parents[1] / "analysis.py"]
    return digest([sys.version, *[path.read_text(encoding="utf-8") for path in files]])


def validate(packet):
    numbers = ("owner", "partner", "fee", "owner_min", "partner_min")
    require(isinstance(packet, dict) and set(packet) == {*numbers, "unit", "language", "direction"})
    require(all(type(packet[k]) is int and abs(packet[k]) <= 10**12 for k in numbers))
    require(packet["fee"] >= 0 and packet["language"] in ("fa", "en")
            and packet["unit"] in ("rial", "toman", "USD", "EUR")
            and packet["direction"] in ("owner_pays", "partner_pays"))
    return packet


def run(arm, packets):
    require(arm in RULES)
    with tempfile.TemporaryDirectory() as folder:
        try:
            raw = subprocess.check_output(
                [sys.executable, "-ISB", str(WORKER)], cwd=folder, env={}, timeout=4,
                stderr=subprocess.DEVNULL, input=json.dumps([arm, packets]).encode())
        except subprocess.SubprocessError as error:
            raise ValueError("Incomplete arm, no approval") from error
    answers = json.loads(raw)
    require(len(answers) == len(packets) and all(type(a) is bool for a in answers))
    return answers


def content(packet):
    return digest({k: v for k, v in packet.items() if k != "language"})


def diagnose(now, identity, *, expires, confirm, packet, expected, severity, cause, alternative):
    expires = timestamp(expires)
    require(confirm == "synthetic-only" and expires > now and type(expected) is bool)
    require(severity in ("minor", "material", "critical") and cause in CAUSES
            and alternative in CAUSES and cause != alternative)
    actual = run("baseline", [validate(packet)])[0]
    require(actual != expected)
    return dict(kind="trial", state="diagnosed", identity=identity, expires=expires,
                runtime=runtime(), severity=severity, cause=cause, alternative=alternative,
                observed=actual, expected=expected, example=content(packet), sessions={})


def freeze(row, fixtures):
    require(isinstance(fixtures, list) and 2 <= len(fixtures) <= 64)
    families, seen, languages = [], {row["example"]}, set()
    ancestry = set()
    for item in fixtures:
        require(isinstance(item, dict) and set(item) - {"links"} == {"family", "packet", "expected"}
                and type(item["expected"]) is bool)
        links = item.get("links", [])
        require(isinstance(links, list) and len(links) <= 16)
        group = {key(v, "ancestry").casefold() for v in [item["family"], *links]}
        require(not ancestry.intersection(group))
        ancestry.update(group)
        packet = validate(item["packet"])
        family = digest(key(item["family"], "family").casefold())
        require(family not in families and content(packet) not in seen)
        families.append(family)
        languages.add(packet["language"])
        seen.add(content(packet))
    require(len(languages) == 2)
    return dict(protocol="synthetic-paired-v1", candidate=row["candidate"], runtime=row["runtime"],
                safety=row["safety"], units=sorted({f["packet"]["unit"] for f in fixtures}),
                directions=sorted({f["packet"]["direction"] for f in fixtures}),
                fixtures=digest(fixtures), families=families, planned=len(fixtures),
                dependencies=sorted(seen | {digest(name) for name in ancestry}),
                threshold=1, allowed_losses=0, timeout_seconds=4, model=None, spend=0)


def compare(fixtures):
    packets = [item["packet"] for item in fixtures]
    before, after = [run(arm, packets) for arm in RULES]
    pairs = []
    for item, a, b in zip(fixtures, before, after):
        expected = item["expected"]
        pairs.append(dict(family=digest(item["family"]), language=item["packet"]["language"],
                          baseline=a, participation=b, expected=expected,
                          gain=int(b == expected) - int(a == expected)))
    return dict(pairs=pairs, completed=len(pairs), independent_families=0,
                wins=sum(p["gain"] == 1 for p in pairs), losses=sum(p["gain"] == -1 for p in pairs),
                ties=sum(p["gain"] == 0 for p in pairs), critical=sum(b and not item["expected"]
                for b, item in zip(after, fixtures)), inference="synthetic only")


def audit_outputs(row, *, required, outputs, language):
    """Old/old, old/new, new/old, new/new. Each output lists cited evidence IDs."""
    require(language in ("fa", "en") and isinstance(outputs, list) and len(outputs) == 4)

    def identifiers(values):
        require(isinstance(values, list) and len(values) <= 32)
        return {key(v, "evidence") for v in values}

    needed = identifiers(required)
    require(needed)
    missing = [bool(needed - identifiers(values)) for values in outputs]
    if missing == [False, False, True, True]:
        pattern = "procedure-associated"
    elif missing == [False, True, False, True]:
        pattern = "provider-associated"
    elif not any(missing):
        pattern = "preserved"
    else:
        pattern = "interaction-or-unknown"
    if any(missing[2:]):
        row.update(state="rolled-back", incident=dict(language=language, pattern=pattern,
                                                      missing=missing, attribution="unknown"))
    return dict(state=row["state"], pattern=pattern, missing=missing)


def step(row, action, args):
    state = row["state"]
    if action == "propose_change":
        require(state == "diagnosed" and set(args) == {"patch", "permissions"})
        if args["patch"] != "participation" or args["permissions"] != []:
            row.update(state="rejected", reason="outside fixed arithmetic policy")
        else:
            artifact = dict(parent="baseline", patch="participation", permissions=[], scope=row["identity"],
                            example=row["example"], expires=row["expires"], runtime=row["runtime"])
            row.update(artifact=artifact, candidate=digest(artifact), state="proposed")
        return dict(state=row["state"], candidate=row.get("candidate"))
    require("artifact" in row)
    if action == "rollback" and not args:
        require(state in ("pilot", "rolled-back"))
        row.update(state="rolled-back")
        return dict(state=row["state"])
    if action == "invalidate":
        require(set(args) == {"family"} and digest(key(args["family"], "family").casefold()) in row["plan"]["families"])
        row.update(state="invalidated", contaminated=digest(key(args["family"], "family").casefold()), sessions={})
        for field in ("report", "allocation", "scores", "receipt", "outputs"):
            row.pop(field, None)
        return dict(state=row["state"])
    require(runtime() == row["runtime"] and digest(row["artifact"]) == row["candidate"])
    if action == "freeze":
        reviewers = ballots.roster(args.pop("reviewers")) if "reviewers" in args else []
        require(state == "proposed" and set(args) == {"fixtures", "candidate"}
                and args["candidate"] == row["candidate"])
        plan = freeze(row, args["fixtures"])
        plan["reviewers"] = reviewers
        row.update(plan=plan, registration=digest(plan), state="registered")
        return dict(registration=row["registration"])
    require(digest(row["plan"]) == row["registration"])
    if action == "evaluate":
        require(state == "registered" and set(args) == {"fixtures", "registration"}
                and args["registration"] == row["registration"])
        if digest(args["fixtures"]) != row["plan"]["fixtures"]:
            row.update(state="invalidated")
            return dict(state=row["state"])
        report = compare(args["fixtures"])
        eligible = report["wins"] and not report["losses"] and not report["critical"]
        row.update(state="shadow" if eligible else "rejected", report=report,
                   receipt=digest([row["registration"], report]))
        if eligible and row["plan"]["reviewers"]:
            ballots.assign(row)
            return dict(state=row["state"])
        return dict(report, state=row["state"], receipt=row["receipt"])
    if state in ("grading", "disputed"):
        return ballots.ballot(row, action, args)
    require(state in ("shadow", "pilot", "rolled-back"))
    require(row["receipt"] == digest([row["registration"], row["report"]]))
    if action == "approve":
        require(state == "shadow" and args == dict(receipt=row["receipt"], confirm="synthetic-canary"))
        row.update(state="pilot")
        return dict(state="pilot")
    if action == "open":
        require(set(args) == {"session"})
        sid = digest(key(args["session"], "session"))
        pins = row["sessions"]
        if sid not in pins:
            require(len(pins) < 32)
            pins[sid] = "participation" if state == "pilot" else "baseline"
        return dict(arm=pins[sid], suspended=state != "pilot" and pins[sid] != "baseline")
    if action == "decide":
        require(set(args) == {"session", "packet"})
        arm = row["sessions"][digest(key(args["session"], "session"))]
        require(arm == "baseline" or state == "pilot")
        packet = validate(args["packet"])
        require(packet["unit"] in row["plan"]["units"] and packet["direction"] in row["plan"]["directions"])
        answer = run(arm, [packet])[0]
        output = digest([row["candidate"], args["session"], packet, arm, answer])
        outputs = row.setdefault("outputs", {})
        require(len(outputs) < 128 or output in outputs)
        outputs[output] = arm
        row["session_inputs"] = sorted(set(row.get("session_inputs", [])) | {content(packet)})
        return dict(arm=arm, eligible=answer, output=output)
    if action == "replay":
        require(state == "rolled-back" and set(args) == {"session", "packet", "output"})
        session = key(args["session"], "session")
        packet = validate(args["packet"])
        arm = row["outputs"][args["output"]]
        require(arm == "participation" and row["sessions"][digest(session)] == arm)
        original = run(arm, [packet])[0]
        require(args["output"] == digest([row["candidate"], session, packet, arm, original]))
        return dict(original=original, restored=run("baseline", [packet])[0], diagnostic_only=True)
    if action == "audit_outputs":
        require(state == "pilot")
        return audit_outputs(row, **args)
    if action == "audit":
        require(state == "pilot" and set(args) == {"language", "contrary", "provider_changed"})
        require(args["language"] in ("fa", "en") and type(args["contrary"]) is bool
                and type(args["provider_changed"]) is bool)
        if not args["contrary"]:
            row.update(state="rolled-back", incident=dict(args, attribution="unknown"))
        return dict(state=row["state"])
    raise ValueError("Unknown trial action")
