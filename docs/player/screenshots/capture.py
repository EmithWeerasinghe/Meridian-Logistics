#!/usr/bin/env python3
"""Capture screenshots for the player documentation.

Where a running range and the local dashboard are available, this visits the
portal and the dashboard and saves PNGs into this directory, which the README and
walkthrough reference. Pages that require an authenticated session are captured
only when credentials are supplied.

Run with the range up:
  PORTAL_URL=http://10.10.10.10 DASH_URL=http://127.0.0.1:5000 python capture.py
"""
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
PORTAL = os.environ.get("PORTAL_URL", "http://10.10.10.10").rstrip("/")
DASH = os.environ.get("DASH_URL", "http://127.0.0.1:5000").rstrip("/")

# (url, output filename). Public pages only; add authenticated views by
# scripting a sign-in first if you want them captured.
SHOTS = [
    (f"{PORTAL}/", "portal-home.png"),
    (f"{PORTAL}/track", "portal-track.png"),
    (f"{PORTAL}/login", "portal-login.png"),
    (f"{DASH}/", "dashboard-welcome.png"),
    (f"{DASH}/dashboard", "dashboard-stages.png"),
    (f"{DASH}/challenge/1", "dashboard-challenge.png"),
    (f"{DASH}/coverage", "dashboard-coverage.png"),
]


def main() -> None:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        page = browser.new_context(
            viewport={"width": 1240, "height": 800},
            device_scale_factor=2,
        ).new_page()
        for url, name in SHOTS:
            try:
                page.goto(url, wait_until="networkidle", timeout=15000)
                page.screenshot(path=str(HERE / name), full_page=True)
                print(f"captured {name}")
            except Exception as exc:
                print(f"skipped {name}: {exc}")
        browser.close()


if __name__ == "__main__":
    main()
