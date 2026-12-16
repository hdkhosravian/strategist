"""Rehearse a lost response and stale review with a disposable CLI journal."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def check(condition):
    if not condition:
        raise RuntimeError("Unexpected provider rehearsal outcome")


def replay(home):
    launcher = Path(__file__).resolve().parents[1] / "strategist.py"
    command = [sys.executable, "-B", str(launcher), "--home", str(home)]
    subprocess.check_call([*command, "init"], stdout=subprocess.DEVNULL)

    def cli(discard=False, **request):
        process = subprocess.run([*command, "case"], input=json.dumps(request).encode(),
                                 stdout=subprocess.DEVNULL if discard else subprocess.PIPE, check=True)
        if not discard:
            return json.loads(process.stdout)

    def simulate(action, **args):
        return cli(op="provider_sim", action=action, **args)

    def create(question, language):
        return cli(op="create", language=language, scope="demo", purpose="approval",
                   question=question, save_local=True)["case_id"]

    sale = create("آیا تأیید پرداخت به تأخیر می‌افتد؟", "fa")
    other = create("Will support hours displace the pilot?", "en")
    simulate("start", run_id="demo", credit_limit=40, call_limit=2, seconds=1200,
             save_local=True, confirm="simulate-only")
    brief = dict(route="sim-retry", digest=sha256("شرط امضا".encode()).hexdigest())
    held = simulate("reserve", run_id="demo", case_id=sale, if_version=1,
                    task="review", save_local=True, **brief)
    # Lose the entire dispatch response. No IDs are passed to the recovery request.
    simulate("dispatch", run_id="demo", case_id=sale, task_id=held["task"]["id"],
             confirm="simulate-dispatch", scenario="retried", discard=True, **brief)
    queued = simulate("reserve", run_id="demo", case_id=other, if_version=1,
                      task="check", save_local=True, route="sim-single",
                      digest=sha256(b"support hours").hexdigest())
    check(queued["task"]["reason"] == "budget")
    cli(op="record", case_id=sale, if_version=1, save_local=True, kind="constraint",
        mechanism="approval", body="فقط پیش‌پرداخت", source="owner")
    pending, = simulate("pending", case_id=sale)["pending"]
    check(pending["state"] == "unknown" and pending["reason"] == "stale")
    task = dict(run_id=pending["run_id"], task_id=pending["task_id"], case_id=sale)
    check(simulate("reconcile", **task)["budget"]["reserved_credits"] == 40)
    simulate("publish", attempt_id=pending["attempt_id"], **task)
    result = simulate("reconcile", **task)
    check(result == simulate("reconcile", **task))
    check(result["task"]["state"] == "quarantined" and result["independent_review"] == "missing")
    check(result["budget"]["spent_calls"] == 2 and result["budget"]["spent_credits"] == 40)
    check(simulate("pending", case_id=sale)["pending"] == [])
    check(simulate("stop", run_id=pending["run_id"])["budget"]["reserved_calls"] == 0)
    print("Lost dispatch response recovered. Second case queued. Revised brief quarantined the reply.")
    print("Settled 2 simulated calls and 40 credits once. Independent review missing. No live calls.")

    # The target case stays at version one. Only the source permission changes.
    run = simulate("start", run_id="consent", credit_limit=30, call_limit=1, seconds=1200,
                   save_local=True, confirm="simulate-only")
    expiry = run["budget"]["deadline"]
    note = dict(case_id=sale, kind="observation", source="fixture", mechanism="signature",
                body="تأیید پرداخت", save_local=True)
    saved = cli(op="record", if_version=2, share_until=expiry, **note)
    selection = dict(question="Is the approval transferable?", note_ids=[saved["note_id"]],
                     mechanisms=["signature"], expires_at=expiry)
    fields = dict(run_id="consent", case_id=other, task="permission")
    preview = simulate("preview", **fields, selection=selection)
    check(note["body"] in preview["prompt"] and "fixture" not in preview["prompt"])
    route = dict(route="sim-reviewed", digest=preview["digest"])
    held = simulate("reserve", **fields, if_version=1, save_local=True, **route)
    task = dict(run_id="consent", case_id=other, task_id=held["task"]["id"])
    sent = simulate("dispatch", **task, **route, selection=selection, scenario="delivered",
                    confirm="simulate-dispatch")
    cli(op="revise", if_version=3, note_id=saved["note_id"], **note)
    simulate("publish", **task, attempt_id=sent["attempt"]["id"])
    state = simulate("reconcile", **task, selection=selection)
    check(state["task"]["reason"] == "permission_changed" and state["task"]["state"] == "quarantined")
    check(state["budget"]["spent_calls"] == 1 and "prompt" not in state)
    simulate("stop", run_id="consent")
    print("Source sharing revoked. Unchanged target case. Late review quarantined, usage retained.")

    # A missing field should not erase a warning. Recompute the exact schedule.
    simulate("start", run_id="cash", credit_limit=30, call_limit=1, seconds=1200,
             save_local=True, confirm="simulate-only")
    schedule = dict(op="cash", unit="toman", opening=10, floor=2, rials_per_toman=10,
                    opening_at="2026-02-01T10:00Z", as_of="2026-02-01T10:00Z",
                    obligations=[dict(id="pay", unit="toman", total=-13, events=[
                        dict(id="rent", stage="projected", amount=-13, at="2026-02-02T10:00Z")])])
    canonical = json.dumps(schedule, sort_keys=True, separators=(",", ":"), allow_nan=False)
    route = dict(route="sim-single", digest=sha256(canonical.encode("ascii")).hexdigest())
    held = simulate("reserve", run_id="cash", case_id=other, task="rent", if_version=1,
                    save_local=True, **route)
    task = dict(run_id="cash", case_id=other, task_id=held["task"]["id"])
    sent = simulate("dispatch", **task, **route, scenario="delivered", confirm="simulate-dispatch")
    simulate("publish", **task, attempt_id=sent["attempt"]["id"])
    simulate("reconcile", **task)
    reply = dict(status="completed", schema_valid=False, summary="مانده منفی هنگام اجاره")
    checked = simulate("check_reply", **task, cash=schedule, reply=reply)["check"]
    check(checked["status"] == "quarantined" and checked["local"]["first_breach"] == "rent")
    check(checked["local"]["shortfall"] == 50 and checked["local"]["minimum"] == -30)
    simulate("stop", run_id="cash")
    print("Invalid conclusion withheld. Rent leaves -30 rials, 50 below the protected floor.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        replay(Path(directory) / "pilot")
