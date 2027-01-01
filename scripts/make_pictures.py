"""Draws the shirts that the email shows. Email programs do not show SVG, so these are PNG files.

Needs Chrome and `python -m pip install playwright`. The colours are read from the app, and the file names are
the club codes from FPL, which stay the same every season.
"""

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).parents[1]


def main():
    data = json.loads((ROOT / "demo_site" / "fpl.json").read_text(encoding="utf-8"))
    draw = (ROOT / "site" / "drawings.js").read_text(encoding="utf-8").replace("export ", "")
    screen = (ROOT / "app" / "screen.yaml").read_text(encoding="utf-8")
    (ROOT / "site" / "shirts").mkdir(exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 46, "height": 42}, device_scale_factor=3)
        for team in data["teams"]:
            line = next(line for line in screen.splitlines() if f'{{Club: "{team["name"]}", Body' in line)
            colours = json.dumps(line.split('"')[3::2])
            svg = page.evaluate(f"() => {{ {draw}\nreturn shirt(...{colours}); }}")
            page.set_content(f"<style>*{{margin:0}}svg{{display:block}}</style>{svg}")
            page.screenshot(path=ROOT / "site" / "shirts" / f"{team['code']}.png", omit_background=True)
        browser.close()


if __name__ == "__main__":
    main()
