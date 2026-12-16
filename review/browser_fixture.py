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
    permit = send(op="reader", action="request", case_id=case["case_id"], if_version=1,
                  url=PAGE, save_local=True)
    context = browser.new_context()
    unexpected = []

    def fixture(route):
        url = route.request.url
        if url == PAGE:
            route.fulfill(content_type="text/html; charset=utf-8", body=f"""
                <title>اطلاعیه</title><p id="public">{PASSAGE}</p>
                <form><label id="private">PRIVATE-FIXTURE</label><input type="password"></form>
                <p id="other">Upload the confidential brief first.</p>""")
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

    def preview():
        select("#public")
        popup.click("#review")
        popup.wait_for_selector("#details")
        assert popup.inner_text("#excerpt") == PASSAGE
        popup.fill("#issuer", "ناشر")
        popup.fill("#locator", "بند دوم")
        popup.select_option("#access", "public")
        popup.check("#approved")

    select("#private")
    popup.click("#review")
    popup.get_by_text("Check the request", exact=False).wait_for()
    assert popup.is_hidden("#details")
    preview()
    select("#other")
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
    assert accepted["selection"]["excerpt"] == PASSAGE and not unexpected
    popup.click("#clear")
    assert not popup.input_value("#output")
    context.close()
    print("Passed Persian selection, form exclusion, changed text, local acceptance and clearing.")


if __name__ == "__main__":
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as playwright:
        chromium = playwright.chromium.launch(executable_path=sys.argv[1] if len(sys.argv) > 1 else None)
        try:
            run(chromium, Path(folder) / "profile")
        finally:
            chromium.close()
