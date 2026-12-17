"""Owner-reviewed warranty lessons. Check one mechanism, never rank the author."""
from . import lineage
from .policy import key, timestamp

SCHEMA = (
    """CREATE TABLE warranty_reviews (
        note_id TEXT PRIMARY KEY REFERENCES notes(id) ON DELETE CASCADE,
        dissent_id TEXT NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
        outcome_id TEXT NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
        invoiced_at TEXT NOT NULL, unit TEXT NOT NULL, margin_before INTEGER NOT NULL,
        claims INTEGER NOT NULL, recovered INTEGER NOT NULL,
        UNIQUE(dissent_id,outcome_id)
    )""",
    """CREATE TABLE warranty_policies (
        note_id TEXT PRIMARY KEY REFERENCES notes(id) ON DELETE CASCADE,
        bid TEXT NOT NULL, unit TEXT NOT NULL, exposure INTEGER NOT NULL,
        starts TEXT NOT NULL, through TEXT NOT NULL, payout_limit INTEGER NOT NULL,
        deductible INTEGER NOT NULL
    )""",
    "PRAGMA user_version=11",
)

QUESTION = {
    "en": ("Does the bid cover warranty costs after deductibles and payout limits?",
           "No additional reserve is needed for fully covered exposure."),
    "fa": ("آیا هزینه ضمانت پس از فرانشیز و سقف پرداخت در پیشنهاد لحاظ شده است؟",
           "برای بخشی که پوشش کامل دارد، ذخیره اضافی لازم نیست."),
}


def _money(unit, *amounts):
    if (unit not in ("rial", "toman")
            or any(type(value) is not int or not 0 <= value < 2**63 for value in amounts)):
        raise ValueError("Supply nonnegative whole amounts in one declared unit")


def _evidence(db, case_id, alias, kind):
    record = db.execute("""SELECT n.id,r.recorded FROM memory_sources s JOIN notes n ON n.id=s.note_id
        JOIN revisions r ON r.note_id=n.id
        WHERE s.case_id=? AND s.source_id=? AND s.state='admitted' AND s.origin='observed'
        AND n.kind=? AND n.mechanism='warranty'""", (case_id, key(alias, "source_id"), kind)).fetchone()
    if not record:
        raise ValueError("Require observed warranty evidence from this case")
    return record


def _review(store, case, now, *, source_id, if_version, save_local, confirm, dissent, outcome,
            unit, margin_before, claims, recovered, invoiced_at, valid_until, share_until=None):
    if confirm != "review-warranty":
        raise ValueError("Confirm the unpriced warranty and the invoice amounts")
    _money(unit, margin_before, claims, recovered)
    remaining = margin_before - (claims - recovered)
    if not margin_before or remaining > 0:
        raise ValueError("This review requires warranty losses that consumed a positive margin")
    db, case_id = store.db, case["id"]
    source = lineage._source(db, case_id, source_id)
    warning = _evidence(db, case_id, dissent, "dissent")
    invoice = _evidence(db, case_id, outcome, "outcome")
    parents = {r[0] for r in db.execute("SELECT parent FROM memory_edges WHERE case_id=? AND child=?",
                                       (case_id, source_id))}
    at = timestamp(invoiced_at)
    if parents != {dissent, outcome} or not warning["recorded"] < at <= invoice["recorded"] <= now:
        raise ValueError("Link the prior objection and dated invoice in chronological order")
    if db.execute("SELECT 1 FROM warranty_reviews WHERE dissent_id=? AND outcome_id=?",
                  (warning["id"], invoice["id"])).fetchone():
        raise ValueError("This objection and invoice were already reviewed")
    body, exception = QUESTION[case["language"]]
    result = lineage._admit(store, source, now, if_version=if_version, save_local=save_local,
                            confirm="admit-local", kind="lesson", mechanism="warranty", body=body,
                            exception=exception, basis=outcome, valid_until=valid_until,
                            share_until=share_until)
    db.execute("""INSERT INTO warranty_reviews
        (note_id,dissent_id,outcome_id,invoiced_at,unit,margin_before,claims,recovered)
        VALUES(?,?,?,?,?,?,?,?)""", (result["note_id"], warning["id"], invoice["id"], at,
                                     unit, margin_before, claims, recovered))
    return dict(result, status="provisional", margin_after=remaining, unit=unit)


def handle(store, case, now, *, action, **args):
    if action == "review":
        return _review(store, case, now, **args)
    raise ValueError("Invalid lesson operation")
