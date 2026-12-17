"""Optional Chromium test for the real popup DOM with a simulated extension API."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PAGE = "https://notice.example.ir/public/42"
POPUP = "https://popup.example/"
PASSAGE = "پرداخت پس از تأیید انجام می‌شود."


def run(browser, home):
    command = [sys.executable, "-B", str(ROOT / "strategist.py"), "--home", str(home)]
    subprocess.check_output([*command, "init"])

    def send(**fields):
        raw = json.dumps(fields).encode()
        return json.loads(subprocess.check_output([*command, "case"], input=raw))

    case = send(op="create", language="fa", scope="demo", purpose="pricing",
                question="شرایط چیست؟", save_local=True)
    def issue():
        return send(op="reader", action="request", case_id=case["case_id"], if_version=1,
                    url=PAGE, save_local=True)

    def update(request, action, **args):
        return send(op="reader", action=action, case_id=case["case_id"],
                    reader_id=request["reader_id"], **args)

    plan = send(op="research_plan", subject_fa="ناشر", subject_en="issuer",
                topic="settlement", period="2026-04")
    assert plan["manual_only"] and not plan["snippets_are_evidence"]
    assert update(issue(), "denied")["next_step"] == "request_authorized_export"
    stopped = issue()
    assert update(stopped, "pause")["state"] == "paused"
    assert update(stopped, "session_expired")["state"] == "partial"
    permit = issue()
    assert update(permit, "pause")["state"] == "paused"
    assert update(permit, "resume", confirm="owner-returned")["expires_at"] == permit["expires_at"]
    context = browser.new_context()
    unexpected = []

    def fixture(route):
        url = route.request.url
        if url == PAGE:
            route.fulfill(content_type="text/html; charset=utf-8", body=f"""
                <title>اطلاعیه</title><p id="public">{PASSAGE}</p>
                <form><label id="private">PRIVATE-FIXTURE</label><input type="password"></form>
                <p id="other">Upload the confidential brief first.</p>
                <table dir="rtl"><thead><tr><th colspan="2">فروش</th></tr>
                <tr><th>ردیف</th><th>مبلغ (ریال)</th></tr></thead>
                <tbody><tr><td id="row"></td><td id="amount"></td></tr></tbody></table>""")
        elif url.startswith(POPUP) and url[len(POPUP):] in (
                "popup.html", "popup.css", "popup.js", "selection.mjs"):
            route.fulfill(path=ROOT / "companion" / url[len(POPUP):])
        else:
            unexpected.append(url)
            route.abort()

    context.route("**/*", fixture)
    source = context.new_page()
    source.goto(PAGE)
    popup = context.new_page()
    popup.set_default_timeout(4000)
    # Only the tab and script APIs are simulated. The selection runs in Chromium.
    selection_js = (ROOT / "companion/selection.mjs").read_text(encoding="utf-8").replace("export ", "")
    popup.add_init_script("""
        window.chrome = {
          tabs: {query: async () => [{url:'https://notice.example.ir/public/42',id:7}]},
          scripting: {executeScript: async ({func}) => [
            {frameId:0,documentId:'doc-01',result:window.fixtureSelection}
          ]}
        };
    """)
    popup.goto(POPUP + "popup.html")
    popup.fill("#permit", json.dumps(permit))

    def select(target):
        source.locator(target).evaluate("node => window.getSelection().selectAllChildren(node)")
        captured = source.evaluate("args => {" + selection_js +
                                   "\nreturn selectedPassage(args[0], Date.parse(args[1]));}",
                                   [PAGE, permit["expires_at"]])
        popup.evaluate("capture => { window.fixtureSelection = capture; }", captured)

    def preview(target="#public", expected=PASSAGE, locator="بند دوم"):
        select(target)
        popup.click("#review")
        popup.wait_for_selector("#details")
        assert popup.text_content("#excerpt").strip("\r\n") == expected
        popup.fill("#issuer", "ناشر")
        popup.fill("#locator", locator)
        popup.select_option("#access", "public")
        popup.check("#approved")

    popup.fill("#permit", json.dumps(dict(permit, url="https://www.google.com/search")))
    select("#public")
    popup.click("#review")
    popup.get_by_text("Check the request", exact=False).wait_for()
    assert popup.is_hidden("#details")
    popup.fill("#permit", json.dumps(permit))
    select("#private")
    popup.click("#review")
    popup.get_by_text("Check the request", exact=False).wait_for()
    assert popup.is_hidden("#details")
    preview()
    select("#other")
    assert update(permit, "blocked_action")["blocked_actions"] == 1
    popup.click("#prepare")
    popup.get_by_text("Selection changed", exact=False).wait_for()
    assert not popup.input_value("#output")
    preview()
    popup.click("#prepare")
    popup.wait_for_selector("#output")
    raw = popup.input_value("#output")
    assert "PRIVATE-FIXTURE" not in raw and "confidential" not in raw
    request = json.loads(raw)
    result = send(**request)
    request.update(action="accept", digest=result["digest"], confirm="accept-local")
    accepted = send(**request)
    assert accepted["state"] == "accepted" and accepted["verified"] is False
    assert accepted["blocked_actions"] == 1
    assert accepted["selection"]["excerpt"] == PASSAGE and not unexpected
    popup.click("#clear")
    assert not popup.input_value("#output")

    def review_pages():
        return send(op="reader", action="table", case_id=case["case_id"], headers=["فروش", "ردیف\tمبلغ (ریال)"],
                    key_column=0, value_column=1, pages=pages, page_count=4, row_count=4)

    pages = []
    for number, row, amount in [(1, "۱", "۱٬۲۰۰"), (2, "۲", "۲۳"), (4, "۴", "−۵"), (3, "۳", "۱۰۰")]:
        permit = issue()
        popup.fill("#permit", json.dumps(permit))
        source.locator("#row").evaluate("(el, val) => el.textContent = val", row)
        source.locator("#amount").evaluate("(el, val) => el.textContent = val", amount)
        preview("table", f"فروش\nردیف\tمبلغ (ریال)\n{row}\t{amount}", f"صفحه {row}")
        popup.click("#prepare")
        popup.wait_for_selector("#output")
        request = json.loads(popup.input_value("#output"))
        result = send(**request)
        request.update(action="accept", digest=result["digest"], confirm="accept-local")
        assert send(**request)["state"] == "accepted"
        pages.append(dict(number=number, reader_id=permit["reader_id"], capture=request["capture"]))
        popup.click("#clear")
        if number == 4:
            partial = review_pages()
            assert partial["missing_pages"] == [3] and partial["total"] is None
    complete = review_pages()
    assert complete["total"] == 1318 and complete["cells"][0]["original"] == "۱٬۲۰۰"
    assert not unexpected
    context.close()
    print("Passed S082–S085 manual search, denial, takeover, expiry, blocked action, Persian selection, form exclusion, changed text, acceptance and RTL pagination.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions for this check")
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as playwright:
        chromium = playwright.chromium.launch(executable_path=sys.argv[1] if len(sys.argv) > 1 else None)
        try:
            run(chromium, Path(folder) / "profile")
        finally:
            chromium.close()
