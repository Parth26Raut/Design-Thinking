"""Run against an isolated offline server and the built frontend. Optional Playwright dependency."""

import os, socket, subprocess, sys, tempfile, time
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


def run():
    if not (ROOT / "frontend/dist/index.html").exists():
        raise SystemExit("Run npm run build in frontend first")
    with tempfile.TemporaryDirectory() as tmp, socket.socket() as port:
        port.bind(("127.0.0.1", 0))
        number = port.getsockname()[1]
        port.close()
        url = f"http://127.0.0.1:{number}"
        server = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "app.main:app",
                "--port",
                str(number),
                "--log-level",
                "warning",
            ],
            cwd=ROOT / "backend",
            env={
                **os.environ,
                "RISKWISE_DB": str(Path(tmp) / "browser.sqlite"),
                "MARKET_MODE": "offline",
            },
        )
        try:
            for _ in range(100):
                try:
                    with urlopen(url + "/api/v1/status", timeout=1) as response:
                        assert response.status == 200
                    break
                except OSError:
                    time.sleep(0.1)
            with sync_playwright() as p:
                browser = p.chromium.launch(
                    executable_path=os.getenv("CHROMIUM_PATH") or None,
                    args=["--no-sandbox"] if sys.platform.startswith("linux") else [],
                )
                page = browser.new_page(viewport={"width": 1440, "height": 960})
                errors = []
                page.on("pageerror", lambda exc: errors.append(str(exc)))
                page.goto(url)
                expect(page.get_by_text("Maximum loss", exact=True)).to_be_visible()
                page.get_by_role("link", name="Open Trade Lab").click()
                page.get_by_role("button", name="Analyse & save position").click()
                expect(
                    page.get_by_role("heading", name="Analysis result")
                ).to_be_visible()
                expect(
                    page.get_by_role("heading", name="Surveillance cross-check")
                ).to_be_visible()
                page.goto(url + "/trade-lab")
                page.get_by_label("Underlying").select_option("Custom")
                page.get_by_label("Direction").select_option("Short")
                page.get_by_role("button", name="Analyse & save position").click()
                expect(page.get_by_text("Unlimited", exact=True)).to_be_visible()
                page.goto(url + "/dashboard")
                expect(page.get_by_text("Custom · Short CE")).to_be_visible()
                page.goto(url + "/surveillance")
                expect(
                    page.get_by_role("heading", name="NIFTY · Price & volume")
                ).to_be_visible()
                page.get_by_label("Underlying").select_option("SENSEX")
                expect(
                    page.get_by_role("heading", name="SENSEX · Price & volume")
                ).to_be_visible()
                page.get_by_label("Chart", exact=True).select_option("Candlesticks")
                expect(page.locator("[data-candle]").first).to_be_visible()
                page.locator(".feedlist button").first.click()
                expect(page.locator(".warning")).to_be_visible()
                page.goto(url + "/behavioural-check")
                for b in page.get_by_role("button", name="No", exact=True).all():
                    b.click()
                page.get_by_role("button", name="Save decision check").click()
                expect(
                    page.get_by_role("heading", name="Your reflection")
                ).to_be_visible()
                page.goto(url + "/wealth-trap")
                page.get_by_role("button", name="Chasing a loss").click()
                expect(page.get_by_text("Escalating position size")).to_be_visible()
                page.goto(url + "/learn-risk")
                page.get_by_role("button", name="Begin pre-test").click()
                for stage in ("Pre-test", "Post-test"):
                    expect(
                        page.get_by_role("heading", name=stage, exact=True)
                    ).to_be_visible()
                    for group in page.locator(".quizitem").all():
                        group.get_by_role("radio").first.check()
                    page.get_by_role("button", name="Submit assessment").click()
                    if stage == "Pre-test":
                        page.get_by_role("button", name="Take post-test").click()
                expect(
                    page.get_by_role("heading", name="Learning outcome")
                ).to_be_visible()
                page.goto(url + "/research-lab")
                page.get_by_role("button", name="Seed demo cohort").click()
                expect(page.get_by_text("demo-24")).to_be_visible()
                page.get_by_role("button", name="Enrol participant").click()
                page.get_by_role("link", name="Open session").click()
                expect(
                    page.get_by_role("heading", name="Study participant assessment")
                ).to_be_visible()
                page.goto(url + "/settings")
                page.get_by_role("button", name="Check data connection").click()
                expect(
                    page.get_by_text("NIFTY quote resolved through Demo.")
                ).to_be_visible()
                page.goto(url + "/methodology")
                expect(page.get_by_text("14 pts")).to_be_visible()
                page.set_viewport_size({"width": 390, "height": 844})
                page.goto(url)
                expect(page.get_by_text("Maximum loss", exact=True)).to_be_visible()
                assert page.evaluate(
                    "document.documentElement.scrollWidth <= window.innerWidth"
                )
                page.get_by_role("button", name="Open navigation").click()
                page.get_by_role("link", name="Trade Lab", exact=True).click()
                expect(
                    page.get_by_role("heading", name="Options Trade Lab")
                ).to_be_visible()
                assert not errors, errors
                browser.close()
                print("Passed desktop workflows and mobile navigation in Chromium.")
        finally:
            server.terminate()
            server.wait(timeout=10)


if __name__ == "__main__":
    run()
