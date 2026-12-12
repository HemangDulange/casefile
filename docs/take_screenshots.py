"""Capture README screenshots of the main screens with Playwright.

    make build && CASEFILE_WEB_DIST=web/dist uvicorn casefile_api.main:app --port 8000 &
    python docs/take_screenshots.py --url http://127.0.0.1:8000

Needs `pip install playwright` and a Chromium (`playwright install chromium`, or point
CHROME_PATH at an installed Chrome).
"""

from __future__ import annotations

import argparse
import asyncio
import os
from pathlib import Path

from playwright.async_api import async_playwright

from casefile.generator import generate_case

SEED = 1908  # a hard case with eight suspects and a varied clue mix
OUT = Path(__file__).resolve().parent / "screenshots"


async def shoot(url: str, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    truth = generate_case(SEED).truth
    assert truth is not None
    chrome = os.environ.get("CHROME_PATH")
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=chrome or None, args=["--no-sandbox"] if chrome else None
        )
        page = await browser.new_page(viewport={"width": 1440, "height": 900})
        await page.goto(url)
        await page.evaluate("() => { try { localStorage.clear() } catch (e) {} }")
        await page.reload()
        await page.wait_for_timeout(500)
        await page.screenshot(path=str(out / "case-select.png"))

        await page.fill("#seed", str(SEED))
        await page.click("text=Pull the file")
        await page.wait_for_selector(".suspect-card")
        await page.click(".suspect-card >> nth=2")
        await page.mouse.move(0, 0)
        await page.wait_for_timeout(300)
        await page.screenshot(path=str(out / "case-file.png"))

        await page.click(".tabs >> text=Map & timeline")
        await page.wait_for_selector(".map")
        cells = await page.query_selector_all(".cell")
        for i in (1, 2, 10, 10, 19, 27, 27, 36):
            await cells[i].click()
        await page.mouse.move(0, 0)
        await page.wait_for_timeout(300)
        await page.screenshot(path=str(out / "map-timeline.png"), full_page=True)

        await page.click(".filters >> text=All")
        for _ in range(6):
            await page.click(".pin-btn:not([disabled]) >> nth=0")
        await page.click(".tabs >> text=Evidence board")
        await page.wait_for_selector(".card")
        for a, b in ((0, 1), (1, 4), (2, 5)):
            await page.click(f".card >> nth={a} >> text=String")
            await page.click(f".card >> nth={b} >> text=String")
        await page.fill(".card textarea >> nth=1", "Who vouches for whom?")
        await page.fill(".card textarea >> nth=4", "Doesn't add up.")
        await page.click(".toggle")
        await page.select_option(".detective-bar select", index=1 + truth.culprit)
        await page.mouse.move(0, 0)
        await page.wait_for_timeout(300)
        await page.screenshot(path=str(out / "evidence-board.png"))

        await page.click(".hint-btn")
        await page.click(".hint-btn")
        await page.click(".toggle")
        await page.click("text=Hide hints")
        await page.click(".tabs >> text=Accuse")
        await page.click(f".choice-row >> nth=0 >> .choice >> nth={truth.culprit}")
        await page.click(f".choice-row >> nth=1 >> .choice >> nth={truth.weapon}")
        await page.click(".accuse-btn")
        await page.wait_for_selector(".verdict")
        await page.click("text=Show all")
        await page.wait_for_timeout(600)
        await page.screenshot(path=str(out / "solution-replay.png"), full_page=True)
        await browser.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    asyncio.run(shoot(args.url, args.out))


if __name__ == "__main__":
    main()
