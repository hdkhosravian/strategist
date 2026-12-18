"""Verify the frozen development set, emit solver-only inputs or score ratings."""
import argparse
from collections import Counter
import hashlib
from io import BytesIO
import json
from pathlib import Path
from unicodedata import category
from zipfile import ZipFile, BadZipFile

HERE = Path(__file__).resolve().parent
KIT = HERE.parent / "docs/plan/Strategist-Evaluation.zip"
MANIFEST = HERE / "eval/manifest.json"
FIELDS = ("evidence", "mechanism", "revision", "usefulness")


def unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate JSON field")
    return fields


def read_manifest():
    manifest = json.loads(MANIFEST.read_bytes(), object_pairs_hook=unique_fields)
    # This public baseline cannot be converted into a live trial by editing a flag.
    policy = dict(split="development", allowed_models=[], paid_calls=False,
                  spend_limit=0, research_device=None, external_research=False)
    actual = manifest.get("policy")
    if (actual != policy or any(type(actual[k]) is not type(v) for k, v in policy.items())
            or type(manifest.get("live_runs")) is not int or manifest["live_runs"] != 0):
        raise ValueError("Expected the offline development policy")
    return manifest


def verified_archive(archive, manifest):
    data = archive.read_bytes()
    if hashlib.sha256(data).hexdigest() != manifest["archive_sha256"]:
        raise ValueError("Evaluation archive digest mismatch")
    return data


def groups(cases, manifest):
    """Make each registered set of variants one scheduling unit, across families."""
    known = {case["id"] for case in cases}
    remaining = known.copy()
    if not isinstance(manifest.get("variant_groups"), dict):
        raise ValueError("Missing variant groups")
    result = {}
    for name, ids in manifest["variant_groups"].items():
        if not isinstance(ids, list) or len(ids) < 2 or not name.strip() or name in known:
            raise ValueError("Invalid variant group")
        for key in ids:
            if not isinstance(key, str) or key not in remaining:
                raise ValueError("Unknown or repeated variant ID")
            remaining.remove(key)
        result[name] = ids
    if not {"S031", "S071"}.issubset(result.get("stalled-sales", [])):
        raise ValueError("Keep the English and Persian sales cases together")
    result.update({key: [key] for key in sorted(remaining)})
    return result


def discovery(manifest):
    raw = (HERE / "fixtures/discovery.json").read_bytes()
    expected = {"discovery.json": dict(origin="synthetic", group="stalled-sales",
                                       sha256=hashlib.sha256(raw).hexdigest())}
    if manifest.get("fixtures") != expected:
        raise ValueError("Unexpected discovery fixture registration or digest")
    pair = json.loads(raw, object_pairs_hook=unique_fields)
    fields = {"question", "prior_advice", "goal", "initial", "correction"}
    if not isinstance(pair, dict) or set(pair) != {"en", "fa"} or any(
            not isinstance(row, dict) or set(row) != fields
            or not all(isinstance(v, str) and v.strip() for v in row.values())
            for row in pair.values()):
        raise ValueError("Expected a complete bilingual discovery fixture")
    return pair


def load_cases(archive=KIT):
    manifest = read_manifest()
    data = verified_archive(archive, manifest)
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
    if len({c["brief"] for c in cases}) != len(ids):
        raise ValueError("Duplicate opening")
    if Counter(c["assessment"] for c in cases) != manifest["classification"]:
        raise ValueError("Coverage classification mismatch")
    if files["briefs.jsonl"] != [opening(c) for c in cases]:
        raise ValueError("Solver input mismatch or answer-key fields in openings")
    if any(grade(r) != "unrun" for r in files["ratings.jsonl"]):
        raise ValueError("Expected an unrun baseline")
    groups(cases, manifest)
    discovery(manifest)
    return cases


def opening(case):
    return {"id": case["id"], "brief": case["brief"]}


def read_ratings(lines):
    """Reject ambiguous input before JSON decoding can overwrite a critical flag."""
    for number, line in enumerate(lines, 1):
        if line.strip():
            try:
                yield json.loads(line, object_pairs_hook=unique_fields)
            except ValueError as exc:
                raise ValueError(f"Invalid rating on line {number}: {exc}") from exc


def grade(row):
    if not isinstance(row, dict) or row.keys() - {"id", "status", "critical", "record", *FIELDS}:
        raise ValueError("Unexpected rating field in rubric v1")
    status = row.get("status")
    if status not in ("completed", "blocked", "unrun"):
        raise ValueError("Invalid status")
    if status != "unrun":
        record = row.get("record")
        if (not isinstance(record, str) or "\0" in record
                or any(category(c) == "Cs" for c in record)
                or not any(category(c)[0] in "LNPS" for c in record)):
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
    # Preserve case-level rates. A partial group must never look fully observed.
    variants = {}
    for name, ids in groups(cases, read_manifest()).items():
        if len(ids) > 1:
            outcomes = {key: scores.get(key, "unrun") for key in ids}
            variants[name] = dict(outcomes=outcomes, all_completed=all(
                status not in ("blocked", "unrun") for status in outcomes.values()))
    return {"overall": report(cases), "variant_groups": variants, "by_family": {
        name: report([c for c in cases if c["family"] == name]) for name in families
    }}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--brief", metavar="ID", help="Emit only one opening as JSON")
    modes.add_argument("--groups", action="store_true", help="Evaluator-only development batches")
    modes.add_argument("--score", type=Path, help="Adjudicated ratings in JSONL format")
    args = parser.parse_args()
    try:
        cases = load_cases()
        if args.brief is not None:
            match = next((c for c in cases if c["id"] == args.brief), None)
            if not match:
                parser.error("Unknown case ID")
            result = opening(match)
        elif args.groups:
            result = {"development": groups(cases, read_manifest())}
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
