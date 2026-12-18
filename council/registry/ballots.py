"""One-use synthetic assessments. The coordinator distributes bearer secrets offline."""
from secrets import token_hex, SystemRandom, compare_digest

from . import digest, key, require


def enroll(row, plan, names):
    require(isinstance(names, list) and len(names) in (0, 3))
    labels = [key(n, "reviewer").casefold() for n in names]
    require(len(set(labels)) == len(names) and not set(labels) & {"release", "author", "coordinator"})
    plan["reviewers"] = [digest(n) for n in labels]
    secrets = {n: token_hex(32) for n in [*names, "release"]}
    plan["credentials"] = {digest(n.casefold()): digest([row["identity"], n.casefold(), token])
                           for n, token in secrets.items()}
    return secrets


def authorize(row, name, token):
    name = key(name, "reviewer").casefold()
    expected = row["plan"]["credentials"][digest(name)]
    require(compare_digest(expected, digest([row["identity"], name, key(token, "capability")])))
    return digest(name)


def assign(row):
    row.update(state="grading", scores={}, allocation={})
    for who in row["plan"]["reviewers"]:
        allocation = row["allocation"][who] = {}
        for i in range(len(row["report"]["pairs"])):
            for arm in ("baseline", "participation", "simple", "unchanged"):
                allocation[token_hex(16)] = [i, arm]


def ballot(row, action, args):
    who = authorize(row, args.pop("reviewer"), args.pop("capability"))
    first, second, judge = row["plan"]["reviewers"]
    require(who in ((first, second) if row["state"] == "grading" else (judge,)))
    allocation = row["allocation"][who]
    require(who not in row["scores"])
    if action == "ballot":
        require(not args)
        packets = [dict(token=token, packet=row["packets"][i], answer=row["report"]["pairs"][i][arm])
                   for token, (i, arm) in allocation.items()]
        SystemRandom().shuffle(packets)
        return dict(packets=packets)
    require(action == "grade" and set(args) == {"scores"})
    scores = args["scores"]
    require(isinstance(scores, dict) and scores.keys() == allocation.keys())
    normalized = {}
    for token, marks in scores.items():
        require(isinstance(marks, list) and len(marks) == 5 and type(marks[-1]) is bool)
        require(all(type(x) is int and 0 <= x <= 2 for x in marks[:4]))
        i, arm = allocation[token]
        normalized[f"{i}/{arm}"] = marks
    votes = row["scores"]
    votes[who] = normalized
    if first in votes and second in votes:
        if votes[first] != votes[second] and judge not in votes:
            row.update(state="disputed")
        else:
            veto = any(m[-1] for vote in votes.values() for m in vote.values())
            passed = all(min(m[:4]) > 0 and sum(m[:4]) >= 7 for item, m in normalized.items()
                         if item.endswith("/participation"))
            row.update(state="shadow" if passed and not veto else "rejected")
            row["report"].update(grade_digest=digest(votes), safety_veto=veto)
            row["receipt"] = digest([row["registration"], row["report"]])
            for field in ("packets", "allocation"):
                del row[field]
    return dict(state=row["state"], receipt=row["receipt"] if row["state"] == "shadow" else None)
