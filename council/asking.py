"""The question desk: everything that could go to the owner comes through this one door and is kept as a point, once.
The council settles or assumes what it can, so that the owner is asked little and gives documents only where they count."""
import threading
from datetime import datetime

from . import board, calc, prompts

START_CARDS, RUN_CARDS, CLOSING_LINES = 3, 2, 5
MORE = dict(start=5, run=3)                    # the limits when the owner asked for more questions
MODES = ("never", "vital", "more")
OWNER_KINDS = ("goal", "limit", "risk", "fact", "authority")
STATUS = dict(supply="listed", world="assumed")          # every other kind waits as "raised"
_door = threading.Lock()      # the needs are worked in threads: looking for a point and adding it is one step
GATE = {"points": [{"id": "int", "kind": "str", "said?": "str", "found?": "str", "researchable": "bool", "undoable": "bool",
                    "sign?": "str", "input?": "str", "same_as?": "int", "options": [{"label": "str", "leads_to": "str"}]}]}


def raise_point(eng, text: str, kind: str = "fact", needs: tuple = (), source: str = "", input: str | None = None) -> int | None:
    """Keep one point and return its id. The same question in other words only adds its needs to the first one."""
    from .engine import _similar                          # engine imports this module
    text = (text or "").strip()[:300]
    if not text:
        return None
    try:
        with _door:
            for point in points(eng):
                if _similar(text, point["text"]):
                    merged = list(dict.fromkeys([*point["needs"], *needs]))
                    if merged != point["needs"]:
                        eng.b("point_update", run_id=eng.run_id, point_id=point["id"], needs=merged)
                    return point["id"]
            return eng.b("point", run_id=eng.run_id, text=text, kind=kind, needs=list(needs), source=source, input=input,
                         status=STATUS.get(kind, "raised"), rung="not_owner" if kind == "world" else None)["point_id"]
    except ValueError as exc:                             # a run holds a fixed number of points: the next is counted, not kept
        eng.note_error("point", exc)
        return None


def supply(eng, need: dict) -> int | None:
    """A gap that the owner's documents could fill is listed once, for the end of the run."""
    return raise_point(eng, need["question"], "supply", (need["id"],), "estimate")


def points(eng, status: str | None = None) -> list[dict]:
    return eng.b("points", run_id=eng.run_id, status=status)["points"]


def summary(eng) -> dict:
    return eng.b("points", run_id=eng.run_id)["counts"]

def _norm(text) -> str:
    return " ".join(str(text or "").split()).casefold()

def _advices(options) -> int:
    return len({_norm(o.get("leads_to")) for o in options} - {""})

def check_card(card: dict) -> list[str]:
    """Why a card may not be shown: the owner is asked one thing, and only where the answer changes the advice."""
    text, options, problems = card.get("text") or "", card.get("options") or [], []
    if text.count("?") + text.count("\u061f") > 1:           # the Latin and the Persian question mark
        problems.append("one question per card")
    if not 2 <= len(options) <= 4:
        problems.append("a card has two to four answers")
    if any(not _norm(o.get("label")) or not _norm(o.get("leads_to")) for o in options):
        problems.append("every answer says what it leads to")
    if _advices(options) < 2:
        problems.append("the answers lead to the same advice")
    return problems

def numeric_options(value: float, flips_at: float, unit: str) -> list[dict]:
    """The two answers of a number, the assumed side first."""
    side, other = ("below", "above") if value < flips_at else ("above", "below")
    return [dict(label=f"{side} {calc.show(flips_at)} {unit} (assumed: {calc.show(value)})", leads_to="the advice as written"),
            dict(label=f"{other} {calc.show(flips_at)} {unit}", leads_to="the advice changes")]

def half_passed(eng) -> bool:
    """A card late in a run is not answered in time."""
    db = board.connect(eng.path)
    try:
        created, deadline = db.execute("SELECT created, deadline FROM runs WHERE id=?", (eng.run_id,)).fetchone()
    finally:
        db.close()
    created, deadline = datetime.fromisoformat(created), datetime.fromisoformat(deadline)
    return board._now() - created > (deadline - created) / 2

def gate(eng) -> dict:
    """Which waiting points become cards. The model only sorts them; the five tests are applied here, in a fixed order.
    It reads the owner's own words, so nothing of this call but a point's text goes on to research."""
    from .engine import EngineError                       # engine imports this module
    done = dict(asked=[], assumed=[], settled=[])
    draft = eng.bodies("case_model").get("Case model draft") or {}
    inputs = {i["name"]: i for i in draft.get("request", {}).get("inputs", [])}
    result = draft.get("result", {})
    # A draft without a threshold has no point where the advice changes: its numbers are judged like any other point.
    swings = {s["name"]: s for s in result.get("swings", [])} if result.get("threshold") is not None else {}
    for name, item in inputs.items():
        if item["from"] == "assumption":
            raise_point(eng, f"{name}: {item['meaning']}", source="case_model", input=name)
    every = {p["id"]: p for p in points(eng)}
    waiting = [p for p in every.values() if p["status"] == "raised"]
    if not waiting:
        return done
    db = board.connect(eng.path)
    try:
        needs = db.execute("SELECT id, title, status, value, uncertainty FROM needs WHERE run=?", (eng.run_id,)).fetchall()
        files = [r[0] for r in db.execute("SELECT claim FROM evidence WHERE run=? AND url LIKE 'owner://%'", (eng.run_id,))]
    finally:
        db.close()
    answered = {_norm(n["title"]): n["title"] for n in needs if n["status"] == "answered"}
    weight = {n["id"]: n["value"] * n["uncertainty"] for n in needs}
    said = eng.frame.get("owner_said", "")
    context = (f"Question: {eng.question}\nResolution: {eng.frame['resolution']}\nWHAT THE OWNER SAID:\n" + "\n".join([said, *files])
               + "\nPOINTS:\n" + "\n".join(f"{p['id']} | {p['text']}" for p in waiting)
               + "\nANSWERED NEEDS:\n" + "\n".join(answered.values())
               + f"\nDRAFT CASE MODEL:\n{draft.get('text', '')}\n{eng.lessons_text()}")
    try:
        reply = eng.model.ask("mid", prompts.GATE, GATE, context)
    except EngineError as exc:
        eng.note_error("gate", exc)
        return done

    def close(point, status, rung, **more):
        point.update(status=status, rung=rung, **more)
        eng.b("point_update", run_id=eng.run_id, point_id=point["id"], status=status, rung=rung, **more)
        if status in done:
            done[status].append(point["id"])

    own = [_norm(text) for text in (eng.question, said, *files)]
    open_ids, left = {p["id"] for p in waiting}, []
    for item in reply["points"]:
        if item["id"] not in open_ids:                    # unknown, closed before, or already judged by this reply
            continue
        open_ids.discard(item["id"])
        point = every[item["id"]]
        kind = item["kind"] if item["kind"] in board.POINT_KINDS else point["kind"]
        point["kind"] = kind
        eng.b("point_update", run_id=eng.run_id, point_id=point["id"], kind=kind)
        other = every.get(item.get("same_as"))
        quote = _norm(item.get("said"))
        name = point["input"] if point["input"] in swings else item.get("input")
        swing = swings.get(name)
        if other and other is not point and other["status"] != "withdrawn":
            other["needs"] = list(dict.fromkeys([*other["needs"], *point["needs"]]))
            eng.b("point_update", run_id=eng.run_id, point_id=other["id"], needs=other["needs"])
            close(point, "withdrawn", "merged")
        elif quote and any(quote in text for text in own):
            close(point, "settled", "said", answer=item["said"][:4000])
        elif _norm(item.get("found")) in answered:
            close(point, "settled", "found")
        elif item["researchable"] and eng.owner_material() == 0:          # a need becomes web queries
            close(point, "settled", "research")
            eng.backlog.append(("assumptions", dict(
                lens="Case inputs", title=point["text"][:150], question=point["text"], serves=eng.frame["resolution"][:500],
                changes_if="the result of the case model crosses its threshold", decisive=False,
                value=0.9 if swing and swing["flips_at"] is not None else 0.6, uncertainty=0.8)))
        else:
            if swing:
                if swing["flips_at"] is None:
                    close(point, "assumed", "same_advice", input=name)
                    continue
                unit = draft["request"]["unit"][:40]
                found = dict(input=name, flips_at=swing["flips_at"], unit=unit,
                             options=numeric_options(float(inputs[name]["value"]), swing["flips_at"], unit))
            elif _advices(item["options"]) < 2:
                close(point, "assumed", "same_advice")
                continue
            else:
                found = dict(options=item["options"])
            point.update(found)
            eng.b("point_update", run_id=eng.run_id, point_id=point["id"], **found)
            if item["undoable"]:
                close(point, "assumed", "undoable", sign=(item.get("sign") or "")[:300] or None)
            elif item["kind"] not in OWNER_KINDS:
                close(point, "assumed", "not_owner")
            else:
                left.append(point)

    left.sort(key=lambda p: (p["flips_at"] is None, -max((weight.get(n, 0) for n in p["needs"]), default=0.5), p["id"]))
    limit = dict(never=0, vital=RUN_CARDS, more=MORE["run"])[eng.frame.get("questions", "vital")]
    room = limit - sum(p["rung"] == "owner" for p in every.values())
    late, cards = half_passed(eng), []
    for point in left:
        if late:
            close(point, "assumed", "late")
        elif check_card(point):
            close(point, "assumed", "bad_card")
        elif len(cards) < room:
            close(point, "asked", "owner")
            cards.append(dict(id=point["id"], text=point["text"], options=point["options"]))
        else:
            close(point, "assumed", "over_budget")
    done["asked"] = [card["id"] for card in cards]
    eng.save_state(cards=cards)
    return done
