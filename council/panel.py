"""Controller for bounded, evidence-specific subprocess checks. No external dispatch."""
from hashlib import sha256
import json

from . import challenge, decision as weekly, jobs, roles, wave
from .policy import key, require_save, timestamp


def run(store, *, case_id, if_version, panel, records, constraints, save_local):
    require_save(save_local)
    key(case_id, "case_id")
    challenge.validate(panel, records, constraints)
    scope = dict(case_id=case_id, if_version=if_version, save_local=True)
    identity = [case_id, if_version, panel, records, constraints]
    ref = sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()[:32]
    assignments = []
    common = dict(op="assessment", panel=panel, constraints=constraints)
    base = dict(panel=panel, review_id=ref, independent_review=False, provider_calls=0,
                evidence_verified=False, route="local-v1", decision_authorized=False)

    def batch(stage, payloads):
        items = []
        for i, payload in enumerate(payloads):
            payload = dict(common, stage=stage, **payload)
            task = f"{ref}-{stage}-{i}"
            row = store.execute(dict(scope, op="job", action="enqueue", role="examiner",
                                     task=task, payload=payload))
            items.append(dict(job_id=row["job_id"], payload=payload))
        result = wave.run(store, assignments=items, **scope)
        assignments.extend((row, item) for row, item in zip(result["jobs"], items))
        return result["jobs"]

    def ready(rows):
        return all(r["state"] == "completed" and r.get("process") for r in rows)

    def pending():
        return dict(base, state="incomplete", jobs=[dict(id=r["job_id"], state=r["state"])
                                                  for r, _ in assignments])

    # The first wave receives neither peers' inputs nor votes or identities.
    first = batch("first", [dict(source=r) for r in records])
    if not ready(first):
        return pending()
    pairs = []
    if panel == "payment":
        signed = next(i for i, r in enumerate(records) if r["kind"] == "amendment")
        seen = set()
        for i, row in enumerate(records):
            premise = row["family"], row["buyer"], row["days"]
            if (row["kind"] == "summary" and premise not in seen and
                    premise[1:] != (records[signed]["buyer"], records[signed]["days"])):
                pairs.append((signed, i))
                seen.add(premise)
    elif panel == "ledger":
        if first[0]["result"]["value"] != first[1]["result"]["value"]:
            pairs = [(next(i for i, r in enumerate(records) if r["kind"] == "receipts"),
                      next(i for i, r in enumerate(records) if r["kind"] == "estimate"))]
    elif panel == "risk":
        pairs = [(0, 1), (1, 0)]
    elif panel in ("equipment", "service"):
        target = "purchase" if panel == "equipment" else "term"
        author = next(i for i, r in enumerate(records) if r["kind"] == target)
        pairs = [(i, author) for i in range(len(records)) if i != author]

    if pairs:
        challenges = batch("challenge", [
            dict(records=records, source=records[i], target=records[j],
                 target_job=first[j]["job_id"], message=first[j]["result"]) for i, j in pairs])
        if not ready(challenges):
            return pending()
        replies = batch("reply", [
            dict(records=records, source=records[j], target=records[i],
                 target_job=objection["job_id"], message=objection["result"]) for (i, j), objection in zip(pairs, challenges)])
        if not ready(replies):
            return pending()

    # Every current dependency must survive the final read. Do not mix
    # receipts across revisions even if the owner changed a single lot.
    db = store.db
    with db:
        db.execute("BEGIN IMMEDIATE")
        now = timestamp(store.clock().isoformat())
        case = store._case(case_id)
        jobs.refresh(db, now)
        audit = []
        for original, item in assignments:
            current = jobs.handle(db, case, now, action="status", job_id=original["job_id"])
            payload = item["payload"]
            if (not ready([current]) or current["version"] != case["version"]
                    or not current["created"] <= now < current["deadline"]
                    or current["digest"] != roles.digest("examiner", payload)
                    or current["result"] != challenge.compute(payload)):
                return dict(base, state="stale")
            audit.append(dict(id=current["job_id"], stage=payload["stage"], claim=current["result"],
                              receipt=current["process"], digest=current["digest"]))
        decision = challenge.resolve(panel, records, constraints)
        blockers = []
        schedule = None
        if (weekly.protected(db, case_id)
                or db.execute("SELECT 1 FROM weekly_limits WHERE case_id=?", (case_id,)).fetchone()):
            try:
                schedule = weekly.handle(db, case, now, action="status", if_version=if_version)
            except ValueError:
                blockers.append("resume_weekly_review")
            else:
                if schedule["violations"]:
                    blockers.append("weekly")
        if decision["state"] in ("hold", "wait", "unresolved"):
            blockers.append(panel)
        return dict(base, state="checked", decision=decision, audit=audit, version=if_version,
                    blockers=blockers, schedule=schedule,
                    checked_at=now, families=sorted({r["family"] for r in records}))
