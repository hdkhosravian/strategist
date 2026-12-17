"""Rehearse S030 in a disposable journal. Every interview is fictional."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def check(condition):
    if not condition:
        raise RuntimeError("Unexpected source review result")


def replay(home):
    command = [sys.executable, "-B", str(Path(__file__).resolve().parents[1] / "strategist.py"),
               "--home", str(home)]
    subprocess.check_call([*command, "init"], stdout=subprocess.DEVNULL)

    def cli(**request):
        return json.loads(subprocess.check_output([*command, "case"], input=json.dumps(request).encode()))

    def create(question):
        return cli(op="create", language="fa", scope="demo", purpose="sale", question=question,
                   save_local=True)["case_id"]

    case = create("آیا قیمت تأیید شده است؟")
    peer = create("مبنای قیمت چیست؟")
    version = 1

    def write(action, source_id, **args):
        nonlocal version
        result = cli(op="lineage", action=action, source_id=source_id, case_id=case,
                     if_version=version, save_local=True, **args)
        version = result["version"]
        return result

    def recall():
        return cli(op="recall", case_id=peer, mechanisms=["price"], query="قیمت")["notes"]

    write("register", "sim", origin="synthetic", parents=[])
    parent = "sim"
    for i in range(5):
        alias = f"copy-{i}"
        check(write("register", alias, origin="derived", parents=[parent])["state"] == "quarantined")
        parent = alias
    trace = cli(op="lineage", action="trace", source_id="sim", case_id=case)
    check(len(trace["affected"]) == 6 and all(not row["note_id"] for row in trace["affected"]))
    check(not recall())
    print("One simulated customer and five repetitions. No journal notes admitted.")

    write("register", "interview", origin="observed", parents=[])
    check(not recall())
    expiry = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    write("admit", "interview", kind="observation", confirm="admit-local",
          mechanism="price", body="خریدار قیمت را تأیید کرد.", share_until=expiry)
    write("register", "check", origin="derived", parents=["interview"])
    write("admit", "check", kind="lesson", confirm="admit-local", basis="interview",
          mechanism="price", body="قیمت را از خریدار بپرسید.", exception="قرارداد ثابت",
          valid_until=expiry, share_until=expiry)
    check(len(recall()) == 2)
    result = write("withdraw", "interview", confirm="withdraw-source")
    check(len(result["affected"]) == 2 and not recall())
    print("Fresh interview and provisional lesson recalled, then withdrawn together.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        replay(Path(folder) / "demo")
