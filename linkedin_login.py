from __future__ import annotations

from pathlib import Path

from playwright.sync_api import sync_playwright


SESSION_FILE = Path("session.json")
BRAVE_EXECUTABLE = Path(
    r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe"
)


def setup_login_session() -> None:
    if not BRAVE_EXECUTABLE.exists():
        raise FileNotFoundError(f"Brave browser was not found at {BRAVE_EXECUTABLE}")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            headless=False,
            executable_path=str(BRAVE_EXECUTABLE),
        )
        context = browser.new_context()
        page = context.new_page()
        page.goto("https://www.linkedin.com/login", wait_until="domcontentloaded")
        print("Complete LinkedIn login and security prompts in the Brave window.")
        print("Keep Brave open; the session will save after sign-in completes.")

        page.wait_for_url(
            lambda url: "linkedin.com" in url
            and "/login" not in url
            and "/checkpoint" not in url,
            timeout=300_000,
        )
        context.storage_state(path=str(SESSION_FILE))
        browser.close()
        print(f"LinkedIn session saved to {SESSION_FILE}")


def ensure_session() -> None:
    if not SESSION_FILE.exists():
        raise RuntimeError("No LinkedIn session found. Use option 2 to set it up.")
