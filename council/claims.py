"""Check explicit citations against a frozen, owner-declared payment register."""


def check_target(messages, register, sender, action, target, source):
    lookup = {m["id"]: m for m in messages}
    if any((m["sender"], m["kind"], m["target"]) == (sender, action, target)
           for m in messages):
        raise ValueError("A sealed submission cannot be overwritten")
    if action == "submit" and target == "":
        return
    parent = lookup.get(target)
    if not parent or len(messages) < 3:
        raise ValueError("Target must be a revealed message on this board")
    if action == "object" and parent["kind"] == "submit" and parent["sender"] != sender:
        original = register[parent["source"]]
        cited = register[source]
        if (original["days"], original["buyer"]) != (cited["days"], cited["buyer"]):
            return
    if action == "reply" and parent["kind"] == "object":
        if lookup[parent["target"]]["sender"] == sender:
            return
    raise ValueError("Expected a contrary citation from a nonauthor or a targeted author's reply")


def resolve(register, buyer, runway, messages):
    """Treat conflicting applicable originals and uncertain scope as unresolved."""
    facts = list(register.values())
    result = dict(families=sorted({f["family"] for f in facts}))
    if any(f["buyer"] is None for f in facts):
        return dict(result, state="scope_unknown")
    scoped = [f for f in facts if f["buyer"] == buyer]
    terms = [f for f in scoped if f["kind"] == "amendment"] or scoped
    if not terms:
        return dict(result, state="no_applicable_terms")
    if len({f["days"] for f in terms}) != 1:
        return dict(result, state="conflicting_terms")
    winners = {f["id"] for f in terms}
    days = terms[0]["days"]
    result.update(basis=sorted(winners), excluded=sorted(f["id"] for f in facts if f not in scoped))
    claims = {m["id"]: m["source"] for m in messages if m["kind"] == "submit"}
    replies = {m["target"]: m["source"] for m in messages if m["kind"] == "reply"}
    addressed = set()
    for objection in messages:
        if objection["kind"] != "object":
            continue
        reply = replies.get(objection["id"])
        if reply is None:
            return dict(result, state="awaiting_reply")
        if reply not in winners:
            return dict(result, state="disputed")
        addressed.update((claims[objection["target"]], objection["source"]))
    # One exchange can cover copies of a single premise, never unrelated evidence.
    def premise(ref):
        fact = register[ref]
        return fact["family"], fact["buyer"], fact["kind"], fact["days"]

    contrary = {premise(ref) for ref in claims.values()
                if register[ref]["days"] != days or register[ref]["buyer"] != buyer}
    if not contrary.issubset({premise(ref) for ref in addressed}):
        return dict(result, state="needs_exchange")
    return dict(result, state="hold" if days > runway else "within_runway",
                days=days, runway=runway, gap_days=max(0, days - runway))
