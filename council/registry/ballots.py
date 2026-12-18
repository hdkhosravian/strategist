"""Owner-coordinated synthetic grading. Reviewer labels are not credentials."""
from secrets import token_hex, SystemRandom

from . import digest, key, require


def roster(names):
    require(isinstance(names, list) and len(names) == 3)
    ids = [digest(key(n, "reviewer")) for n in names]
    require(len(set(ids)) == 3)
    return ids


def assign(row):
    row.update(state="grading", scores={}, allocation={})
    for i in range(len(row["report"]["pairs"])):
        for arm in ("baseline", "participation"):
            row["allocation"][token_hex(16)] = [i, arm]


def ballot(row, action, args):
    who = digest(key(args.pop("reviewer"), "reviewer"))
    first, second, judge = row["plan"]["reviewers"]
    require(who in ((first, second) if row["state"] == "grading" else (judge,)))
    allocation = row["allocation"]
    if action == "ballot":
        require(set(args) == {"fixtures"} and digest(args["fixtures"]) == row["plan"]["fixtures"])
        packets = [dict(token=token, packet=args["fixtures"][i]["packet"],
                        answer=row["report"]["pairs"][i][arm])
                   for token, (i, arm) in allocation.items()]
        SystemRandom().shuffle(packets)
        return dict(packets=packets)
    require(action == "grade" and set(args) == {"scores"} and who not in row["scores"])
    scores = args["scores"]
    require(isinstance(scores, dict) and scores.keys() == allocation.keys())
    for marks in scores.values():
        require(isinstance(marks, list) and len(marks) == 5 and type(marks[-1]) is bool)
        require(all(type(x) is int and 0 <= x <= 2 for x in marks[:4]))
    votes = row["scores"]
    votes[who] = scores
    if first in votes and second in votes:
        if votes[first] != votes[second] and judge not in votes:
            row.update(state="disputed")
        else:
            veto = any(m[-1] for vote in votes.values() for m in vote.values())
            passed = all(min(m[:4]) > 0 and sum(m[:4]) >= 7 for token, m in scores.items()
                         if allocation[token][1] == "participation")
            row.update(state="shadow" if passed and not veto else "rejected")
            row["report"].update(grade_digest=digest(votes), safety_veto=veto)
            row["receipt"] = digest([row["registration"], row["report"]])
    return dict(state=row["state"], receipt=row["receipt"] if row["state"] == "shadow" else None)
