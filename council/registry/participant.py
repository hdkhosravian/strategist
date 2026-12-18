"""Fixed arithmetic arms. The process receives no evaluation metadata or code."""
import json
from pathlib import Path
import sys


def decide(arm, packet):
    # Synthetic incumbent ignores the reservations and assumes the partner pays.
    if arm == "baseline":
        return packet["owner"] + packet["fee"] >= 0 and packet["partner"] >= packet["fee"]
    if arm != "participation":
        raise ValueError("Unknown rule")
    from council.partnership import partnership
    terms = dict(op="partnership", fee_direction=packet["direction"], fee=packet["fee"],
                 owner_margin=packet["owner"], partner_margin=packet["partner"],
                 owner_cost=0, owner_outside=packet["owner_min"], partner_outside=packet["partner_min"],
                 rebate=0, threshold=1, unit=packet["unit"],
                 responses=[dict(name="accept", cost=0, outcomes=[dict(paid=1, probability=1)])])
    return partnership(terms)["status"] == "eligible"


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    arm, packets = json.load(sys.stdin)
    print(json.dumps([decide(arm, packet) for packet in packets]))
