"""Rehearse targeted dissent in fresh processes. No workers or network."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def check(condition):
    if not condition:
        raise RuntimeError("Unexpected local review result")


def replay(home):
    command = [sys.executable, "-B", str(Path(__file__).resolve().parents[1] / "strategist.py"),
               "--home", str(home)]
    subprocess.check_call([*command, "init"], stdout=subprocess.DEVNULL)

    def cli(**request):
        return json.loads(subprocess.check_output([*command, "case"], input=json.dumps(request).encode()))

    case = cli(op="create", language="fa", scope="demo", purpose="sale", save_local=True,
               question="آیا نقدینگی تا روز پرداخت کافی است؟")["case_id"]
    panels = []
    for buyer, citation, gap in (("A", "signed", 10), ("B", "memo", 0)):
        opened = cli(op="board", action="open", case_id=case, if_version=1, save_local=True,
                     buyer="A", runway=80, sources=[
                         dict(id="memo", family="sales", kind="summary", buyer="A", days=60),
                         dict(id="copy", family="sales", kind="summary", buyer="A", days=60),
                         dict(id="signed", family="legal", kind="amendment", buyer=buyer, days=90)])

        def board(action, **args):
            return cli(op="board", action=action, case_id=case, board_id=opened["board_id"], **args)

        author, second, critic = opened["tokens"]
        board("submit", token=author, source="memo")
        board("submit", token=second, source="copy")
        check("claims" not in board("status"))
        revealed = board("submit", token=critic, source="signed")
        check(revealed["decision"]["state"] == "needs_exchange")
        raised = board("object", token=critic, source="signed", target=revealed["claims"][0]["id"])
        check(raised["decision"]["state"] == "awaiting_reply")
        board("reply", token=author, source=citation, target=raised["exchange"][0]["id"])
        current = board("status")
        check(current["decision"]["gap_days"] == gap and len(current["exchange"]) == 2)
        check(not current["independent_review"])
        panels.append(opened["board_id"])
        print("Simulated amendment buyer", buyer, current["decision"])

    def weekly(action, **args):
        return cli(op="weekly", action=action, case_id=case, if_version=1, **args)

    first, second = "2026-12-07", "2026-12-14"
    baseline = weekly("open", minutes={first: 600, second: 720}, save_local=True,
                      limit_minutes=720, authority="signed-1", confirm="set-weekly-limit")
    rejected = weekly("propose", if_revision=1, minutes={first: 840, second: 720})
    check(rejected["weeks"][first]["over_minutes"] == 120)
    check(weekly("screen", if_revision=2, board_id=panels[1])["blockers"] == ["weekly"])
    amended = weekly("amend", if_revision=2, week=first, limit_minutes=900, authority="exception",
                     confirm="amend-one-week", owner_token=baseline["owner_token"])
    check(amended["weeks"][second] == baseline["weeks"][second])
    check(weekly("screen", if_revision=3, board_id=panels[0])["blockers"] == ["payment"])
    check(weekly("screen", if_revision=3, board_id=panels[1])["blockers"] == [])
    check(weekly("history")["revisions"][1] == rejected)
    print("14 hours rejected. One-week exception preserved the other cap and the payment veto.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        replay(Path(folder) / "demo")
