"""Rehearse S030 and S023 in a disposable journal. All data is fictional."""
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
    warranty(cli)


def warranty(cli):
    def write(case, op, action, alias, **args):
        result = cli(op=op, case_id=case["case_id"], action=action, source_id=alias,
                     if_version=case["version"], save_local=True, **args)
        case["version"] = result["version"]
        return result

    def after(days):
        return (now + timedelta(days=days)).isoformat()

    now = datetime.now(timezone.utc)
    shared = dict(op="create", scope="demo", purpose="sale", save_local=True)
    old = cli(**shared, language="fa", question="آیا هزینه ضمانت لحاظ شده است؟")
    bid = cli(**shared, language="en", question="Is the new bid covered?")
    observed = dict(origin="observed", parents=[])
    consent = dict(mechanism="warranty", confirm="admit-local", share_until=after(15))
    write(old, "lineage", "register", "warning", **observed)
    write(old, "lineage", "admit", "warning", kind="dissent",
          body="هزینه ضمانت لحاظ نشده است.", **consent)
    invoiced_at = datetime.now(timezone.utc).isoformat()
    write(old, "lineage", "register", "invoice", **observed)
    write(old, "lineage", "admit", "invoice", kind="outcome",
          body="هزینه تعمیرات از سود بیشتر شد.", **consent)
    write(old, "lineage", "register", "review", origin="derived", parents=["warning", "invoice"])
    lesson = write(old, "lesson", "review", "review", confirm="review-warranty",
                   dissent="warning", outcome="invoice", unit="toman", margin_before=100,
                   claims=140, recovered=20, invoiced_at=invoiced_at, valid_until=after(15),
                   share_until=after(15))
    check(lesson["margin_after"] == -20 and lesson["status"] == "provisional")

    risk = dict(bid="new", unit="rial", exposure=200)
    request = dict(op="lesson", action="check", case_id=bid["case_id"], lesson_id=lesson["note_id"],
                   reserve=0, warranty_from=after(1), warranty_until=after(10), **risk)
    before = cli(**request, if_version=bid["version"])
    check(before["shortfall"] == 200 and before["state"] == "review_required")
    write(bid, "lineage", "register", "policy", **observed)
    proof = write(bid, "lesson", "coverage", "policy", confirm="reviewed-coverage",
                  starts=after(-1), through=after(30), payout_limit=200, deductible=0, **risk)
    covered = cli(**request, if_version=bid["version"], policy_id=proof["note_id"])
    check(covered["state"] == "covered" and covered["shortfall"] == 0
          and covered["scope"] == "warranty_only")
    write(old, "lineage", "withdraw", "warning", confirm="withdraw-source")
    notes = cli(op="recall", case_id=bid["case_id"], mechanisms=["warranty"])["notes"]
    check(lesson["note_id"] not in {note["note_id"] for note in notes})
    print("Separate bid showed a 200-rial gap, then full warranty coverage. Withdrawal removed the lesson.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        replay(Path(folder) / "demo")
