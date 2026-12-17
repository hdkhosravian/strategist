"""Reproduce the frozen audit with the pinned Hermes interpreter. No live trials."""
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

from review import benchmark

ROOT = benchmark.HERE.parent


def check_hermes(directory, env, expected):
    # Check what the isolated audit process will actually import.
    probe = """from importlib.util import find_spec
from pathlib import Path
import sys
if sys.version_info[:2] != (3, 14):
    sys.exit('Use the Hermes Python 3.14 environment')
for name in ('hermes_cli', 'agent', 'tools'):
    spec = find_spec(name)
    if not spec or not spec.origin:
        sys.exit('Install pinned Hermes in editable mode first')
    print(Path(spec.origin).resolve().parents[1])
"""
    roots = subprocess.check_output([sys.executable, "-IB", "-c", probe],
                                    cwd=directory, env=env, text=True).splitlines()
    if len(roots) != 3 or len(set(roots)) != 1:
        raise ValueError("Hermes imports must come from one source checkout")
    git = ["git", "-C", roots[0]]
    if (subprocess.check_output([*git, "rev-parse", "HEAD"], env=env, text=True).strip() != expected
            or subprocess.check_output([*git, "status", "--porcelain"], env=env)):
        raise ValueError("Expected a clean checkout of the pinned Hermes commit")


def reproduce(directory):
    manifest = benchmark.read_manifest()
    cases = benchmark.load_cases()
    # Do not inherit provider settings, user profiles or Python import overrides.
    env = dict(PATH=os.defpath, HOME=str(directory), HERMES_HOME=str(directory / "profile"),
               LANG="C.UTF-8", GIT_TERMINAL_PROMPT="0")
    check_hermes(directory, env, manifest["hermes"])
    repo = directory / "historical"
    subprocess.run(["git", "clone", "--quiet", "--local", "--no-hardlinks", "--no-checkout",
                    str(ROOT), str(repo)], check=True, env=env)
    subprocess.run(["git", "-C", str(repo), "checkout", "--quiet", "--detach",
                    manifest["baseline"]], check=True, env=env)

    def run(*args):
        return json.loads(subprocess.check_output([sys.executable, "-IB", *args],
                                                  cwd=directory, env=env))

    # Only execute the reviewed kit. Never extract arbitrary paths or run a supplied ZIP.
    data = benchmark.verified_archive(benchmark.KIT, manifest)
    with ZipFile(BytesIO(data)) as archive:
        for name in ("audit.py", "replay.py", "score.py", "cases.jsonl", "ratings.jsonl"):
            (directory / name).write_bytes(archive.read("strategist-eval/" + name))
        audit = run("audit.py", str(repo))
        replay = run("replay.py")
        for name, result in (("audit", audit), ("replay", replay)):
            if result != json.loads(archive.read(f"strategist-eval/{name}.json")):
                raise ValueError(f"{name} differs from the frozen result")

    ratings = run("score.py", "ratings.jsonl")
    current = benchmark.summarize(cases, [])
    # The archived scorer omits empty counters.
    for counts in [ratings["overall"], *ratings["by_family"].values()]:
        for status in ("pass", "incomplete", "critical", "blocked"):
            counts.setdefault(status, 0)
    if ratings != {key: current[key] for key in ("overall", "by_family")}:
        raise ValueError("Unrun rating totals differ from the frozen scorer")

    suite = """import unittest
tests = unittest.defaultTestLoader.discover("review")
result = unittest.TextTestRunner().run(tests)
if not result.wasSuccessful() or result.skipped or not result.testsRun:
    raise SystemExit("Require a nonempty current suite with no failures or skips")
print(result.testsRun)
"""
    count = int(subprocess.check_output([sys.executable, "-B", "-c", suite], cwd=ROOT, env=env))
    return dict(baseline=audit["commit"], hermes=manifest["hermes"],
                historical_tests=audit["offline_tests"], current_tests=count,
                references=len(audit["reference_sha256"]),
                replay_branches=replay["branches"], ratings=ratings["overall"],
                policy=manifest["policy"], live_runs=0)


if __name__ == "__main__":
    try:
        with tempfile.TemporaryDirectory() as folder:
            print(json.dumps(reproduce(Path(folder)), indent=2))
    except subprocess.CalledProcessError as error:
        sys.exit(f"Phase 0 check failed with exit status {error.returncode}")
    except (OSError, ValueError) as error:
        sys.exit(f"Phase 0 check failed: {error}")
