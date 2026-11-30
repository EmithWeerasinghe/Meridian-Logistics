"""Supervisor review bot (Stage 2).

Signs into the portal with the real supervisor credentials — producing a genuine
authenticated session cookie — then opens the review queue so new shipment notes
render in that authenticated browser. A stored-XSS payload in a note therefore
executes in the supervisor session.

The payload cannot win with a plain GET: the web flag sits behind the admin
session. It must either steal the session cookie (which is not HttpOnly) or act
within this session (for example fetch the admin-only dashboard and exfiltrate
it). This bot only renders the queue; it performs no privileged action itself.

Runs once per invocation; a systemd timer calls it on an interval.
"""
import os
import sys

from playwright.sync_api import sync_playwright

BASE = os.environ.get("PORTAL_URL", "http://127.0.0.1:8000").rstrip("/")
USER = os.environ.get("PORTAL_ADMIN_USER", "s.whitfield")
PASSWORD = os.environ.get("PORTAL_ADMIN_PASSWORD", "change-me-in-build")
DWELL_MS = int(os.environ.get("ADMINBOT_DWELL_MS", "3000"))


def review_once() -> None:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()
        try:
            page.goto(f"{BASE}/login", wait_until="domcontentloaded")
            page.fill("input[name=username]", USER)
            page.fill("input[name=password]", PASSWORD)
            page.click("button[type=submit]")
            page.wait_for_load_state("networkidle")

            # Open the review queue. Unreviewed notes render here and any stored
            # script runs in this authenticated context.
            page.goto(f"{BASE}/admin/review", wait_until="networkidle")
            page.wait_for_timeout(DWELL_MS)  # let note scripts (beacons/fetches) run
        finally:
            context.close()
            browser.close()


if __name__ == "__main__":
    try:
        review_once()
    except Exception as exc:  # keep the timer alive across transient failures
        print(f"adminbot: review cycle failed: {exc}", file=sys.stderr)
        sys.exit(0)
