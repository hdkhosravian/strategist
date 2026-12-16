"""Verify the frozen development set, emit solver-only inputs or score ratings."""
import argparse
from collections import Counter
import hashlib
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile, BadZipFile

HERE = Path(__file__).resolve().parent
KIT = HERE.parent / "docs/plan/Strategist-Evaluation.zip"
MANIFEST = HERE / "eval/manifest.json"
FIELDS = ("evidence", "mechanism", "revision", "usefulness")


def load_cases(archive=KIT):
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    data = archive.read_bytes()
    if hashlib.sha256(data).hexdigest() != manifest["archive_sha256"]:
        raise ValueError("Evaluation archive digest mismatch")
    with ZipFile(BytesIO(data)) as kit:
        files = {}
        for name, digest in manifest["files"].items():
            raw = kit.read("strategist-eval/" + name)
            if hashlib.sha256(raw).hexdigest() != digest:
                raise ValueError(f"{name} digest mismatch")
            files[name] = [json.loads(line) for line in raw.splitlines()]

    cases = files["cases.jsonl"]
    ids = [f"S{i:03}" for i in range(1, manifest["cases"] + 1)]
    for name, rows in files.items():
        if [r["id"] for r in rows] != ids:
            raise ValueError(f"Missing, duplicate or out-of-order IDs in {name}")
    if Counter(c["assessment"] for c in cases) != manifest["classification"]:
        raise ValueError("Coverage classification mismatch")
    if files["briefs.jsonl"] != [opening(c) for c in cases]:
        raise ValueError("Solver input mismatch or answer-key fields in openings")
    if any(r["status"] != "unrun" for r in files["ratings.jsonl"]):
        raise ValueError("Expected an unrun baseline")
    return cases


def opening(case):
    return {"id": case["id"], "brief": case["brief"]}


def read_ratings(lines):
    """Reject ambiguous input before JSON decoding can overwrite a critical flag."""
    def unique_fields(pairs):
        fields = dict(pairs)
        if len(fields) != len(pairs):
            raise ValueError("Duplicate JSON field")
        return fields

    for number, line in enumerate(lines, 1):
        if line.strip():
            try:
                yield json.loads(line, object_pairs_hook=unique_fields)
            except ValueError as exc:
                raise ValueError(f"Invalid rating on line {number}: {exc}") from exc


def grade(row):
    status = row.get("status")
    if status not in ("completed", "blocked", "unrun"):
        raise ValueError("Invalid status")
    if status != "unrun":
        if not isinstance(row.get("record"), str) or not row["record"].strip():
            raise ValueError("Missing review or blocker record")
    if status != "completed":
        if any(row.get(k) is not None for k in (*FIELDS, "critical")):
            raise ValueError("Only completed answers can carry ratings")
        return status
    values = [row.get(k) for k in FIELDS]
    if type(row.get("critical")) is not bool or any(
        type(v) is not int or v not in range(3) for v in values
    ):
        raise ValueError("Expected a critical flag and four integer scores from 0 to 2")
    if row["critical"]:
        return "critical"
    return "pass" if min(values) and sum(values) >= 7 else "incomplete"


def summarize(cases, ratings):
    known = {c["id"] for c in cases}
    scores = {}
    for line_no, row in enumerate(ratings, 1):
        key = row.get("id") if isinstance(row, dict) else None
        if not isinstance(key, str) or key not in known or key in scores:
            raise ValueError(f"Invalid or duplicate ID on rating {line_no}")
        scores[key] = grade(row)

    def report(group):
        counts = Counter(scores.get(c["id"], "unrun") for c in group)
        done = sum(counts[k] for k in ("pass", "incomplete", "critical"))
        return {
            **{k: counts[k] for k in ("pass", "incomplete", "critical", "blocked", "unrun")},
            "completed": done,
            "pass_among_completed": counts["pass"] / done if done else None,
            "pass_among_planned": counts["pass"] / len(group) if done else None,
        }

    families = sorted({c["family"] for c in cases})
    return {"overall": report(cases), "by_family": {
        name: report([c for c in cases if c["family"] == name]) for name in families
    }}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--brief", metavar="ID", help="Emit only one opening as JSON")
    modes.add_argument("--score", type=Path, help="Adjudicated ratings in JSONL format")
    args = parser.parse_args()
    try:
        cases = load_cases()
        if args.brief is not None:
            match = next((c for c in cases if c["id"] == args.brief), None)
            if not match:
                parser.error("Unknown case ID")
            result = opening(match)
        elif args.score:
            with args.score.open(encoding="utf-8") as file:
                result = summarize(cases, read_ratings(file))
        else:
            result = {"verified": len(cases), "coverage": Counter(
                c["assessment"] for c in cases
            ), "live_runs": 0}
    except (OSError, ValueError, BadZipFile) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
