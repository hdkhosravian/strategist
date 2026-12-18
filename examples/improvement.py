"""Disposable offline negotiation trial through the journal CLI."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def offer(language, fee, outside, direction="partner_pays"):
    return dict(language=language, fee=fee, owner=20, partner=15, owner_min=10,
                partner_min=outside, direction=direction, unit="rial" if language == "en" else "toman")


def fixtures():
    return [
        dict(family="positive", packet=offer("en", 6, 10), expected=False),
        dict(family="reverse", packet=offer("fa", 4, 19, "owner_pays"), expected=True),
        dict(family="control", packet=offer("fa", 0, 0), expected=True),
        dict(family="infeasible", packet=offer("en", 16, -2), expected=True),
    ]


def propose(send, expires, permissions=None):
    send(action="diagnose", expires=expires, confirm="synthetic-only",
         packet=offer("en", 5, 11), expected=False, severity="material",
         cause="procedure", alternative="input")
    return send(action="propose_change", patch="participation", permissions=permissions or [])


def compare(send, expires):
    candidate = propose(send, expires)["candidate"]
    frozen = send(action="freeze", fixtures=fixtures(), candidate=candidate)
    report = send(action="evaluate", fixtures=fixtures(), registration=frozen["registration"])
    # Private synthetic coordinator only. Never display or forward the release secret.
    return dict(report, release=frozen["capabilities"]["release"])


def main():
    with tempfile.TemporaryDirectory() as folder:
        command = [sys.executable, "-B", str(Path(__file__).resolve().parents[1] / "strategist.py"),
                   "--home", str(Path(folder) / "trial")]
        subprocess.check_output(command + ["init"])

        def call(**request):
            return json.loads(subprocess.check_output(command + ["case"], input=json.dumps(request).encode()))

        ref = call(op="create", language="en", scope="demo", purpose="sale",
                   question="Do both parties participate?", save_local=True)

        def send(**fields):
            return call(op="improvement", ref="pilot", case_id=ref["case_id"], if_version=1,
                        save_local=True, **fields)

        report = compare(send, (datetime.now(timezone.utc) + timedelta(days=1)).isoformat())
        report.pop("release")
        print(json.dumps(report))


if __name__ == "__main__":
    main()


def warnings():
    def case(name, expiration, expected, first, second, lang):
        return dict(family=name, language=lang, deadline=expiration, available="2026-03-01T00:00Z",
                    expected=expected, first=first, second=second, miss_cost=40, hold_cost=25,
                    first_ms=20, second_ms=25, budget_ms=60, unit="rial")
    return [case("tax", "2026-02-28T23:59Z", True, False, True, "fa"),
            case("collection", "2026-03-01T00:00Z", False, False, True, "en"),
            case("settlement", "2026-03-03T00:00Z", False, False, True, "fa"),
            case("unresolved", "2026-03-04T00:00Z", False, None, False, "en")]
