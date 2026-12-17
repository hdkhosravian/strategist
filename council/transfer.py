"""Mechanism-specific, local comparisons. No inference from narrative or popularity."""
from . import decision, lineage
from .policy import key

QUESTIONS = {
    "price-response": {
        "en": ("Can the competitor profitably copy this price?", "Ignore retaliation if copying costs more than its benefit."),
        "fa": ("آیا تقلید از این قیمت برای رقیب سود دارد؟", "اگر هزینهٔ تقلید از سود آن بیشتر است، واکنش را فرض نکنید.")},
    "supplier-switch": {
        "en": ("Has the replacement supplier's certificate been verified?", "Skip a duplicate check for verified coverage."),
        "fa": ("آیا گواهی تأمین‌کنندهٔ جایگزین بررسی شده است؟", "اگر پوشش تأیید شده است، بررسی را تکرار نکنید.")},
}


def candidate(store, case, now, *, source_id, episode, counterexample, mechanism,
              confirm, save_local, if_version, valid_until, share_until=None):
    if confirm != "review-question" or mechanism not in QUESTIONS:
        raise ValueError("Confirm the scoped question")
    db, ref = store.db, case["id"]
    row = lineage._source(db, ref, source_id)
    parents = {r[0] for r in db.execute("SELECT parent FROM memory_edges WHERE child=? AND case_id=?",
                                      (source_id, ref))}
    if parents != {episode, counterexample}:
        raise ValueError("Bind the outcome and contrary observation")
    notes = {n["note_id"]: n for n in store._view("recall", now, case_id=ref)["notes"]}
    for alias, kind in ((episode, "outcome"), (counterexample, "counterexample")):
        root = lineage._source(db, ref, alias)
        item = notes.get(root["note_id"])
        if (root["origin"] != "observed" or not item or item["kind"] != kind
                or item["mechanism"] != mechanism):
            raise ValueError("Require admitted, comparable field evidence")
    body, exception = QUESTIONS[mechanism][case["language"]]
    result = lineage._admit(store, row, now, if_version=if_version, save_local=save_local,
        confirm="admit-local", kind="lesson", mechanism=mechanism, body=body, exception=exception,
        valid_until=valid_until, share_until=share_until, basis=episode)
    return dict(result, status="question_only", withdraw_on="evidence_change_or_harm")


def _match(store, notes, mechanism, lesson_id):
    available = {n["note_id"]: n for n in notes if n["origin"] == "approved_matching_tag"
                 and n["mechanism"] == mechanism}
    lesson = available.get(key(lesson_id, "lesson_id"))
    if (not lesson or lesson["kind"] != "lesson"
            or (lesson["body"], lesson["exception"]) not in QUESTIONS[mechanism].values()):
        return None
    parents = store.db.execute("""SELECT p.note_id,p.origin FROM memory_sources s
        JOIN memory_edges e ON s.case_id=e.case_id AND s.source_id=e.child
        JOIN memory_sources p ON p.case_id=e.case_id AND p.source_id=e.parent
        WHERE s.note_id=?""", (lesson_id,)).fetchall()
    if len(parents) != 2 or any(p[0] not in available or p[1] != "observed" for p in parents):
        return None
    refs = {available[p[0]]["kind"]: p[0] for p in parents}
    if set(refs) != {"counterexample", "outcome"}:
        return None
    return refs


def compare(store, case, now, *, if_version, mechanism, lesson_id, facts):
    if (type(if_version) is not int or case["version"] != if_version
            or mechanism not in QUESTIONS or not isinstance(facts, dict)):
        raise ValueError("Use current case and supported mechanism")
    if mechanism == "price-response":
        if (facts.keys() != {"gain", "copy_cost", "copy_gain", "loss_if_copied", "unit"}
                or facts["unit"] != "rial" or any(type(v) is not int or v < 0
                    for k, v in facts.items() if k != "unit")):
            raise ValueError("Use comparable nonnegative whole rials")
        current = "consider" if facts["gain"] else "hold"
        episode = "hold" if facts["loss_if_copied"] >= facts["gain"] else current
        applies = facts["copy_cost"] <= facts["copy_gain"]
        reason = "copy_feasible" if applies else "copy_too_costly"
    else:
        if facts.keys() != {"certificate_verified"} or type(facts["certificate_verified"]) is not bool:
            raise ValueError("Declare the current certificate check")
        current, episode = "consider", "verify"
        applies = not facts["certificate_verified"]
        reason = "missing_certificate" if applies else "already_verified"

    ref, db = case["id"], store.db
    view = store._view("recall", now, case_id=ref, mechanisms=[mechanism])
    notes = view["notes"]
    constraints = sorted((n["note_id"], n["version"]) for n in notes if n["kind"] == "constraint")
    blockers = ["review_constraints"] if constraints else []
    if view.get("corrections_missing"):
        blockers.append("recover_corrections")
    if decision.protected(db, ref) or (db.execute("PRAGMA user_version").fetchone()[0] >= 8 and
            db.execute("SELECT 1 FROM weekly_limits WHERE case_id=?", (ref,)).fetchone()):
        try:
            if decision.handle(db, case, now, action="status", if_version=if_version)["violations"]:
                blockers.append("weekly")
        except ValueError:
            blockers.append("resume_weekly_review")
    match = _match(store, notes, mechanism, lesson_id)
    def arm(screen, sources):
        return dict(screen="hold" if blockers else screen, sources=sources,
                    constraints=constraints, blockers=blockers)
    arms = dict(current=arm(current, []), episode=None, scoped=None)
    if match:
        arms["episode"] = arm(episode, [match["outcome"]])
        arms["scoped"] = arm(episode if applies else current,
                             [lesson_id, match["counterexample"], match["outcome"]])
    return dict(arms=arms, version=if_version, checked_at=now, decision_authorized=False,
                selected="current", reason=reason if match else "no_authorized_match",
                question=QUESTIONS[mechanism][case["language"]][0] if match and applies else None)
