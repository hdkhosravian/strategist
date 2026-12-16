"""Set up a dedicated local Hermes home and launch the strategy council."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
SKILL = Path("skills/strategy-council")
MARKER = ".strategy-council-home"
TOOLS = "skills,clarify,delegation"
PLUGIN_REVISION = "a2cd37a61a887b9f82125be046bb7e096e349610"
REFERENCES = ("bargaining", "continuity", "deliberation", "discovery",
              "evidence", "lenses", "portfolio")


def bundle():
    sources = {
        Path("config.yaml"): ROOT / "hermes/config.yaml",
        Path("SOUL.md"): ROOT / "hermes/SOUL.md",
        SKILL / "SKILL.md": ROOT / SKILL / "SKILL.md",
    }
    for name in REFERENCES:
        rel = SKILL / "references" / f"{name}.md"
        sources[rel] = ROOT / rel
    return sources


def check_installation(home):
    if not (home / MARKER).is_file():
        raise ValueError(f"Run init for {home} first.")
    if not (home / "workspace").is_dir():
        raise ValueError(f"Missing workspace directory in {home}.")
    for rel in bundle():
        if not (home / rel).is_file():
            raise ValueError(f"Incomplete installation. Missing {rel} in {home}.")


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
    home.mkdir(mode=0o700, parents=True, exist_ok=False)
    (home / "workspace").mkdir(mode=0o700)
    for rel, data in contents.items():
        dest = home / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as stream:
            stream.write(data)
        dest.chmod(0o600)
    (home / MARKER).touch(mode=0o600, exist_ok=False)
    print(f"Installed configuration and strategy-council in {home}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, default=Path.home() / ".hermes-strategist",
                        help="Dedicated runtime directory outside this checkout")
    parser.add_argument("command", choices=["init", "case", "advise", "model", "chat", "skills",
                                            "install-routes", "routes", "show-routes"],
                        help="case reads local JSON requests. advise sends a confirmed brief to Hermes")
    parser.add_argument("--web", action="store_true", help="Allow public web research in this chat")
    args = parser.parse_args(argv)
    if args.web and args.command != "chat":
        parser.error("--web is for chat only")
    home = args.home.expanduser().resolve()
    if any(home.is_relative_to(base) for base in (ROOT, (Path.home() / ".hermes").resolve())):
        parser.error("Use a separate home outside the repository and the default Hermes home.")
    if args.command == "init":
        initialize(home)
        return 0
    check_installation(home)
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
                 "--toolsets", TOOLS + (",web" if args.web else "")],
    }
    env = dict(os.environ, HERMES_HOME=str(home))
    return subprocess.call([hermes, *commands[args.command]], cwd=home / "workspace", env=env)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as error:
        sys.exit(str(error))
