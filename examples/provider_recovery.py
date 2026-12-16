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


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        replay(Path(directory) / "pilot")
