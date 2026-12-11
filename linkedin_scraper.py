from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse

from playwright.sync_api import Page, sync_playwright

import csv_store
import linkedin_login
from client_config import CANDIDATE_ROLES


RECRUITERS_FIELDS = [
    "recruiter_name",
    "recruiter_email",
    "role",
    "post_url",
    "job_description",
    "email_sent_status",
    "timestamp",
]

EMAIL_PATTERN = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")

NON_USA_INDICATORS = [
    "india",
    "pune",
    "hyderabad",
    "bengaluru",
    "bangalore",
    "noida",
    "chennai",
    "gurgaon",
    "canada",
    "uk ",
    "london",
    "remote - india",
]

US_INDICATORS = [
    "usa",
    "u.s.",
    "united states",
    " texas",
    " tx",
    " dallas",
    " new york",
    " ny",
    " california",
    " ca",
    " florida",
    " fl",
    " virginia",
    " va",
    " chicago",
    " il",
    " washington",
    " dc",
]

BENCH_INDICATORS = [
    "on my bench",
    "on bench",
    "bench sales",
    "bench consultant",
    "marketing my",
    "candidate available",
    "available consultant",
]


def matches_strict_filter(text: str) -> bool:
    lower = text.lower()
    return any(term in lower for term in BENCH_INDICATORS)


def is_usa_job(text: str) -> bool:
    lower = f" {text.lower()} "
    if any(term in lower for term in NON_USA_INDICATORS):
        return False
    if any(term in lower for term in US_INDICATORS):
        return True
    return "remote" in lower


def extract_emails(text: str) -> list[str]:
    return sorted(set(match.lower() for match in EMAIL_PATTERN.findall(text)))


def clean_post_url(url: str) -> str:
    parsed = urlparse(url)
    return urlunparse(parsed._replace(query="", fragment=""))


def get_visible_post_text(page: Page) -> list[tuple[str, str]]:
    cards = page.locator("div[data-view-name='search-result-card']")
    if cards.count() == 0:
        cards = page.locator("div.feed-shared-update-v2")

    if cards.count() == 0:
        post_texts = page.locator("[data-testid='expandable-text-box']")
        results = []
        for index in range(post_texts.count()):
            post_text = post_texts.nth(index)
            try:
                card = post_text.locator("xpath=../..")
                text = card.inner_text(timeout=3000)
                link = card.locator("a[href*='/posts/'], a[href*='/feed/update/']").first
                href = link.get_attribute("href") if link.count() else ""
            except Exception:
                continue
            results.append((text or "", clean_post_url(href) if href else ""))
        if results:
            return results

    results = []
    for index in range(cards.count()):
        card = cards.nth(index)
        try:
            text = card.inner_text(timeout=3000)
            link = card.locator("a[href*='/posts/']").first
            href = link.get_attribute("href") if link.count() else ""
        except Exception:
            continue
        results.append((text or "", clean_post_url(href) if href else ""))
    return results


def scrape_candidate(candidate_key: str) -> list[dict]:
    linkedin_login.ensure_session()
    config = CANDIDATE_ROLES[candidate_key]
    rows = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            headless=True,
            executable_path=str(linkedin_login.BRAVE_EXECUTABLE),
        )
        context = browser.new_context(
            storage_state=str(linkedin_login.SESSION_FILE),
            permissions=["clipboard-read", "clipboard-write"],
        )
        page = context.new_page()

        for role in config["search_roles"]:
            exclusions = " ".join(f'-"{term}"' for term in config["exclusion_keywords"])
            query = f'"{role}" C2C -hotlist -fulltime {exclusions}'
            url = (
                "https://www.linkedin.com/search/results/content/"
                f"?keywords={re.sub(r'\\s+', '+', query)}"
                "&origin=GLOBAL_SEARCH_HEADER&sortBy=%22date_posted%22"
            )
            page.goto(url, wait_until="domcontentloaded", timeout=60_000)
            page.wait_for_timeout(3000)
            for _ in range(6):
                page.mouse.wheel(0, 1000)
                page.wait_for_timeout(1000)

            for text, post_url in get_visible_post_text(page):
                if not is_usa_job(text) or matches_strict_filter(text):
                    continue
                emails = extract_emails(text)
                if not emails:
                    continue

                recruiter_name = "LinkedIn Recruiter"
                profile_match = re.search(r"linkedin\.com/in/([A-Za-z0-9_-]+)", text)
                if profile_match:
                    recruiter_name = profile_match.group(1)

                for email in emails:
                    rows.append(
                        {
                            "recruiter_name": recruiter_name,
                            "recruiter_email": email,
                            "role": role,
                            "post_url": post_url,
                            "job_description": text,
                            "email_sent_status": "pending",
                            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        }
                    )
        browser.close()

    existing = csv_store.read_rows("recruiters.csv")
    existing_keys = {
        (row["recruiter_email"].lower(), row["role"].lower()) for row in existing
    }
    added = []
    for row in rows:
        key = (row["recruiter_email"].lower(), row["role"].lower())
        if key not in existing_keys:
            existing.append(row)
            existing_keys.add(key)
            added.append(row)
    csv_store.write_rows("recruiters.csv", RECRUITERS_FIELDS, existing)
    print(f"Scrape complete: {len(added)} new records added.")
    return added
