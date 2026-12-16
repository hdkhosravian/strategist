"""Recompute paired comparisons from Kim et al. (2026), standard library only.

Pass the authors' original CSV as an argument for offline use. With no argument
this downloads only the exact pinned file. No upstream code is executed.
"""
import csv
import hashlib
import io
import sys
import urllib.request
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from statistics import mean

URL = ("https://raw.githubusercontent.com/ybkim95/agent-scaling/"
       "a7d389045256e5904a502b6660f9018a22309680/data/Source_Data_Fig1_Fig2.csv")
SHA256 = "402a9fea7430bf4dbf1645c8bafd7850811ffb5bb331568e8088d85c4dc9ffd9"
SOLO = "single-agent"
TEAMS = ("centralized", "decentralized", "hybrid", "independent")
NAMES = {SOLO, *("multi-agent-" + name for name in TEAMS)}


def load(raw):
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError("Unexpected CSV version or bytes. Use the unmodified pinned file.")
    scores = defaultdict(dict)
    for row in csv.DictReader(io.StringIO(raw.decode("utf-8"))):
        case = row["dataset"], row["model"]
        arch = row["architecture"]
        score = Decimal(row["performance"])
        if arch in scores[case] or not 0 <= score <= 1:
            raise ValueError((case, arch, score))
        scores[case][arch] = score
    if len(scores) != 52 or any(set(row) != NAMES for row in scores.values()):
        raise ValueError("Expected 52 complete five-way comparisons.")
    return scores


def summarize(rows, name):
    """Count wins, ties, losses and report unweighted mean difference in points."""
    delta = [r["multi-agent-" + name] - r[SOLO] for r in rows]
    return (sum(x > 0 for x in delta), delta.count(0),
            sum(x < 0 for x in delta), mean(delta) * 100)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        with urllib.request.urlopen(URL, timeout=30) as response:
            data = response.read()
    else:
        data = Path(sys.argv[1]).read_bytes()
    scores = load(data)
    print("Paired vs solo: W/T/L and mean score change in percentage points")
    print(f"{'Task':30}" + "".join(f"{n:>20}" for n in TEAMS))
    for label in sorted({k[0] for k in scores}) + ["All"]:
        rows = [r for (task, _), r in scores.items() if label in (task, "All")]
        cells = []
        for name in TEAMS:
            w, t, l, change = summarize(rows, name)
            cells.append(f"{w}/{t}/{l} {change:+.2f}".rjust(20))
        print(f"{label:30}" + "".join(cells))
