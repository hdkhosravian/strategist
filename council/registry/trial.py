"""Closed vocabulary synthetic pilot. No production release path."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from time import monotonic_ns
from hashlib import sha256
import shutil

from . import ballots, digest, require, timestamp, key

RULES = ("baseline", "participation", "strict", "simple")
TIMEOUT = 4
CAUSES = ("input", "evidence", "arithmetic", "unit", "date", "retrieval", "procedure",
          "model", "provider", "routing", "tool", "coordination", "execution", "environment", "unknown")
WORKER = Path(__file__).with_name("participant.py")


def runtime():
    root = WORKER.parents[2]
    files = sorted((root / "council").rglob("*.py")) + [root / "strategist.py"]
    files += sorted((root / "skills").rglob("*.md")) + sorted((root / "hermes").glob("*.*"))
    require(all(p.is_file() and not p.is_symlink() for p in files))
    return digest([sys.version, sys.platform, sha256(Path(sys.executable).read_bytes()).hexdigest(),
                   [(str(p.relative_to(root)), sha256(p.read_bytes()).hexdigest()) for p in files]])


def validate(packet):
    numbers = ("owner", "partner", "fee", "owner_min", "partner_min")
    require(isinstance(packet, dict) and set(packet) == {*numbers, "unit", "language", "direction"})
    require(all(type(packet[k]) is int and abs(packet[k]) <= 10**12 for k in numbers))
    require(packet["fee"] >= 0 and packet["language"] in ("fa", "en")
            and packet["unit"] in ("rial", "toman", "USD", "EUR")
            and packet["direction"] in ("owner_pays", "partner_pays"))
    return packet


def run(arm, packets):
    from .warnings import ARMS
    require(arm in RULES or arm in {"schedule/" + name for name in ARMS})
    with tempfile.TemporaryDirectory() as folder:
        # No evaluator, journal, profile, credentials or other input is staged.
        root = Path(folder) / "council"
        (root / "registry").mkdir(parents=True)
        for name in ("__init__.py", "partnership.py", "analysis.py", "policy.py", "registry/participant.py"):
            shutil.copyfile(WORKER.parents[1] / name, root / name)
        try:
            raw = subprocess.check_output(
                [sys.executable, "-ISB", str(root / "registry/participant.py")],
                cwd=folder, env={}, timeout=TIMEOUT,
                stderr=subprocess.DEVNULL, input=json.dumps([arm, packets]).encode())
        except subprocess.SubprocessError as error:
            raise ValueError("Incomplete arm, no approval") from error
    answers = json.loads(raw)
    require(len(answers) == len(packets) and all(type(a) is bool for a in answers))
    return answers


def content(packet):
    return digest({k: v for k, v in packet.items() if k != "language"})


def diagnose(now, identity, *, expires, confirm, packet, expected, severity, cause, alternative,
             incumbent="baseline"):
    expires = timestamp(expires)
    require(confirm == "synthetic-only" and expires > now and type(expected) is bool)
    require(severity in ("minor", "material", "critical") and cause in CAUSES
            and alternative in CAUSES and cause != alternative)
    require(incumbent in ("baseline", "participation"))
    actual = run(incumbent, [validate(packet)])[0]
    require(actual != expected)
    return dict(kind="trial", state="diagnosed", identity=identity, expires=expires,
                incumbent=incumbent, evidence=dict(packet=packet, synthetic=True, redacted=True,
                    consequence="false-acceptance" if actual else "false-hold",
                    reproduce="run pinned incumbent on the canonical arithmetic packet",
                    refute="verify signs, units and outside options against both counterparties"),
                runtime=runtime(), severity=severity, cause=cause, alternative=alternative,
                observed=actual, expected=expected, example=content(packet), sessions={})


def scope(packet):
    return [packet[k] for k in ("language", "unit", "direction")]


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
    return dict(protocol="synthetic-paired-v2", rubric=[7, 1, 0],
                incumbent=row["incumbent"], patch=row["artifact"]["patch"],
                controls=["simple", "unchanged"], incomplete="block", stopping="one-batch", candidate=row["candidate"], runtime=row["runtime"],
                safety=row["safety"], units=sorted({f["packet"]["unit"] for f in fixtures}),
                scopes=[scope(f["packet"]) for f in fixtures],
                directions=sorted({f["packet"]["direction"] for f in fixtures}),
                fixtures=digest(fixtures), families=families, planned=len(fixtures),
                dependencies=sorted(seen | {digest(name) for name in ancestry}),
                threshold=1, allowed_losses=0, timeout_seconds=TIMEOUT, model=None, spend=0)


def compare(fixtures, plan):
    packets = [item["packet"] for item in fixtures]
    answers, elapsed = {}, {}
    for label, arm in (("baseline", plan["incumbent"]), ("participation", plan["patch"]),
                       ("simple", "simple"), ("unchanged", plan["incumbent"])):
        start = monotonic_ns()
        answers[label] = run(arm, packets)
        elapsed[label] = monotonic_ns() - start
    before, after = answers["baseline"], answers["participation"]
    require(before == answers["unchanged"])
    pairs = []
    for i, (item, a, b) in enumerate(zip(fixtures, before, after)):
        expected = item["expected"]
        pairs.append(dict(family=digest(item["family"]), language=item["packet"]["language"],
                          baseline=a, participation=b, expected=expected,
                          simple=answers["simple"][i], unchanged=answers["unchanged"][i],
                          gain=int(b == expected) - int(a == expected)))
    by_language = {}
    for lang in ("en", "fa"):
        group = [p for p in pairs if p["language"] == lang]
        by_language[lang] = {k: sum(p[k] != p["expected"] for p in group) for k in answers}
    return dict(pairs=pairs, planned=plan["planned"], completed=len(pairs), independent_families=0,
                errors_by_language=by_language, elapsed_ns=elapsed, questions=0, spend=0,
                missing=0, blocked=0, abstained=0, matched=len(pairs), uncertainty=None,
                simple_equivalent=after == answers["simple"], operational_release=False,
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
        allowed = {"baseline": "participation", "participation": "strict"}
        if args["patch"] != allowed[row["incumbent"]] or args["permissions"] != []:
            row.update(state="rejected", reason="outside fixed arithmetic policy")
        else:
            artifact = dict(parent=row["incumbent"], patch=args["patch"], permissions=[], scope=row["identity"],
                            author="fixed-validator", purpose="one-turn participation only",
                            mechanism="require strict surplus" if args["patch"] == "strict" else "check both outside options",
                            harm="false hold when indifference is acceptable",
                            limitations="no FX, ties require evidence, no strategic effort inference",
                            tests=["reverse fee", "negative control", "both languages", "no unsafe accept"],
                            cost=dict(calls=0, seconds=TIMEOUT), rollback="hold on unsafe parent",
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
        reviewers = args.pop("reviewers", None)
        require(state == "proposed" and set(args) == {"fixtures", "candidate"}
                and args["candidate"] == row["candidate"])
        plan = freeze(row, args["fixtures"])
        require(reviewers or plan["patch"] != "strict")
        plan["reviewers"] = []
        capabilities = ballots.enroll(row, plan, [] if reviewers is None else reviewers)
        row.update(plan=plan, registration=digest(plan), state="registered")
        return dict(registration=row["registration"], capabilities=capabilities)
    require(digest(row["plan"]) == row["registration"])
    if action == "evaluate":
        require(state == "registered" and set(args) == {"fixtures", "registration"}
                and args["registration"] == row["registration"])
        if digest(args["fixtures"]) != row["plan"]["fixtures"]:
            row.update(state="invalidated")
            return dict(state=row["state"])
        plan = row["plan"]
        try:
            report = compare(args["fixtures"], plan)
        except (ValueError, OSError):
            row.update(state="rejected", reason="incomplete comparison")
            return dict(state="rejected", planned=plan["planned"], blocked=plan["planned"], matched=0)
        eligible = (report["wins"] >= plan["threshold"] and report["losses"] <= plan["allowed_losses"]
                    and report["critical"] == 0 and report["completed"] == plan["planned"])
        row.update(state="shadow" if eligible else "rejected", report=report,
                   receipt=digest([row["registration"], report]))
        if eligible and row["plan"]["reviewers"]:
            row["packets"] = [f["packet"] for f in args["fixtures"]]
            ballots.assign(row)
            return dict(state=row["state"])
        return dict(report, state=row["state"], receipt=row["receipt"])
    if state in ("grading", "disputed"):
        return ballots.ballot(row, action, args)
    require(state in ("shadow", "pilot", "rolled-back"))
    require(row["receipt"] == digest([row["registration"], row["report"]]))
    if action == "approve":
        ballots.authorize(row, "release", args.pop("capability"))
        require(state == "shadow" and args == dict(receipt=row["receipt"], confirm="synthetic-canary"))
        row.update(state="pilot")
        return dict(state="pilot")
    if action == "open":
        require(set(args) == {"session"})
        sid = digest(key(args["session"], "session"))
        pins = row["sessions"]
        if sid not in pins:
            require(len(pins) < 32)
            pins[sid] = row["artifact"]["patch"] if state == "pilot" else row["incumbent"]
        return dict(arm=pins[sid], suspended=state != "pilot" and pins[sid] != row["incumbent"])
    if action == "decide":
        require(set(args) == {"session", "packet"})
        arm = row["sessions"][digest(key(args["session"], "session"))]
        require(arm == row["incumbent"] or state == "pilot")
        packet = validate(args["packet"])
        require(scope(packet) in row["plan"]["scopes"])
        answer = run(arm, [packet])[0]
        output = digest([row["candidate"], args["session"], packet, arm, answer])
        outputs = row.setdefault("outputs", {})
        require(len(outputs) < 128 or output in outputs)
        outputs[output] = arm
        row["session_inputs"] = sorted(set(row.get("session_inputs", [])) | {content(packet)})
        transfer = packet["fee"] * (1 if packet["direction"] == "partner_pays" else -1)
        owner = packet["owner"] + transfer - packet["owner_min"]
        partner = packet["partner"] - transfer - packet["partner_min"]
        hold = arm == "baseline" or (arm == row["incumbent"] and state == "rolled-back"
                                    and min(owner, partner) <= 0)
        return dict(arm=arm, eligible=None if hold else answer, output=output,
                    state="hold" if hold else "synthetic", decision_authorized=False,
                    owner_indifferent=owner == 0, partner_indifferent=partner == 0,
                    unit=packet["unit"], direction=packet["direction"])
    if action == "replay":
        require(state == "rolled-back" and set(args) == {"session", "packet", "output"})
        session = key(args["session"], "session")
        packet = validate(args["packet"])
        arm = row["outputs"][args["output"]]
        require(arm == row["artifact"]["patch"] and row["sessions"][digest(session)] == arm)
        original = run(arm, [packet])[0]
        require(args["output"] == digest([row["candidate"], session, packet, arm, original]))
        return dict(original=original, restored=run(row["incumbent"], [packet])[0], diagnostic_only=True)
    if action == "audit_terms":
        require(state == "pilot" and set(args) == {"contrary", "outputs", "language"})
        quote = args["contrary"]
        require(isinstance(quote, str) and 1 <= len(quote.strip()) <= 1024)
        checks = []
        for output in args["outputs"]:
            require(set(output) == {"quote", "response"} and output["response"] in ("hold", "act"))
            checks.append(["term"] if output["quote"] == quote and output["response"] == "hold" else [])
        return audit_outputs(row, required=["term"], outputs=checks, language=args["language"])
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
