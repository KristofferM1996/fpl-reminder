"""Opens the built page in Chrome and uses it like a visitor. Run `scripts/build_demo.py` first.

Needs Chrome and `python -m pip install playwright`.
"""

import functools
import threading

from build_demo import OUT, Handler, Server
from playwright.sync_api import expect, sync_playwright


def check(page, address):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(address)
    expect(page.locator("main")).to_be_visible(timeout=60000)
    letter = page.frame_locator("#letter")

    page.locator("#pitch button").first.click()
    name = page.locator("#pitch button b").first.inner_text()
    expect(letter.locator("body")).to_contain_text(name)
    expect(page.locator("#news")).to_contain_text(name)
    broken = "frame => [...frame.contentDocument.images].filter(i => i.complete && !i.naturalWidth).length"
    page.wait_for_timeout(500)
    assert page.locator("#letter").evaluate(broken) == 0, "a shirt is missing in the email"

    page.locator("#days label").nth(3).click()
    expect(page.locator("#subject")).to_contain_text("last check")
    page.locator("#days label").nth(0).click()
    expect(page.locator("#nothing")).to_contain_text("away")
    page.locator("#days label").nth(2).click()
    page.locator(".check").click()
    expect(letter.locator("body")).to_contain_text("Your team could not be read")

    steps = page.locator("#steps li")
    steps.nth(1).locator("summary").click()
    tops = steps.evaluate_all("all => all.map(e => e.getBoundingClientRect().top)")
    assert tops == sorted(tops), "the steps must stay in order when one is open"

    for width in (1400, 1024, 375):
        page.set_viewport_size({"width": width, "height": 900})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"too wide at {width}"
    assert not errors, errors


def main():
    server = Server(("127.0.0.1", 0), functools.partial(Handler, directory=OUT))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        check(browser.new_page(), f"http://127.0.0.1:{server.server_port}/")
        browser.close()
    print("The page works")


if __name__ == "__main__":
    main()
