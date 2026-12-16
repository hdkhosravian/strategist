"""Run a synthetic sales review across fresh CLI processes. No provider."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile

LAUNCHER = Path(__file__).resolve().parents[1] / "strategist.py"


def check_sale(send):
    """Two hand-labeled records disagree. Inspect both collection timings."""
    scope = dict(scope="order7", jurisdiction="IR", unit="toman", period="2026-04",
                 stage="acceptance")
    cutoff = "2026-04-04T12:00Z"
    common = dict(**scope, observed="2026-04-03T10:00Z", published="2026-04-03T11:00Z",
                  retrieved=cutoff, coverage="complete", limitations="Synthetic record")
    review = send("evidence", **scope, as_of=cutoff, claim="پذیرش نهایی امضا شد", sources=[
        dict(**common, id="sales", family="vendor", document="sales-log", issuer="Sales",
             locator="row 7", excerpt="Final acceptance signed.", stance="supports"),
        dict(**common, id="buyer", family="client", document="buyer-register", issuer="خریدار",
             locator="ردیف ۷", excerpt="امضای نهایی باقی مانده است.", stance="contradicts"),
    ])

    def shortfall(day):
        events = [
            ("collection", 22000000, day),
            ("payroll", -60000000, 8),
        ]
        obligations = [
            dict(id=ref, unit="toman", total=amount, events=[
                dict(id=ref, stage="projected", amount=amount, at=f"2026-04-{date:02d}T12:00Z")
            ]) for ref, amount, date in events
        ]
        result = send("cash", opening_at="2026-04-01T00:00Z", as_of=cutoff, unit="toman",
                      opening=40000000, floor=0, rials_per_toman=10, obligations=obligations)
        return result["shortfall"]

    gaps = {"early": shortfall(7), "late": shortfall(9)}
    if review["status"] != "disputed" or review["verified"] or gaps != {"early": 0, "late": 200000000}:
        raise RuntimeError("Unexpected evidence or payroll result")
    return review, gaps


def demo(home):
    command = [sys.executable, "-B", str(LAUNCHER), "--home", str(home)]
    subprocess.run([*command, "init"], check=True, stdout=subprocess.DEVNULL)

    def send(op, **fields):
        raw = json.dumps({"op": op, **fields})
        return json.loads(subprocess.check_output([*command, "case"], input=raw.encode()))

    def create(question, language):
        return send("create", scope="demo", purpose="sales", language=language,
                    question=question, save_local=True)["case_id"]

    case = create("چهار معامله بعد از توافق شفاهی متوقف شد. فروشنده استخدام کنیم؟", "fa")
    answer = send("interview", language="fa", choice="B")
    review, gaps = check_sale(send)
    entry = dict(case_id=case, save_local=True, mechanism="signature", source="synthetic timeline")
    send("record", if_version=1, kind="observation", body=answer["answer"], **entry)
    send("record", if_version=2, kind="recommendation",
         body=f"Acceptance {review['status']}. Check buyer-register row 7. "
              f"Late collection leaves payroll short by {gaps['late']} rials.", **entry)
    send("record", if_version=3, kind="action", body="Checked the signing path.", **entry)
    result = send("record", if_version=4, kind="outcome",
                  body="One invoice cleared after countersignature. Cause uncertain.", **entry)
    expiry = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
    send("record", case_id=case, if_version=5, kind="lesson", mechanism="signature",
         source="synthetic review", basis_id=result["note_id"], save_local=True,
         body="Check signature authority before expanding sales.",
         exception="Prepaid self-service orders", valid_until=expiry, share_until=expiry)

    contrast = create("Would an extra seller help a different queue?", "en")
    send("record", case_id=contrast, if_version=1, kind="counterexample", mechanism="capacity",
         source="synthetic queue log", share_until=expiry, save_local=True,
         body="Signature took one day. Qualified leads waited weeks for a demo. Test extra sales capacity.")
    another = create("Should we hire to clear these pending orders?", "en")

    def recall(*tags):
        return send("recall", case_id=another, mechanisms=tags)["notes"]

    related = {note["kind"]: note for note in recall("signature", "capacity")}
    unrelated = recall("prepaid")
    send("revise", if_version=6, note_id=result["note_id"], kind="outcome",
         body="Correction. The payment belonged to another account.", **entry)
    after = recall("signature")
    surviving = recall("signature", "capacity")
    if (related.keys() != {"lesson", "counterexample"} or related["lesson"]["status"] != "provisional"
            or unrelated or after or surviving != [related["counterexample"]]):
        raise RuntimeError("Unexpected recall behavior")
    return {"next_check": answer["next_check"], "acceptance": review["status"],
            "payroll_shortfall_rials": gaps, "related_lesson": related["lesson"]["body"],
            "unrelated_matches": len(unrelated), "surviving_counterexample": surviving[0]["body"],
            "matches_after_correction": len(after)}


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        print(json.dumps(demo(Path(folder) / "demo"), ensure_ascii=False, indent=2))
