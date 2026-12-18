"""One fixed transfer, one contingent rebate and risk-neutral responses."""
from fractions import Fraction

from .analysis import _exact, _label, _number
from .policy import text


def _payoffs(response, terms):
    if not isinstance(response, dict) or response.keys() != {"name", "cost", "outcomes"}:
        raise ValueError("Supply each response name, partner cost and outcome list")
    cost = _number(response["cost"])
    if cost < 0 or not isinstance(response["outcomes"], list):
        raise ValueError("Invalid response cost or outcome list")
    mass = paid = rebate = Fraction(0)
    for outcome in response["outcomes"]:
        if not isinstance(outcome, dict) or outcome.keys() != {"paid", "probability"}:
            raise ValueError("Supply paid quantity and probability")
        count = outcome["paid"]
        probability = _number(outcome["probability"])
        if type(count) is not int or count < 0 or not 0 <= probability <= 1:
            raise ValueError("Invalid paid quantity or probability")
        mass += probability
        paid += probability * count
        if count >= terms["threshold"]:
            rebate += probability * terms["rebate"]
    if mass != 1:
        raise ValueError("Outcome probabilities must sum to one per response")
    owner = paid * terms["owner_margin"] - terms["owner_cost"] - rebate
    partner = paid * terms["partner_margin"] - cost + rebate
    return owner, partner


def partnership(request):
    request = request.copy()
    direction = request.pop("fee_direction", "partner_pays")
    if direction not in ("partner_pays", "owner_pays"):
        raise ValueError("Choose owner_pays or partner_pays")
    fields = {"owner_margin", "partner_margin", "owner_cost", "fee", "rebate",
              "owner_outside", "partner_outside"}
    if request.keys() != fields | {"op", "unit", "threshold", "responses"}:
        raise ValueError("Missing or unexpected partnership fields")
    unit = text(request["unit"], "unit")
    terms = {field: _number(request[field]) for field in fields}
    threshold = request["threshold"]
    if type(threshold) is not int or threshold < 1:
        raise ValueError("Rebate threshold must be a positive whole quantity")
    terms["threshold"] = threshold
    fee = terms["fee"]
    if min(fee, terms["owner_cost"], terms["rebate"]) < 0:
        raise ValueError("Fee, cost and rebate must be nonnegative")
    if direction == "owner_pays":
        fee = -fee
    if not isinstance(request["responses"], list) or not request["responses"]:
        raise ValueError("Provide possible responses")

    results, owners, partners = {}, {}, {}
    for response in request["responses"]:
        owner, partner = _payoffs(response, terms)
        name = _label(response["name"], "name")
        if name in results:
            raise ValueError("Duplicate response")
        low = max(Fraction(0), terms["owner_outside"] - owner)
        high = partner - terms["partner_outside"]
        if direction == "owner_pays":
            low, high = max(Fraction(0), -high), owner - terms["owner_outside"]
        owners[name], partners[name] = owner + fee, partner - fee
        results[name] = dict(owner=_exact(owners[name]), partner=_exact(partners[name]),
                             min_fee=_exact(low), max_fee=_exact(high), interval_exists=low <= high)

    # The partner chooses after signing. Compare outside options before signing.
    best = max(partners.values())
    responses = sorted(name for name, value in partners.items() if value == best)
    possible = [owners[name] for name in responses]
    if best < terms["partner_outside"] or max(possible) < terms["owner_outside"]:
        status = "decline"
    elif len(responses) > 1:
        status = "resolve_tie"
    else:
        status = "eligible"
    return dict(unit=unit, fee_direction=direction, decision_authorized=False,
                owner_indifferent=terms["owner_outside"] in possible,
                selection_required=(len(responses) > 1 or best == terms["partner_outside"]
                                    or terms["owner_outside"] in possible),
                responses=results, best_responses=responses, status=status,
                owner_if_signed=[_exact(value) for value in possible],
                partner_indifferent=best == terms["partner_outside"])
