"""Protected case-local dependencies, independent of expiring experiment payloads."""
from collections import defaultdict
import hmac
import json

from .. import revocations
from . import digest, require


def inputs(row):
    plan = row.get("plan", {})
    values = set(plan.get("dependencies", ())) | set(plan.get("families", ()))
    if "example" in row:
        values.add(row["example"])
    if row.get("kind") in ("feed", "deadline"):
        values.add(digest(["review", row["source"], row.get("scope")]))
    values.update(row.get("session_inputs", ()))
    return values


def commitments(db, cid, row):
    # This random journal-specific key never enters a participant packet or main backup.
    seed = db.execute("SELECT token FROM protection.revocations WHERE action='start'").fetchone()[0]
    return {hmac.digest(seed.encode(), f"improvement/{cid}/{v}".encode(), "sha256").hex()
            for v in inputs(row)}


def guard(db, cid, row):
    keys = commitments(db, cid, row)
    # Preserve pre-upgrade retirements.
    keys.update(digest([cid, v]) for v in inputs(row))
    if keys:
        retired = db.execute("""SELECT target FROM protection.revocations WHERE case_id=?
            AND action IN ('improvement-withdrawal','contaminated')""", (cid,))
        require(not any(target in keys for target, in retired))


def bind(db, cid, identity, row, now, version):
    deps = commitments(db, cid, row)
    if not deps:
        return
    action = "dependency/" + identity
    previous = {r[0] for r in db.execute("""SELECT target FROM protection.revocations
        WHERE case_id=? AND action=?""", (cid, action))}
    for target in sorted(deps - previous):
        revocations.remember(db, action, cid, target, now, version)


def preserve(db, cid, now, version):
    for identity, payload in list(db.execute(
            "SELECT identity,payload FROM improvements WHERE case_id=?", (cid,))):
        bind(db, cid, identity, json.loads(payload), now, version)


def retire(db, cid, identity, now, version, *, contamination=False):
    preserve(db, cid, now, version)
    graph = defaultdict(set)
    identities = set()
    for action, target in db.execute("""SELECT action,target FROM protection.revocations
            WHERE case_id=? AND action LIKE 'dependency/%'""", (cid,)):
        ref = action.split("/")[1]
        identities.add(ref)
        graph[ref].add(target)
        graph[target].add(ref)
    if not graph[identity]:
        raise ValueError("Source lineage unavailable. No retirement confirmed.")
    pending, visited = [identity], set()
    while pending:
        node = pending.pop()
        if node not in visited:
            visited.add(node)
            pending.extend(graph[node] - visited)
    reason = "contaminated" if contamination else "improvement-withdrawal"
    for target in sorted(visited):
        if target == identity:
            continue
        if target in identities:
            db.execute("DELETE FROM improvements WHERE identity=? AND case_id=?", (target, cid))
            revocations.remember(db, "improvement-fence", cid, target, now, version)
        else:
            revocations.remember(db, reason, cid, target, now, version)
