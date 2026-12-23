"""Set up a dedicated local Hermes home and launch the strategy council."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import re
import tempfile

ROOT = Path(__file__).resolve().parent
SKILL = Path("skills/strategy-council")
MARKER = ".strategy-council-home"
TOOLS = "skills,clarify,delegation"
PLUGIN_REVISION = "a2cd37a61a887b9f82125be046bb7e096e349610"
REFERENCES = ("analyst", "bargaining", "continuity", "deliberation", "discovery",
              "evidence", "industries", "investigation", "lenses", "method", "persian", "portfolio")


def bundle():
    sources = {
        Path("config.yaml"): ROOT / "hermes/config.yaml",
        Path("SOUL.md"): ROOT / "hermes/SOUL.md",
        SKILL / "SKILL.md": ROOT / SKILL / "SKILL.md",
    }
    for name in REFERENCES:
        rel = SKILL / "references" / f"{name}.md"
        sources[rel] = ROOT / rel
    for path in sources.values():
        if any(p.is_symlink() for p in (path, *path.parents)) or not path.is_file():
            raise ValueError("Unsafe bundle source")
    return sources


def check_installation(home):
    if any(p.is_symlink() for p in (home, *home.parents, home / "workspace")):
        raise ValueError("Linked profile directory")
    if not (home / MARKER).is_file():
        raise ValueError(f"Run init for {home} first.")
    if not (home / "workspace").is_dir():
        raise ValueError(f"Missing workspace directory in {home}.")
    for rel in bundle():
        if not (home / rel).is_file():
            raise ValueError(f"Incomplete installation. Missing {rel} in {home}.")

    status = profile_status(home)
    if not status["complete"] and (home / MARKER).stat().st_size:
        raise ValueError("Invalid snapshot manifest. Preserve this home and stage a new one.")


def profile_status(home):
    """Compare only managed files. Never expose settings or follow linked components."""
    def checked(rel):
        path = home / rel
        if any(p.is_symlink() for p in (path, *path.parents)):
            raise ValueError("Linked profile component")
        if not path.exists():
            return None
        if not path.is_file() or path.stat().st_nlink != 1 or path.stat().st_size > 2**20:
            raise ValueError("Unsafe profile component")
        return path.read_bytes()

    from council.policy import unique_pairs
    if (home / "workspace").is_symlink():
        raise ValueError("Linked workspace")
    marker = checked(Path(MARKER))
    manifest = json.loads(marker, object_pairs_hook=unique_pairs) if marker else {}
    sources = bundle()
    if not isinstance(manifest, dict) or (manifest and (manifest.get("format") != 1
                     or not isinstance(manifest.get("files"), dict))):
        raise ValueError("Unknown snapshot format")
    baseline = manifest.get("files", {})
    rows = {}
    for rel, source in sources.items():
        old = baseline.get(str(rel))
        data = checked(rel)
        current = sha256(data).hexdigest() if data is not None else None
        proposed = sha256(source.read_bytes()).hexdigest()
        if current is None:
            state = "missing"
        elif current == proposed:
            state = "matches"
        elif not old:
            state = "unknown-baseline"
        elif current == old:
            state = "update"
        elif old == proposed:
            state = "owner-edit"
        else:
            state = "conflict"
        rows[str(rel)] = state
    extra = sum(1 for path in (home / SKILL).rglob("*")
                if path.relative_to(home) not in sources and (path.is_symlink() or not path.is_dir()))
    present = marker is not None and (home / "workspace").is_dir() and "missing" not in rows.values()
    valid = (manifest.keys() == {"format", "files"} and type(manifest["format"]) is int
             and set(baseline) == set(rows) and all(isinstance(v, str) and
             re.fullmatch("[0-9a-f]{64}", v) for v in baseline.values()))
    current = present and not extra and all(v == "matches" for v in rows.values())
    trusted = valid and all(baseline[str(k)] == sha256(path.read_bytes()).hexdigest()
                            for k, path in sources.items())
    return dict(files=rows, unexpected_skill_files=extra, structurally_present=present,
                complete=present and valid, manifest_valid=valid, matches_bundle=current,
                baseline_known=trusted, approved_runtime=False, legacy=marker == b"")


def initialize(home):
    """Create one self-contained snapshot. Never merge secrets or replace a home."""
    if home.exists():
        if (home / MARKER).is_file():
            check_installation(home)
            print(f"Already initialized at {home}. Existing files left unchanged.")
            return
        raise ValueError(f"{home} already exists. Choose a new directory with --home.")
    # Read the complete bundle before creating anything. Exclude unrelated files.
    contents = {rel: source.read_bytes() for rel, source in bundle().items()}
    if any(p.is_symlink() for p in (home, *home.parents)):
        raise ValueError("Linked profile directory")
    home.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=home.parent, prefix=".council-") as folder:
        stage = Path(folder) / "snapshot"
        _install(stage, contents)
        status = profile_status(stage)
        if not (status["baseline_known"] and status["matches_bundle"]):
            raise ValueError("Incomplete staged installation")
        if home.exists() or home.is_symlink():
            raise ValueError("Target changed during installation")
        stage.rename(home)
    print(f"Installed configuration and strategy-council in {home}")


def _install(home, contents):
    home.mkdir(mode=0o700)
    (home / "workspace").mkdir(mode=0o700)
    for rel, data in contents.items():
        dest = home / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as stream:
            stream.write(data)
        dest.chmod(0o600)
    manifest = {str(rel): sha256(data).hexdigest() for rel, data in contents.items()}
    with (home / MARKER).open("x") as stream:
        json.dump(dict(format=1, files=manifest), stream)
    (home / MARKER).chmod(0o600)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, default=Path.home() / ".hermes-strategist",
                        help="Dedicated runtime directory outside this checkout")
    parser.add_argument("command", choices=["init", "profile-status", "case", "advise", "model", "chat", "skills",
                                            "install-routes", "routes", "show-routes"],
                        help="case reads local JSON requests. advise sends a confirmed brief to Hermes")
    parser.add_argument("--web", action="store_true", help="Allow public web research in this chat")
    parser.add_argument("--calculators", action="store_true",
                        help="Offer the local council calculators (configure mcp_servers.council first)")
    args = parser.parse_args(argv)
    if args.web and args.command != "chat":
        parser.error("--web is for chat only")
    if args.calculators and args.command != "chat":
        parser.error("--calculators is for chat only")
    requested = args.home.expanduser().absolute()
    if any(p.is_symlink() for p in (requested, *requested.parents)):
        parser.error("Use an unlinked dedicated directory")
    home = requested.resolve()
    if any(home.is_relative_to(base) for base in (ROOT, (Path.home() / ".hermes").resolve())):
        parser.error("Use a separate home outside the repository and the default Hermes home.")
    if args.command == "profile-status":
        print(json.dumps(profile_status(home), indent=2))
        return 0
    if args.command == "init":
        initialize(home)
        return 0
    check_installation(home)
    if args.command != "case" and not profile_status(home)["complete"]:
        raise ValueError("Legacy profile. Stage and verify a new profile before launching Hermes.")
    if args.command in ("case", "advise"):
        from council.cli import run
        return run(home, sys.stdin, advise=args.command == "advise")
    hermes = shutil.which("hermes")
    if not hermes:
        parser.error("Install Hermes Agent and make its hermes executable available on PATH.")
    commands = {
        "model": ["model"],
        "install-routes": ["plugins", "install", "advanced-delegation",
                           "--ref", PLUGIN_REVISION, "--enable"],
        "routes": ["delegation", "config"],
        "show-routes": ["delegation", "config", "--show"],
        "skills": ["skills", "list"],
        "chat": ["chat", "--cli", "--skills", "strategy-council",
                 "--toolsets", TOOLS + (",web" if args.web else "") + (",mcp-council" if args.calculators else "")],
    }
    env = dict(os.environ, HERMES_HOME=str(home))
    return subprocess.call([hermes, *commands[args.command]], cwd=home / "workspace", env=env)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as error:
        sys.exit(str(error))
