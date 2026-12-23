"""The question desk: everything that could go to the owner comes through this one door and is kept as a point, once.
The council settles or assumes what it can, so that the owner is asked little and gives documents only where they count."""
import threading

START_CARDS, RUN_CARDS, CLOSING_LINES = 3, 2, 5
MORE = dict(start=5, run=3)                    # the limits when the owner asked for more questions
MODES = ("never", "vital", "more")
OWNER_KINDS = ("goal", "limit", "risk", "fact", "authority")
STATUS = dict(supply="listed", world="assumed")          # every other kind waits as "raised"
_door = threading.Lock()      # the needs are worked in threads: looking for a point and adding it is one step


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
