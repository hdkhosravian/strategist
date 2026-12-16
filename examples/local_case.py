"""Run a synthetic two-case demonstration across fresh CLI processes. No provider."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile

LAUNCHER = Path(__file__).resolve().parents[1] / "strategist.py"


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
    entry = dict(case_id=case, save_local=True, mechanism="signature", source="synthetic timeline")
    send("record", if_version=1, kind="observation", body=answer["answer"], **entry)
    send("record", if_version=2, kind="recommendation", body="Map missing approvals.", **entry)
    send("record", if_version=3, kind="action", body="Checked the signing path.", **entry)
    result = send("record", if_version=4, kind="outcome",
                  body="One invoice cleared after countersignature. Cause uncertain.", **entry)
    expiry = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
    send("record", case_id=case, if_version=5, kind="lesson", mechanism="signature",
         source="synthetic review", basis_id=result["note_id"], save_local=True,
         body="Check signature authority before expanding sales.",
         exception="Prepaid self-service orders", valid_until=expiry, share_until=expiry)

    another = create("Should we hire to clear these pending orders?", "en")

    def recall(tag):
        return send("recall", case_id=another, mechanisms=[tag])["notes"]

    related = recall("signature")
    unrelated = recall("prepaid")
    send("revise", if_version=6, note_id=result["note_id"], kind="outcome",
         body="Correction. The payment belonged to another account.", **entry)
    after = recall("signature")
    if len(related) != 1 or related[0]["status"] != "provisional" or unrelated or after:
        raise RuntimeError("Unexpected recall behavior")
    return {"next_check": answer["next_check"], "related_lesson": related[0]["body"],
            "unrelated_matches": len(unrelated), "matches_after_correction": len(after)}


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        print(json.dumps(demo(Path(folder) / "demo"), ensure_ascii=False, indent=2))
