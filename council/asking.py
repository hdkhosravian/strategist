"""The question desk: everything that could go to the owner comes through this one door and is kept as a point, once.
The council settles or assumes what it can, so that the owner is asked little and gives documents only where they count."""
import math
import os
import re
import threading
import unicodedata
import uuid
from collections import Counter

from . import board, calc, persian, prompts, web_mcp

START_CARDS, RUN_CARDS, CLOSING_LINES = 3, 2, 5
MORE = dict(start=5, run=3)                    # the limits when the owner asked for more questions
MODES = ("never", "vital", "more")
INTENT = dict(objective=("objective", "goal", "The outcome you want"),               # field: (block name, point kind, point label)
              success=("success", "goal", "How you would measure success"),
              keep=("must keep", "limit", "What you are not willing to lose"),
              risk=("risk", "risk", "How much risk you accept"),
              default=("if nothing is done", "goal", "What happens if you do nothing"),
              irreversible=("cannot be undone", "limit", "What cannot be undone"))
OWNER_KINDS = ("goal", "limit", "risk", "fact", "authority")
CLOSING_ORDER = [("expired", "owner"), ("expired", "late"), *(("assumed", rung) for rung in ("over_budget", "late", "bad_card", "undoable"))]
STATUS = dict(supply="listed", world="assumed")          # every other kind waits as "raised"
_door = threading.Lock()      # the needs are worked in threads: looking for a point and adding it is one step
COMMON_WORDS = frozenset(""" a an the this that these those such some any each all no not only also other same more most
    i me my we us our you your he him his she her it its they them their one s t
    is are am was were be been being has have had do does did can could will would shall should may might
    of in on at to for from by with without about into over under between after before during than as per
    and or but if so then because while there here
    what which who whom whose when where why how much many
    من ما تو شما او آن این آنها اینها ایشان خود هر همه هیچ یک دو که و یا اما ولی اگر تا را در از به با بی برای بر
    است هست نیست بود باشد شود شده می ها های ی ای تر ترین هم نیز چه چی کی کجا چرا چگونه چطور چند چقدر کدام آیا """.split())
GATE = {"points": [{"id": "int", "kind": "str", "said?": "str", "found?": "str", "researchable": "bool", "undoable": "bool",
                    "sign?": "str", "input?": "str", "same_as?": "int", "options": [{"label": "str", "leads_to": "str"}]}]}


def intent_value(intent: dict, name: str) -> str:
    """One field of the owner's intent on one line."""
    value = intent.get(name) or ""
    return " ".join(("; ".join(map(str, value)) if isinstance(value, list) else str(value)).split())

def clean_intent(raw) -> dict | None:
    """The filled fields of the model's intent, or None. Whatever else it sent is dropped, never a reason to refuse the frame."""
    if not isinstance(raw, dict):
        return None
    def texts(value):
        return [item.strip() for item in (value if isinstance(value, list) else [value]) if isinstance(item, str) and item.strip()]
    found = {name: texts(raw.get(name)) if name == "keep" else raw[name].strip() if isinstance(raw.get(name), str) else ""
             for name in INTENT}
    found = {name: value for name, value in found.items() if value}
    return dict(found, assumed=[name for name in texts(raw.get("assumed")) if name in found]) if found else None

def raise_point(eng, text: str, kind: str = "fact", needs: tuple = (), source: str = "", input: str | None = None) -> int | None:
    """Keep one point and return its id. The same question in other words only adds its needs and its input to the first one."""
    from .engine import _similar                          # engine imports this module
    text = (text or "").strip()[:300]
    if not text:
        return None
    try:
        with _door:
            for point in points(eng):
                other = input and point["input"] not in (None, input)    # two inputs of the case model stay two points
                if not other and _similar(text, point["text"]):
                    merged = dict(needs=list(dict.fromkeys([*point["needs"], *needs])), input=point["input"] or input)
                    if merged != dict(needs=point["needs"], input=point["input"]):
                        eng.b("point_update", run_id=eng.run_id, point_id=point["id"], **merged)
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

def _letters(text: str) -> Counter:
    """How many letters a text has of each script: "ARABIC", "LATIN"."""
    return Counter(unicodedata.name(c, "").split(" ")[0] for c in text if c.isalpha())

def _script(text: str) -> str | None:
    letters = _letters(text)
    return max(letters, key=letters.get) if letters else None

def _tells(text: str, said: str, question: str) -> bool:
    """Whether a text holds a word, name, code or figure that only the owner used: it must not become a web query.
    It fails closed; a refused point only goes on to the next tests. Words of two scripts cannot be compared, so a text in
    another script than any sentence of the owner is refused whole, and a Latin one for a single word in Arabic script; the other
    way round a word is let pass, since Persian text often holds Latin names. What still passes: a detail in other words of the
    same script."""
    if _script(text) == "LATIN" and _letters(said)["ARABIC"] or any(script and script != _script(text) for script in map(_script, re.split(r"[.!?;\n\u061f\u061b]", said))):
        return True

    def tokens(value):
        value = str(value).translate(persian.ARABIC)
        found = set()
        for form in (value, value.replace("\u200c", "")):                        # a half-space split, then joined
            found.update(re.findall(r"[^\W_]+(?:[-_./@]+[^\W_]+)*", web_mcp.normalize(form)))
        parts = {part for token in found for part in re.split(r"[-_./@]+", token)}
        return found | parts

    def runs(found):                                                              # "45m" holds 45 and m
        return found | {run for token in found for run in re.findall(r"\d+(?:\.\d+)?|[^\W\d_]+", token)}
    asked = tokens(question)      # only these are exempt: a run inside one of its words frees nothing
    return bool(runs(tokens(text) - asked) & runs(tokens(said)) - asked - COMMON_WORDS)

SCALE = {"thousand": 1e3, "هزار": 1e3, "million": 1e6, "mn": 1e6, "میلیون": 1e6, "billion": 1e9, "bn": 1e9, "میلیارد": 1e9, "trillion": 1e12, "تریلیون": 1e12}
MONEY = ("toman", "tomans", "rial", "rials", "dollar", "dollars", "euro", "euros", "usd", "eur", "تومان", "تومانی", "تومن", "ریال", "ریالی", "دلار", "دلاری", "یورو",
         "gram", "grams", "گرم", "گرمی", "میلیونی", "میلیاردی")
SPELLED = {word: str(n) for words in ("one two three four five six seven eight nine ten eleven twelve", "یک دو سه چهار پنج شش هفت هشت نه ده یازده دوازده")
           for n, word in enumerate(words.split(), 1)}
_NUMBER = rf"(?:\d+(?:\.\d+)?|{'|'.join(SPELLED)})"
_UNIT = rf"(?:{'|'.join(sorted([*SCALE, *MONEY], key=len, reverse=True))})"
AMOUNT = re.compile(rf"(?<![\w.]){_NUMBER}(?:\s*,?\s*(?:to|then|or|and|-|–|تا|یا|و|به)\s*{_NUMBER})*(?:[\s-]*{_UNIT}(?!\w))+")

def _sums(match: re.Match) -> set[float]:
    """The amounts of one match, each also in rial and in toman: "6 to 11 billion" gives both."""
    words = re.findall(r"[^\W\d_]+", match[0])
    scale = math.prod(SCALE.get(word.removesuffix("ی"), 1) for word in words)
    numbers = re.findall(rf"(?<!\w){_NUMBER}(?!\w)", match[0])
    return {round(float(SPELLED.get(n, n)) * scale * rate, 4) for n in numbers for rate in (1, 10, 0.1)}

def without_amounts(text: str, owner: str) -> str:
    """A search text without the amounts that the owner stated, in digits or words of either language. Other figures stay."""
    known = {round(value, 4) for match in AMOUNT.finditer(web_mcp.normalize(owner)) for value in _sums(match)}
    plain, changed = web_mcp.normalize(text), False

    def hide(match):
        nonlocal changed
        if not _sums(match) & known:
            return match[0]
        changed = True
        return " "
    left = AMOUNT.sub(hide, plain)
    return re.sub(r"\s+(?=[?؟.,])|\s+(?=\s)", "", left).strip(" ,-") if changed else text

def _quoted(quote: str, texts: list[str]) -> bool:
    """At least two words that stand as whole words in one of the texts: "no" is not found inside "now"."""
    letter = "[\\w\u200c]"                                       # the Persian half-space joins one word, it does not end it
    return len(re.findall(f"{letter}+", quote)) >= 2 and any(re.search(f"(?<!{letter}){re.escape(quote)}(?!{letter})", text) for text in texts)

def numeric_options(value: float, flips_at: float, unit: str, decides: str = "") -> list[dict]:
    """The two answers of a number, the assumed side first."""
    side, other = ("below", "above") if value < flips_at else ("above", "below")
    at = f"{calc.show(flips_at)} {unit}".strip()                # a draft may give no unit
    return [dict(label=f"{side} {at} (assumed: {calc.show(value)})", leads_to="the advice as written"),
            dict(label=f"{other} {at}", leads_to="the advice changes" + (f": {decides}" if decides else ""))]

def _inbox_file(run_id: str, point_id: int, text: str) -> None:
    """Written whole under a free number: the engine never reads half an answer, and two answers never share a file."""
    folder = board._db_path().parent.parent / "inbox" / run_id
    folder.mkdir(parents=True, exist_ok=True)
    temp = folder / f"{uuid.uuid4().hex}.tmp"                    # read_inbox takes no .tmp file
    temp.write_text(text, encoding="utf-8")
    number = 1
    while True:
        try:
            os.link(temp, folder / f"answer-{point_id}-{number}.md")     # fails where replace would overwrite
            break
        except FileExistsError:
            number += 1
    temp.unlink()

def answer(run_id: str, replies: list[dict]) -> dict:
    """Take the owner's answers, during a run or after it. Each goes into the run's inbox, under the owner's own lens."""
    every = {p["id"]: p for p in board.handle("points", dict(run_id=run_id))["points"]}       # raises for an unknown run
    done = dict(answered=[], refused=[])
    for reply in replies:
        point_id, choice, text = reply.get("point_id"), reply.get("choice"), reply.get("text")
        point = every.get(point_id) if type(point_id) is int else None
        if point is None or point["status"] not in ("asked", "assumed", "expired", "answered", "listed"):
            done["refused"].append(f"point {point_id}: not a point of this run")
            continue
        options = point["options"] or []
        words = text.strip() if isinstance(text, str) else ""
        if (choice is None) == (text is None) or (choice is None and not 0 < len(words) <= 2000):
            done["refused"].append(f"point {point_id}: give choice or text")
            continue
        if choice is not None:
            if type(choice) is not int or not 1 <= choice <= len(options):
                done["refused"].append(f"point {point_id}: " + (f"choice must be 1 to {len(options)}" if options else
                                                               "it has no numbered answers, give the owner's own words as text"))
                continue
            words = options[choice - 1]["label"]
        _inbox_file(run_id, point_id, f"{point['text']}\nThe owner's answer: {words}\n")
        board.handle("point_update", dict(run_id=run_id, point_id=point_id, status="answered", answer=words))      # the rung still says whether it was a card
        done["answered"].append(point_id)
    return done

def apply(eng) -> list[str]:
    """Conclude again the needs of the points whose answers the run has read; an answer is applied once."""
    applied = eng.progress.setdefault("answers_applied", [])
    new = {name: int(found[1]) for name in eng.progress.get("inbox_seen", [])
           if name not in applied and (found := re.fullmatch(r"answer-(\d+)-\d+\.md", name))}
    db = board.connect(eng.path)
    try:
        read = {r[0] for r in db.execute("SELECT url FROM evidence WHERE run=? AND url LIKE 'owner://%'", (eng.run_id,))}
    finally:
        db.close()
    for name in [n for n in new if f"owner://{n}" not in read]:       # without its row the need would be judged without the answer
        eng.note_error("answer", ValueError(f"{name} gave no evidence; it is read again next time"))
        eng.progress["inbox_seen"].remove(name)
        del new[name]
    if not new:
        return []
    needs = {p["id"]: p["needs"] for p in points(eng)}
    done = eng.progress.setdefault("answers_done", {})            # by file: the needs that already got its verdict
    if any(name not in done for name in new):                     # a file that only a need waits for is no news to the case model
        eng.progress["case_stale"] = True
    todo = {name: [n for n in needs.get(point, []) if n not in done.get(name, []) and eng.answer_tries.get((name, n), 0) < 2]
            for name, point in new.items()}                       # one retry in a process, then the next start
    again = eng.reconclude(list(dict.fromkeys(n for ids in todo.values() for n in ids)))
    for name, ids in todo.items():
        eng.answer_tries.update({(name, n): eng.answer_tries.get((name, n), 0) + 1 for n in ids})
        done[name] = done.get(name, []) + [n for n in ids if n not in eng.not_applied]
        if set(needs.get(new[name], [])) <= set(done[name]):
            applied.append(name)
    return again

def _merge(eng, point: dict, other: dict) -> None:
    """Two points ask the same: this one ends, and its needs and its input live on in the one that stays."""
    other.update(needs=list(dict.fromkeys([*other["needs"], *point["needs"]])), input=other["input"] or point["input"])
    eng.b("point_update", run_id=eng.run_id, point_id=other["id"], needs=other["needs"], input=other["input"])
    gone = dict(status="withdrawn", rung="merged", sign=str(other["id"]))         # the sign: where open_facts() finds the answer
    point.update(gone)
    eng.b("point_update", run_id=eng.run_id, point_id=point["id"], **gone)

def _case(eng, title: str) -> tuple[dict, dict, str, str]:
    """The inputs and swings of a stored case model, by input name, its unit, and what its result decides. A final model that
    is older than an answer of the owner counts as none."""
    outdated = title == "Case model" and eng.progress.get("case_stale")
    body = {} if outdated else eng.bodies("case_model").get(title) or {}
    request, result = body.get("request", {}), body.get("result", {})
    # A model without a threshold has no point where the advice changes: its numbers are judged like any other point.
    swings = {s["name"]: s for s in result.get("swings", [])} if result.get("threshold") is not None else {}
    return ({i["name"]: i for i in request.get("inputs", [])}, swings, str(request.get("unit") or "")[:40].strip(),
            _fold(request.get("decides") or "")[:300])

def _subject(item: dict) -> str:
    """An input of the case model in the words of the case: its name is only for the formula."""
    text = _fold(item["meaning"]) or f"a figure that the calculation takes as {calc.show(float(item['value']))}"
    return text[:1].upper() + text[1:]

def gate(eng) -> dict:
    """Which waiting points become cards. The model only sorts them; the five tests are applied here, in a fixed order.
    It reads the owner's own words, so nothing of this call but a point's text goes on to research."""
    from .engine import EngineError                       # engine imports this module
    done = dict(asked=[], assumed=[], settled=[])
    if "owner_said" not in eng.frame:                 # opened before the desk: nothing to sort and no model call
        return done
    draft = eng.bodies("case_model").get("Case model draft") or {}
    inputs, swings, unit, decides = _case(eng, "Case model draft")
    for name, item in inputs.items():
        if item["from"] == "assumption":
            raise_point(eng, _subject(item), source="case_model", input=name)
    every = {p["id"]: p for p in points(eng)}

    def show_cards():                                     # every open card of the run: a resumed round keeps the earlier ones
        rank = {point_id: i for i, point_id in enumerate(done["asked"])}       # earlier cards first, then this round's by rank
        held = sorted((p for p in every.values() if p["status"] == "asked"), key=lambda p: rank.get(p["id"], -1))
        eng.save_state(cards=[dict(id=p["id"], text=p["text"], options=p["options"]) for p in held])
    show_cards()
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
    owners = "\n".join([said, *(intent_value(eng.frame.get("intent") or {}, name) for name in INTENT)])   # no query word from either
    context = (f"Question: {eng.question}\nResolution: {eng.frame['resolution']}\nWHAT THE OWNER SAID:\n" + "\n".join([said, *files])
               + "\n" + eng.intent_text() + "\nPOINTS:\n" + "\n".join(f"{p['id']} | {p['text']}" for p in waiting)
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
    open_ids, left, research = {p["id"] for p in waiting}, [], []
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
        stands_for = point["input"] or (name if name in inputs else None)       # the close looks there whether it was settled
        if other and other is not point and other["status"] != "withdrawn":
            _merge(eng, point, other)
        elif _quoted(quote, own):
            close(point, "settled", "said", answer=item["said"][:4000])
        elif _norm(item.get("found")) in answered:
            close(point, "settled", "found", input=stands_for)
        elif (item["researchable"] and point["source"] != "intent" and eng.owner_material() == 0      # it becomes web queries,
              and not _tells(point["text"], owners, eng.question)):                                  # and the intent is the owner's
            close(point, "settled", "research", input=stands_for)
            research.append(("assumptions", dict(
                lens="Case inputs", title=point["text"][:150], question=point["text"], serves=eng.frame["resolution"][:500],
                changes_if="the result of the case model crosses its threshold", decisive=False,
                value=0.9 if swing and swing["flips_at"] is not None else 0.6, uncertainty=0.8)))
        else:
            if swing:
                if swing["flips_at"] is None:
                    close(point, "assumed", "same_advice", input=name)
                    continue
                found = dict(input=name, flips_at=swing["flips_at"], unit=unit or None,
                             options=numeric_options(float(inputs[name]["value"]), swing["flips_at"], unit, decides))
            elif _advices(item["options"]) < 2:
                close(point, "assumed", "same_advice")
                continue
            else:
                found = dict(options=item["options"], input=stands_for)
            point.update(found)
            eng.b("point_update", run_id=eng.run_id, point_id=point["id"], **found)
            if item["undoable"]:
                close(point, "assumed", "undoable", sign=(item.get("sign") or "")[:300] or None)
            elif item["kind"] not in OWNER_KINDS:
                close(point, "assumed", "not_owner")
            else:
                left.append(point)

    eng.backlog[:0] = research                            # in front: the second wave offers the first thirty and drops the rest
    left.sort(key=lambda p: (p["flips_at"] is None, -max((weight.get(n, 0) for n in p["needs"]), default=0.5), p["id"]))
    limit = dict(never=0, vital=RUN_CARDS, more=MORE["run"])[eng.frame.get("questions", "vital")]
    room = limit - sum(p["rung"] == "owner" for p in every.values())
    late = eng.deadline_passed()                          # until then an answer is read once more, before the conclusion
    for point in left:
        same = next((p for p in every.values() if p is not point and point["input"] and p["input"] == point["input"]
                     and (p["status"] == "answered" or point["flips_at"] is not None and (p["status"], p["rung"]) in (("asked", "owner"), ("expired", "owner")))), None)
        if same:                                          # one figure is asked for once
            _merge(eng, point, same)
        elif late:
            close(point, "assumed", "late")
        elif check_card(point):
            close(point, "assumed", "bad_card")
        elif len(done["asked"]) < room:
            close(point, "asked", "owner")
        else:
            close(point, "assumed", "over_budget")
    show_cards()
    return done

def _fold(text) -> str:
    return " ".join(str(text).split())

def _worth(run_id: str, path=None) -> dict:
    """Each need's weight, whether it is decisive and still a gap, by id."""
    db = board.connect(path)
    try:
        rows = db.execute("SELECT id, value, uncertainty, decisive, status FROM needs WHERE run=?", (run_id,)).fetchall()
    finally:
        db.close()
    return {r["id"]: (r["value"] * r["uncertainty"], bool(r["decisive"]) and r["status"] == "gap") for r in rows}

def _line(point: dict) -> str:
    text, options = _fold(point["text"]), point["options"] or []
    text += "" if text[-1:] in ".!?\u061f" else "."
    if len(options) < 2:
        return f"- {text} Not confirmed by you."
    if point["flips_at"] is None:
        then = f"Otherwise: {_fold(options[1]['leads_to']).rstrip('.')}."
    else:
        then = f"It changes the answer past {f'{calc.show(point['flips_at'])} {point['unit'] or ''}'.strip()}."
    return f"- {text} Assumed: {_fold(options[0]['label']).rstrip('.')}. {then}"

def _closing(every: list[dict], worth: dict) -> list[dict]:
    """The points of the closing list in its order: what was asked or decides, what was assumed, then one document."""
    shown = [p for state in CLOSING_ORDER for p in every if (p["status"], p["rung"]) == state][:CLOSING_LINES]
    if len(shown) < CLOSING_LINES:
        gaps = [(max(worth[n][0] for n in p["needs"] if n in worth and worth[n][1]), p) for p in every
                if p["status"] == "listed" and any(worth.get(n, (0, False))[1] for n in p["needs"])]
        if gaps:
            shown.append(max(gaps, key=lambda g: g[0])[1])
    return shown

def open_points(run_id: str) -> list[dict]:
    """What the owner can still answer once the run is done: the closing list, then whatever else was assumed."""
    every = board.handle("points", dict(run_id=run_id))["points"]
    shown = _closing(every, _worth(run_id))
    shown += [p for p in every if p["status"] in ("expired", "assumed") and p not in shown]
    return [dict(id=p["id"], text=p["text"], answers=[f"{n}. {o['label']}: {o['leads_to']}" for n, o in enumerate(p["options"] or [], 1)])
            for p in shown[:10]]

def open_facts(eng) -> list[str]:
    """The facts only the owner has that neither the owner's own words nor an answer have given."""
    from .engine import _similar                      # engine imports this module
    every = {p["id"]: p for p in points(eng)}

    def given(point):
        while point and point["rung"] == "merged":
            point = every.get(int(point["sign"] or 0))
        return bool(point) and (point["status"] == "answered" or (point["status"], point["rung"]) == ("settled", "said"))
    known = [p["text"] for p in every.values() if given(p)]
    return [fact for fact in eng.frame.get("owner_facts") or [] if not any(_similar(fact[:300], text) for text in known)]

def close(eng) -> str:
    """Give every point its last state and return the writer's closing list. A revision calls it again."""
    if "owner_said" not in eng.frame:                 # opened before the desk: the answer keeps its own list of facts
        return ""
    def change(point, **changes):
        point.update(changes)
        eng.b("point_update", run_id=eng.run_id, point_id=point["id"], **changes)

    every = points(eng)
    inputs, swings, unit, decides = _case(eng, "Case model")
    renewed = "Case model" in eng.bodies("case_model")        # without a final model the figures of the draft stand
    answered = {p["input"]: p for p in every if p["status"] == "answered" and p["input"]}
    for point in every:                                       # the owner gave this figure: no other point asks for it
        if point["input"] in answered and point["status"] not in ("answered", "withdrawn") and point["rung"] != "said":
            _merge(eng, point, answered[point["input"]])
    for point in every:
        if point["status"] == "withdrawn":
            continue
        if point["status"] == "raised" and point["kind"] in OWNER_KINDS:
            change(point, status="assumed", rung="late")
        elif point["status"] == "asked":
            change(point, status="expired")
        swing = swings.get(point["input"])
        if not swing and not renewed:
            continue
        flips_at, state = swing["flips_at"] if swing else None, (point["status"], point["rung"])
        # The red team's and the register's own points: nobody judged them or wrote answers, and none turns into a question.
        unjudged = point["rung"] == "not_owner" and not point["options"]     # the gate gives not_owner only with answers
        first_his = state == ("assumed", "not_owner") and point["source"] in ("open", "select")     # raised as a fact only the owner has
        found = dict(flips_at=flips_at, unit=unit or None)
        if flips_at is None:
            if point["flips_at"] is None or point["status"] == "answered":
                continue
            found["options"] = None                           # an earlier model's threshold: this one has none
            if point["input"] not in inputs:                  # no model says that it decides, and none that it does not
                if state == ("expired", "late"):
                    found.update(status="assumed", rung="late")
            elif not unjudged and (point["status"] == "assumed" or state == ("expired", "late")):
                found.update(status="assumed", rung="same_advice")
        elif point["status"] != "answered" and not unjudged:  # the answers name the final threshold
            found["options"] = numeric_options(float(inputs[point["input"]]["value"]), flips_at, unit, decides)
            # Judged harmless, or never judged by the gate (late and without answers), and it decides after all.
            # Research or a need was to settle it, and the final model still had to assume it.
            # Neither does the gate's word that it is no question for the owner outweigh that the answer hangs on it.
            if (state == ("assumed", "same_advice") or first_his or state == ("assumed", "late") and not point["options"]
                    or state in (("settled", "research"), ("settled", "found")) and inputs[point["input"]]["from"] == "assumption"):
                found.update(status="expired", rung="late")
        change(point, **found)
    for name in {p["input"] for p in every if p["flips_at"] is not None and p["input"]}:       # one figure, one line; a shown card keeps it
        same = [p for p in every if p["input"] == name and p["status"] in ("expired", "assumed")]
        same.sort(key=lambda p: CLOSING_ORDER.index(state) if (state := (p["status"], p["rung"])) in CLOSING_ORDER else len(CLOSING_ORDER))
        for point in same[1:]:
            _merge(eng, point, same[0])

    lines = [f"- A document would settle: {_fold(p['text'])}" if p["status"] == "listed" else _line(p)
             for p in _closing(every, _worth(eng.run_id, eng.path))]
    eng.save_state(cards=[])
    return "OWNER POINTS, for the closing list of the details, in this order:\n" + "\n".join(lines) + "\n" if lines else ""

def register(eng) -> list[dict]:
    """The assumptions the decision rests on: the red team's, and each one of the case model that could change the answer."""
    if "owner_said" not in eng.frame:                 # opened before the desk
        return []
    inputs, swings, unit, _ = _case(eng, "Case model")
    flips = {name: swing["flips_at"] for name, swing in swings.items() if swing["flips_at"] is not None}
    held = {p["input"] for p in points(eng) if p["status"] != "withdrawn"}
    for name, item in inputs.items():
        if item["from"] == "assumption" and name in flips and name not in held:
            raise_point(eng, _subject(item), "world", source="case_model", input=name)
    attack = (eng.bodies("red_team").get("Red team") or {}).get("attack") or {}
    weakest = str(attack.get("weakest_assumption") or "")[:300]
    from .engine import _similar                      # engine imports this module
    every, found = points(eng), []
    for point in every:
        current = point["input"] in flips
        value = dict(flips_at=flips.get(point["input"]), unit=(unit or None) if current else None)
        point.update(value)                           # an earlier model's flip value is never printed
        if current:
            eng.b("point_update", run_id=eng.run_id, point_id=point["id"], **value)
        # An earlier point in the same words keeps its own source.
        red = point["source"] == "red_team" or _similar(weakest, point["text"])
        if point["status"] in ("assumed", "expired") and (red or current):
            found.append(point)
    # Its words may have merged into a point that is not listed here, or found the desk full: it needs a sign all the same.
    answered = [p for p in every if p["status"] == "answered"]
    if weakest.strip() and not any(_similar(weakest, p["text"]) for p in found + answered):
        found.append(dict(id=0, text=weakest, flips_at=None, unit=None))          # not stored
    return found

def register_lines(points: list[dict]) -> str:
    """One line a point, with the value at which the answer changes."""
    lines = []
    for point in points:
        past = "" if point["flips_at"] is None else f" (the answer changes past {f'{calc.show(point['flips_at'])} {point['unit'] or ''}'.strip()})"
        lines.append(f"[{point['id']}] {_fold(point['text'])}{past}")
    return "".join(f"{line}\n" for line in lines)

def register_text(points: list[dict]) -> str:
    """For the chair alone: a line can hold the owner's figures."""
    return "ASSUMPTIONS THE DECISION RESTS ON, each needs a sign in reverses that covers its number:\n" + register_lines(points)

def ledger(eng) -> str:
    """The record's account of what was asked and what was not, with the test that closed each point."""
    every = points(eng)
    if not every or "owner_said" not in eng.frame:
        return ""
    counts = summary(eng)
    answered = [p for p in every if p["status"] == "answered"]
    differed = sum(bool(p["options"]) and _norm(p["answer"]) != _norm(p["options"][0]["label"]) for p in answered)
    lines = ["## What was asked, assumed and settled",
             f"{counts['raised']} points: {counts['settled']} settled, {counts['assumed']} assumed, {counts['listed']} for documents, "
             f"{counts['for_owner']} put to the owner and open, {counts['answered']} answered.",
             f"Asked {sum(p['rung'] == 'owner' for p in every)}; answered {len(answered)}; answers that differed from the assumption {differed}.",
             f"Assumed points that the final case model showed to decide the answer: {sum((p['status'], p['rung']) == ('expired', 'late') for p in every)}.",
             *(f"- [{p['status']}/{p['rung'] or '-'}] {_fold(p['text'])}" + (f" Answer: {_fold(p['answer'])}" if p["answer"] else "")
               for p in every if p["status"] != "listed")]
    listed = [p for p in every if p["status"] == "listed"]
    if listed:
        worth = _worth(eng.run_id, eng.path)
        listed.sort(key=lambda p: -max((worth[n][0] for n in p["needs"] if n in worth), default=0))
        lines += ["Documents that would settle a gap:", *(f"- {_fold(p['text'])}" for p in listed[:3])]
    return "\n".join(lines) + "\n"

def lessons(eng) -> list[str]:
    """What later runs learn from this run's desk: a fixed code, never a word of the point."""
    decided = "owner_said" in eng.frame and any((p["status"], p["rung"]) == ("expired", "late") for p in points(eng))
    return [f"WEAKNESS general {eng.frame['field']} assumed_point_decided"] if decided else []
