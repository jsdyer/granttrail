import json
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import tempfile
from threading import Thread
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass

def main():
    dist = ROOT / "dist"
    records = json.loads((dist / "data/records.json").read_text())
    for path in dist.rglob("index.html"):
        relative = "../" * len(path.parent.relative_to(dist).parts) or "./"
        assert f'rel="icon" type="image/svg+xml" href="{relative}trail.svg"' in path.read_text(), path
    assert (dist / "trail.svg").is_file()
    sample = next(r for r in records if r.get("number") and r.get("version") == "1")
    with tempfile.TemporaryDirectory() as temp:
        Path(temp, "granttrail").symlink_to(dist, target_is_directory=True)
        server = ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=temp))
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as pw:
                exe = os.environ.get("CHROMIUM_PATH")
                browser = pw.chromium.launch(**({"executable_path":exe} if exe else {}))
                page = browser.new_page(viewport={"width":390,"height":844})
                errors = []
                page.on("pageerror",lambda err: errors.append(str(err)))
                page.goto(f"http://127.0.0.1:{server.server_port}/granttrail/")
                assert page.locator("article").count() == 0
                page.set_viewport_size({"width":320,"height":800})
                bars = page.locator(".open-count")
                assert bars.count() == len(json.loads((dist / "data/manifest.json").read_text())["collections"])
                assert len(set(page.locator(".bar").evaluate_all("nodes=>nodes.map(n=>n.clientWidth)"))) == 1
                bars.first.click()
                page.locator("article").first.wait_for()
                assert page.locator("#collection").input_value()
                page.locator("#more").click()
                assert page.locator("article").count() == 50
                assert page.evaluate("document.activeElement === document.querySelectorAll('#results h3')[25]")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.locator("#clear").click()
                assert page.locator("#overview").is_visible()
                assert page.locator("#query").bounding_box()["y"] < 844
                page.locator("#query").fill(sample["number"])
                page.get_by_role("heading",name=sample["recipient"],exact=True).first.wait_for()
                page.locator("#query").press("Enter")
                assert page.evaluate("document.activeElement.id") == "status"
                full_register = page.locator("#federal-link").get_attribute("href")
                from urllib.parse import parse_qs, urlsplit
                assert parse_qs(urlsplit(full_register).query)["search_text"] == [sample["number"]]
                assert "Amendment 1" in page.locator("#results").inner_text()
                assert page.locator("#results a").first.get_attribute("href").startswith("https://search.open.canada.ca/grants/record/")
                page.get_by_role("button",name="Clear search").click()
                for width in (390, 1280):
                    page.set_viewport_size({"width":width,"height":844})
                    for link in page.locator(".examples a").all():
                        link.click()
                        page.locator("article").first.wait_for()
                        assert page.locator("#query").input_value().lower() == link.inner_text().lower()
                        assert page.locator("#province").input_value() == ""
                        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.set_viewport_size({"width":390,"height":844})
                page.get_by_role("link",name="Whitehorse",exact=True).click()
                page.locator("article").first.wait_for()
                assert "Whitehorse" in page.locator("#results").inner_text()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                (ROOT / "browser-checks").mkdir(exist_ok=True)
                page.screenshot(path=ROOT / "browser-checks/mobile.png")
                page.get_by_role("link",name="Browse collections",exact=True).click()
                page.get_by_role("link",name="Canadian Northern Economic Development Agency",exact=False).click()
                page.get_by_role("link",name="Yukon (",exact=False).click()
                assert "Yukon" in page.locator("h1").inner_text()
                page.get_by_role("link",name="Search these disclosures",exact=False).click()
                page.locator("article").first.wait_for()
                assert page.locator("#province").input_value() == "YT"
                assert page.locator("#collection").input_value() == "northern-development"
                assert not errors, errors
                browser.close()
        finally:
            server.shutdown()

if __name__ == "__main__":
    main()
