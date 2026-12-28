"""The decision meeting: how an institution turns research into one decision.

Asking a model to play an expert does not make it more accurate. What makes a team better than one reader is that its
members hold different evidence, commit to a figure before they hear the others, answer objections with evidence, and
leave a record of who disagreed. That procedure is simulated here:

1. assign:  every finding goes to one to three seats, so no seat reads everything;
2. papers:  each seat writes its view from its own evidence, blind to the others, on alternating models; code removes
            evidence whose link is not in the seat's own material;
3. attack:  each seat names the worst error in another seat's paper, from its own evidence;
4. settle:  the council searches for the observation that would settle the sharpest disputes;
5. final:   a seat that was attacked answers, with the new evidence, and keeps or changes its figure;
6. decide:  the chair states what is commonly assumed, where this view differs and on what, the size of the step, the
            strongest dissent and what reverses the decision. Code limits the size when the team is split.
"""
import json
import re
import statistics
from datetime import datetime, timezone
from itertools import zip_longest
from pathlib import Path

from . import calc, prompts

HOUSES = json.loads(Path(__file__).with_name("houses.json").read_text(encoding="utf-8"))
SEATS_MAX = 8
SPLIT = 0.3                              # seats this far apart in probability are a split team
SIZES = ("none", "small", "normal", "large")
DISPUTES = {"quick": 0, "standard": 2, "deep": 3}     # disputes between seats that get a search of their own
NO_STOP = ("", "none", "no", "n/a", "unknown")
# What a sign must not end in: to look again is a postponed decision, not an act.
LOOK = re.compile(r"\W*(?:(?:take|have) (?:a|another) (?:fresh |new |second )?look|look(?! for)|check(?! out)|review|re-?visit|re-?assess|re-?evaluate|"
                  r"re-?think|reconsider|monitor|watch|بررسی|بازبینی|مرور|بازنگری|تجدید.?نظر|ارزیابی (?:دوباره|مجدد))(?:s|ing)?(?!\w)", re.I)
# A date or a length of time is no amount: "check again in 3 days" stays without an act, "review and sell 40 units" has one.
TIMES = re.compile(r"\d{4}-\d\d-\d\d|\d+[\s‌-]*(?:hour|day|week|month|year|ساعت|روز|هفته|ماه|سال)", re.I)
LINK = re.compile(r"https?://(?:[^\s()\[\]>\"]|\([^\s()]*\)|\[[^\s\[\]]*\])+")     # an address may hold balanced brackets
# The owner's answer is evidence too; a file name may hold spaces and ends at an extension that read_inbox takes.
GROUND = re.compile(r"owner://[^\n\[\]<>\"/]*?\.(?:txt|md|csv|json|pdf)(?![A-Za-z0-9_-]|\.[A-Za-z0-9])|" + LINK.pattern, re.I)

SEAT = {"seat": "str", "owns": "str", "method": "str", "reads": "str", "number": "str", "misses": "str"}
ASSIGN = {"shares": [{"seat": "str", "items": ["str"]}]}
PAPER = {"position": "str", "stance": "int", "probability?": "float", "number": "str", "mechanism": "str", "others_assume": "str",
         "differs": "str", "evidence": ["str"], "wrong_if": "str", "wrong_by": "str", "stop?": "str"}
OBJECTION = {"to": "str", "objection": "str", "evidence": "str", "would_settle": "str", "searches": ["str"]}
FINAL = {"position": "str", "stance": "int", "probability?": "float", "answer": "str", "moved_by": "str", "stop?": "str"}
DECISION = {"decision": "str", "size": "str", "common_view": "str", "our_view": "str", "edge": "str", "has_edge": "bool",
            "dissent": {"seat": "str", "argument": "str", "why_not": "str"},
            "reverses": [{"sign": "str", "threshold": "str", "by": "str", "covers?": "any", "then?": "any", "false_alarm?": "any",
                          "lock?": "any", "at?": "any", "option?": "any"}], "unknown": "str"}


def house(field):
    return HOUSES.get(field) or HOUSES["general"]


def house_for(eng):
    """The institution of this run: the one that the team step named for this very case, else the house of the field."""
    team, standard = eng.bodies("team").get("Team"), house(eng.frame["field"])
    return dict(standard, **{k: team[k] for k in ("institution", "rule", "asks") if isinstance(team, dict) and team.get(k)})


def brief(field):
    """The house's rule and its seats, for the step that staffs the team."""
    h = house(field)
    return (f"INSTITUTION: {h['institution']}\nITS RULE: {h['rule']}\nITS SEATS:\n"
            + "\n".join(f"- {s['seat']}: owns {s['owns']}; method: {s['method']}; reads: {s['reads']}; delivers: {s['number']}; tends to miss: {s['misses']}"
                        for s in h["seats"]))


def staff(seats, field):
    """The seats the model proposed, without doubles; the house's own seats when it proposed too few."""
    kept = list({s["seat"].strip().casefold(): dict(s, seat=s["seat"].strip()[:80]) for s in seats}.values())[:SEATS_MAX]
    return kept if len(kept) >= 4 else [dict(s) for s in house(field)["seats"]]


def assign(shares, seats, keys):
    """Seat name to item keys. No item goes to more than three seats, and none is left out."""
    names, taken = {s["seat"].casefold(): s["seat"] for s in seats}, {}
    out = {s["seat"]: [] for s in seats}
    for share in shares:
        seat = names.get(share["seat"].strip().casefold())
        for key in dict.fromkeys(share["items"]) if seat else ():
            if key in keys and key not in out[seat] and taken.get(key, 0) < 3:
                out[seat].append(key)
                taken[key] = taken.get(key, 0) + 1
    for key in keys:
        if key not in taken:
            out[min(out, key=lambda seat: len(out[seat]))].append(key)
    return out


def unsupported(evidence, material):
    """Links in a paper's evidence that are not in the seat's own material: invented, or carried over from elsewhere."""
    links = {m.group().rstrip(".,;:") for item in evidence for m in LINK.finditer(item)}
    return sorted(link for link in links if link not in material)


def _address(found):
    """One form for a cited address and a shown one, without the punctuation or Persian words that run on after it."""
    if found[:8].lower() == "owner://":
        return found
    # Persian letters stay where they are part of a path; straight after a Latin letter or digit they are the next word.
    found = re.split(r"[؟۔،؛|}»”]|(?<=[A-Za-z0-9])[\u0600-\u06ff\u200c]", found)[0].rstrip(".,;:!?'`*’\u200c").removesuffix("/")
    return re.sub(r"^https?://[^/?#]*", lambda m: m[0].lower(), found, flags=re.I)


def grounded(final, paper, shown):
    """Whether a change of figures names evidence: a whole address that the seat was shown. No change needs none."""
    odds = final.get("probability")                              # none given: the paper's figure stands
    before = paper.get("probability")
    if final["stance"] == paper["stance"] and (odds is None or before is not None and round(odds - before, 6) == 0):
        return True
    links = lambda text: {_address(m.group()) for m in GROUND.finditer(text)}
    return bool(links(str(final.get("moved_by") or "")) & links(shown))


def _figures(seats):
    """Stances, probabilities and whether they amount to a split team."""
    odds = {seat: p["probability"] for seat, p in seats.items() if isinstance(p.get("probability"), (int, float)) and 0 <= p["probability"] <= 1}
    stances = {seat: max(-2, min(2, p["stance"])) for seat, p in seats.items()}
    apart = bool(odds) and round(max(odds.values()) - min(odds.values()), 6) >= SPLIT
    return stances, odds, apart or min(stances.values()) < 0 < max(stances.values())


def tally(papers, finals):
    """What the vote looks like, counted by code. A seat that moved without evidence is counted with its paper's figures."""
    last = {seat: dict(paper, **{k: v for k, v in finals[seat].items() if v is not None and k != "stop"}, stop=finals[seat].get("stop")) if seat in finals else paper
            for seat, paper in papers.items()}
    stances, odds, split = _figures(last)
    stops = {seat: p["stop"] for seat, p in last.items() if (p.get("stop") or "").strip().casefold() not in NO_STOP}
    changed = [seat for seat, paper in papers.items() if (last[seat]["stance"], last[seat].get("probability")) != (paper["stance"], paper.get("probability"))]
    moved = [seat for seat in papers if finals.get(seat, {}).get("grounded") is False]      # no flag: stored before the rule
    counted_stances, counted, was_split = _figures({seat: papers[seat] if seat in moved else last[seat] for seat in papers})
    first = _figures(papers)[1].values()
    return dict(stances=stances, probabilities=odds, median=round(statistics.median(counted.values()), 3) if counted else None,
                split=split or was_split, stops=stops, changed_after_objections=changed, moved_without_evidence=moved,
                counted_stances=counted_stances,
                spread_before=round(max(first) - min(first), 3) if len(first) > 1 else None)


def rival(room, blind):
    """The blind answer's text when it comes out on another side than the team; "" when it agrees."""
    side = lambda x: (x > 0) - (x < 0)                      # only the sign counts, so a stance past -2..2 needs no clamp
    odds, median = blind.get("probability"), room["vote"]["median"]
    stances = room["vote"].get("counted_stances") or room["vote"]["stances"]      # a vote stored before the key has none
    apart = odds is not None and 0 <= odds <= 1 and median is not None and round(abs(odds - median), 6) >= SPLIT
    if not apart and side(blind["stance"]) == side(statistics.median(stances.values())):
        return ""
    return (f"BLIND ANSWER, written from the whole evidence without the team's papers: {blind['answer']} "
            f"Because: {blind['because']} It would change if: {blind['differs_if']}\n")


def limit(decision, vote):
    """The size the chair asked for, cut by rules that a chair cannot argue away."""
    size = decision["size"].strip().casefold()
    size = size if size in SIZES else "small"
    reasons = [reason for holds, reason in ((not decision["has_edge"], "no edge over the common view"), (vote["split"], "the team is split"),
                                           (bool(vote["stops"]), "a seat asked to stop: " + "; ".join(vote["stops"].values())),
                                           (vote.get("rival"), "an independent reading of the evidence came out on the other side")) if holds]
    if reasons and SIZES.index(size) > 1:
        return dict(decision, size="small", asked_size=size, size_limited_by=reasons)
    return dict(decision, size=size, size_limited_by=reasons)


# ---- the meeting ---------------------------------------------------------------------------------------------------

def _context(eng):
    return (f"Question: {eng.question}\nResolution: {eng.frame['resolution']}\nKey event: {eng.frame.get('event') or '-'} by "
            f"{eng.frame.get('event_by') or eng.frame['horizon_end']}\n")


def settle(eng, against, stances):
    """One search for what would settle the sharpest disputes. Returns seat -> lines of new evidence, for the seats in them."""
    count = DISPUTES.get(eng.tier, 0)
    if not count or not against or eng.deadline_passed() or eng._room("last") < 2:      # the last free need belongs to the red team
        return {}
    if eng.progress.get("revision"):    # a revision searches nothing
        return {}
    if eng.owner_material() or eng._told():            # the seats have read the owner's own files, so their queries stay off the web
        return {}
    apart = lambda seat, o: abs(stances.get(seat, 0) - stances.get(o["sender"], 0))
    chosen = sorted(((seat, max(objections, key=lambda o: apart(seat, o))) for seat, objections in against.items()),
                    key=lambda pair: -apart(*pair))[:count]
    queries = [q for group in zip_longest(*(o["searches"][:2] for _, o in chosen)) for q in group if q]
    need, rows = eng.probe("Disputes", "Disputes inside the team: what would settle them",
                           " ".join(f"({i}) {o['would_settle'][:400]}" for i, (_, o) in enumerate(chosen, 1)), queries, "analyst-a",
                           "Observations that decide between two views in the team", eng._titles())
    if not need:
        return {}
    eng._safe(eng.conclude, dict(need, decisive=0), "analyst-a", rows, dict(expectation="Observations that decide between two views in the team"), 2, True)
    lines = [f"- [{r['rung']}{r['reliability']}, {r.get('observed') or 'undated'}] {r['claim'][:400]} ({r.get('url', '')})" for r in rows[:20]]
    return {seat: lines for seat, _ in chosen} if lines else {}


def meet(eng, seats):
    """Steps 1 to 5. Returns dict(seats, papers, objections, finals, vote), or None when too few seats could write."""
    today, items = datetime.now(timezone.utc).date(), eng.finding_list()
    sections = {f"D{i}": s for i, s in enumerate((eng.measured or {}).get("sections", []), 1)}
    listing = "\n".join([f"{key} | {need['title']}" for key, need in items.items()] + [f"{key} | measured data: {s['topic']}" for key, s in sections.items()])
    reply = eng._safe(eng.model.ask, "mid", prompts.ASSIGN, ASSIGN,
                      "SEATS:\n" + "\n".join(f"- {s['seat']}: owns {s['owns']}; method: {s['method']}; reads: {s['reads']}" for s in seats) + f"\nITEMS:\n{listing}")
    shares = assign((reply or {}).get("shares", []), seats, [*items, *sections])
    own = {seat: eng.board_text(90000, only={items[k]["id"] for k in keys if k in items}, sections=[sections[k] for k in keys if k in sections])
           for seat, keys in shares.items()}
    tiers = {s["seat"]: ("strong", "mid")[i % 2] for i, s in enumerate(seats)}      # two models: their errors differ
    papers, objections, finals = eng.bodies("position"), eng.bodies("objection"), eng.bodies("final_position")
    rule = house_for(eng)["rule"]

    def write(seat):
        name = seat["seat"]
        draft = lambda again="": eng.model.ask(tiers[name], prompts.PAPER.format(
            today=today, name=name, owns=seat["owns"], method=seat["method"], number=seat["number"], misses=seat["misses"], rule=rule, again=again),
            PAPER, _context(eng) + f"EVIDENCE OF THIS SEAT:\n{own[name]}")
        paper = draft()
        bad = unsupported(paper["evidence"], own[name])
        if bad:                 # one more try, told what was wrong; what is still unsupported is taken out
            paper = eng._safe(draft, "\n\nA first draft cited links that are not in this seat's material: " + ", ".join(link[:200] for link in bad[:5])
                              + ". Cite only what the material contains, and say so where it gives too little.") or paper
            paper["evidence"] = [item for item in paper["evidence"] if not unsupported([item], own[name])]
        eng.b("analysis", run_id=eng.run_id, kind="position", title=name, body=paper)
        papers[name] = paper

    eng._parallel(write, [s for s in seats if s["seat"] not in papers])
    if len(papers) < 3:
        return None
    present = [s for s in seats if s["seat"] in papers]
    show = lambda without: json.dumps({k: v for k, v in papers.items() if k != without}, ensure_ascii=False)

    def attack(seat):
        name = seat["seat"]
        objection = eng.model.ask("mid", prompts.OBJECTION.format(name=name, method=seat["method"]), OBJECTION,
                                  _context(eng) + f"PAPERS:\n{show(name)}\nEVIDENCE OF THIS SEAT:\n{own[name][:60000]}")
        eng.b("analysis", run_id=eng.run_id, kind="objection", title=name, body=objection)
        objections[name] = objection

    eng._parallel(attack, [s for s in present if s["seat"] not in objections])
    against = {}
    for sender, o in objections.items():
        target = next((s["seat"] for s in present if s["seat"].casefold() == o["to"].strip().casefold()), None)
        if target and target != sender:
            against.setdefault(target, []).append(dict(o, sender=sender))
    waiting = [s for s in present if s["seat"] in against and s["seat"] not in finals]
    found = (eng._safe(settle, eng, against, {seat: p["stance"] for seat, p in papers.items()}) or {}) if waiting else {}

    def answer(seat):
        name = seat["seat"]
        new = "\nNEW EVIDENCE, searched for after the objections:\n" + "\n".join(found[name]) if found.get(name) else ""
        final = eng.model.ask(tiers[name], prompts.FINAL.format(name=name), FINAL,
                              _context(eng) + f"PAPER: {json.dumps(papers[name], ensure_ascii=False)}\nOBJECTIONS: {json.dumps(against[name], ensure_ascii=False)}"
                              f"{new}\nEVIDENCE OF THIS SEAT:\n{own[name]}")
        shown = [new, own[name], *(str(x) for o in against[name] for v in o.values() for x in (v if isinstance(v, list) else [v]))]
        final["grounded"] = grounded(final, papers[name], "\n".join(shown))       # stored: a resumed run searches nothing again
        eng.b("analysis", run_id=eng.run_id, kind="final_position", title=name, body=final)
        finals[name] = final

    eng._parallel(answer, waiting)
    return dict(seats=present, papers=papers, objections=objections, finals=finals, vote=tally(papers, finals))


def summary(room):
    """The team's view in a few lines: what the red team attacks."""
    return "\n".join(f"- {seat}: {room['finals'].get(seat, paper)['position']}" for seat, paper in room["papers"].items())


def uncovered(decision, ids):
    """The registered assumptions that no sign would show failing."""
    covered = set()
    for sign in decision["reverses"]:
        given = sign.get("covers")
        for item in given if isinstance(given, list) else [given]:
            # 12, "12" and "[12]" count; a weak chair's other forms are ignored, never a reason to lose the decision.
            if type(item) is int:
                covered.add(item)
            elif isinstance(item, str):
                short = item.strip()[:200]                  # cut first: a pattern over a long model string can backtrack
                if re.fullmatch(r"\[?[\d\s,]*\]?", short):
                    covered.update(map(int, re.findall(r"\d{1,9}", short)))
    return [i for i in ids if i not in covered]


def toothless(decision):
    """The numbers, from 1, of the signs that no act follows."""
    acts = [str(sign.get("then") or "").strip() for sign in decision["reverses"]]
    return [n for n, act in enumerate(acts, 1) if act.casefold().strip(" .") in NO_STOP or LOOK.match(act) and not re.search(r"\d", TIMES.sub("", act))]


def _turned(eng, sign):
    """What the council's own models give once this sign has come: (whether the answer turns, that in words). None when the
    sign names no input of a model."""
    given = sign.get("at")
    changes = {item["input"]: item["value"] for item in (given if isinstance(given, list) else [given])
               if isinstance(item, dict) and isinstance(item.get("input"), str) and type(item.get("value")) in (int, float)}
    values = eng.bodies("options").get("Values") or {}
    requests = values.get("requests") or {}
    option = next((name for name in requests if name.casefold() == str(sign.get("option") or "").strip().casefold()), None)
    model = eng.bodies("case_model").get("Case model") or {}
    known = lambda request: {i["name"] for i in request["inputs"]} & set(changes)
    try:
        if option and len(requests) > 1:
            if not any(map(known, requests.values())):
                return None
            there = {name: calc.at(request, changes) for name, request in requests.items()}
            mine = there.pop(option)
            rival = max(there, key=there.get)
            return mine >= there[rival], (f"at these values {option} comes to {calc.show(mine)} {values['unit']} and {rival} to "
                                          f"{calc.show(there[rival])} {values['unit']}")
        limit = (model.get("result") or {}).get("threshold")
        if limit is None or not known(model["request"]):
            return None
        now = calc.at(model["request"], changes)
        return ((now - limit) * (model["result"]["value"] - limit) <= 0,
                f"at these values the case model gives {calc.show(now)} {model['request']['unit'][:40]}; the answer changes at {calc.show(limit)}")
    except ValueError:                                       # the formula has no value there
        return None


def contradicted(eng, decision):
    """The signs, by number from 1, that leave the answer where it is by the council's own models, each with what they give."""
    checked = {n: _turned(eng, sign) for n, sign in enumerate(decision["reverses"], 1)}
    return {n: f"{found[1]}, so it does not turn the answer" for n, found in checked.items() if found and not found[0]}


def decide(eng, room, forecast, integration, red, case="", register=(), rival=""):
    """Step 6: the chair. Where a registered assumption gets no sign, a sign no act, or a sign to act does not turn the
    council's own model, the chair is asked once more."""
    from . import asking                                     # asking reaches this module through persian
    from .engine import EngineError                          # engine imports this module
    h = house_for(eng)
    context = (_context(eng) + eng.said_text() + eng.intent_text() + case + (asking.register_text(register) if register else "")
               + f"VOTE, counted: {json.dumps(room['vote'], ensure_ascii=False)}\nFORECAST: {json.dumps(forecast, ensure_ascii=False)}\n"
               f"PAPERS: {json.dumps(room['papers'], ensure_ascii=False)}\nOBJECTIONS: {json.dumps(room['objections'], ensure_ascii=False)}\n"
               f"ANSWERS: {json.dumps(room['finals'], ensure_ascii=False)}\n{rival}RED TEAM: {json.dumps(red, ensure_ascii=False)[:6000]}\n"
               f"INTEGRATION: {json.dumps(integration, ensure_ascii=False)[:12000]}")

    def ask(again="", draft=""):
        return eng.model.ask("strong", prompts.DECISION.format(institution=h["institution"], rule=h["rule"], asks=" ".join(h["asks"]), again=again),
                             DECISION, context + draft)
    decision, ids = ask(), [p["id"] for p in register]
    left, idle, wrong = uncovered(decision, ids), toothless(decision), contradicted(eng, decision)
    if left or idle or wrong:
        again = draft = ""
        if left:
            again += (f"\n\nA first draft left assumptions without a sign: no sign covers the assumptions {', '.join(map(str, left))}. "
                      "Add a sign for each, or say under unknown that none can be observed in time.")
        if idle or wrong:
            # The signs are a model's words on untrusted pages: they go with the material, only their numbers into the instruction.
            draft = "\nSIGNS OF THE FIRST DRAFT:\n" + "\n".join(
                f"{n}. {json.dumps(sign, ensure_ascii=False)}" for n, sign in enumerate(decision["reverses"], 1))
        if wrong:
            draft += "\nTHE MODEL AT THESE SIGNS:\n" + "\n".join(f"sign {n}: {text}" for n, text in wrong.items())
            again += (f"\n\nComputed at the values of {', '.join(f'sign {n}' for n in wrong)}, the council's own model does not turn: THE MODEL AT THESE SIGNS "
                      "gives the results. Move the threshold to where the answer turns, or join the conditions that turn it together, and give at again.")
        if idle:
            again += (f"\n\nA first draft named signs that no act follows: {', '.join(f'sign {n}' for n in idle)} of SIGNS OF THE FIRST DRAFT. "
                      "Keep each sign that is worth keeping and say under then what is done on that day, with its amount.")
        try:
            second = ask(again, draft)
            missing = uncovered(second, ids)
            # A second draft that lost something is dropped whole: the first one was a good decision.
            if second["decision"].strip() and len(missing) <= len(left) and len(toothless(second)) <= len(idle) \
                    and len(contradicted(eng, second)) <= len(wrong) \
                    and len(second["reverses"]) >= len(decision["reverses"]) - len({*idle, *wrong}) and (second["reverses"] or not decision["reverses"]):
                decision, left = second, missing
        except EngineError as exc:
            eng.note_error("signs", exc)
    decision = limit({k: v for k, v in decision.items() if k != "unsigned"}, room["vote"])      # only code says what is unsigned
    if left:
        decision["unsigned"] = left
    wrong = contradicted(eng, decision)
    for n, sign in enumerate(decision["reverses"], 1):       # only code says what the model gives
        sign.pop("model_says", None)
        if found := _turned(eng, sign):
            sign["model_says"] = wrong.get(n, found[1])
    eng.b("analysis", run_id=eng.run_id, kind="decision", title="Decision of the meeting", body=dict(decision, vote=room["vote"]))
    return decision


def as_text(room, decision, register=()):
    """For the writer and the editor."""
    if not room:
        return ""
    views = [dict(angle=seat, **{k: paper[k] for k in ("number", "others_assume", "differs", "wrong_if", "wrong_by")}, evidence=paper["evidence"][:5],
                  **{k: room["finals"].get(seat, paper).get(k) for k in ("position", "stance", "probability")}) for seat, paper in room["papers"].items()]
    from . import asking
    unsigned = [p for p in register if p["id"] in (decision or {}).get("unsigned", ())]
    named = "UNSIGNED ASSUMPTIONS, by the numbers under unsigned:\n" + asking.register_lines(unsigned) if unsigned else ""
    return (f"DECISION: {json.dumps(decision, ensure_ascii=False)}\n{named}VOTE: {json.dumps(room['vote'], ensure_ascii=False)}\n"
            f"SEPARATE VIEWS, each written from other evidence: {json.dumps(views, ensure_ascii=False)}\n"
            f"OBJECTIONS: {json.dumps(room['objections'], ensure_ascii=False)}\n")
