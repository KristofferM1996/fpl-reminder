"""Makes docs/fpl-reminder.png from the web page, with two example players out.

Needs Chrome and `python -m pip install playwright`. Start `scripts/build_demo.py --serve` first.
"""

import base64
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).parents[1]
STYLE = """
*{box-sizing:border-box}body{margin:0;width:1200px;padding:52px 60px 60px;background:#0d1613;display:flex;gap:60px;
justify-content:center;align-items:flex-start;font-family:"Segoe UI";color:#9eada5;font-size:17px}
p{margin:0 0 16px}.mail{width:600px;background:#fff;padding:20px;border-radius:6px}.mail img{display:block}
"""


def main():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 1500, "height": 1300}, device_scale_factor=2)
        page.goto("http://localhost:8126/")
        page.wait_for_selector("main:not([hidden])", timeout=60000)
        # The page starts with the captain at 75 %. Two more taps give 25 %. Five taps are a ban for a defender.
        defender = page.locator("#pitch .row:nth-child(2) button").last
        for player, taps in ((page.locator("#pitch .c75"), 2), (defender, 5)):
            player = player.element_handle()
            for _ in range(taps):
                player.click()
        page.add_style_tag(content="#phone{width:360px}#news{min-height:0!important}")
        page.wait_for_timeout(1500)
        app = page.locator("#screen").screenshot()
        letter = page.locator("#letter").evaluate("frame => frame.contentDocument.body.innerHTML")
        hero = browser.new_page(viewport={"width": 1200, "height": 900}, device_scale_factor=1.5)
        picture = base64.b64encode(app).decode()
        hero.set_content(
            f"<!doctype html><base href='http://localhost:8126/'><style>{STYLE}</style>"
            f"<div><p>The email</p><div class=mail>{letter}</div></div>"
            f"<div><p>The app</p><img src='data:image/png;base64,{picture}' width=420></div>",
            wait_until="networkidle",
        )
        hero.screenshot(path=ROOT / "docs" / "fpl-reminder.png", full_page=True)
        browser.close()


if __name__ == "__main__":
    main()
