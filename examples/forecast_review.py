"""Rehearse conditional renewal forecasts in fresh CLI processes."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def replay(home):
    command = [sys.executable, "-B", str(Path(__file__).resolve().parents[1] / "strategist.py"),
               "--home", str(home)]
    subprocess.check_call([*command, "init"], stdout=subprocess.DEVNULL)

    def cli(**request):
        return json.loads(subprocess.check_output([*command, "case"], input=json.dumps(request).encode()))

    case = cli(op="create", language="fa", scope="demo", purpose="renewal", save_local=True,
               question="آیا مشتری قرارداد را تمدید می‌کند؟")["case_id"]

    def forecast(action, **args):
        if action not in ("status", "report"):
            args.update(if_version=1, save_local=True)
        return cli(op="forecast", case_id=case, cohort="renewals", action=action, **args)

    due = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
    events = []
    for name in ("first", "second"):
        common = dict(event=name, condition="unchanged", due_at=due)
        baseline = dict(common, population="retail", rule="renewal", probability="0.5",
                        source="prior-sales")
        events.append(dict(common, probability="0.70", source="register", baseline=baseline))
    forecast("freeze", events=events, origin="synthetic", population="retail", rule="renewal")
    for event, actual, expected in (("first", "doubled", None), ("second", "unchanged", "0.09")):
        forecast("act", event=event, if_revision=0, chosen="unchanged", actual=actual,
                 at=datetime.now(timezone.utc).isoformat(), source="worklog")
        forecast("resolve", event=event, if_revision=1, occurred=True, source="register",
                 at=datetime.now(timezone.utc).isoformat())
        result = forecast("status", event=event)
        if result["occurred"] is not True or result["loss"] != expected:
            raise RuntimeError("Incorrect renewal eligibility")
        print(actual, result["state"], "Brier loss", result["loss"])
    report = forecast("report")
    if (report["coverage"] != "0.5" or report["states"]["inapplicable"] != 1
            or report["paired"] != dict(count=1, forecast="0.09", baseline="0.25")):
        raise RuntimeError("Cohort comparison included an unobserved alternative")
    print("One eligible renewal out of two.", report["paired"])


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        replay(Path(folder) / "demo")
