from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table

import analytics
import csv_store
import followup_sender
import gmail_sender
import imap_reply_detector
import linkedin_login
import linkedin_scraper
from client_config import CANDIDATE_ROLES, CLIENTS


RECRUITERS_FIELDS = [
    "recruiter_name",
    "recruiter_email",
    "role",
    "post_url",
    "job_description",
    "email_sent_status",
    "timestamp",
]

HISTORY_FIELDS = [
    "recruiter_name",
    "recruiter_email",
    "role",
    "post_url",
    "candidate",
    "email_sent_status",
    "timestamp",
    "subject",
    "message_id",
    "followup_count",
    "last_followup_at",
    "replied",
]

console = Console()


def initialize_databases() -> None:
    csv_store.ensure_csv("recruiters.csv", RECRUITERS_FIELDS)
    csv_store.ensure_csv("email_sent_history.csv", HISTORY_FIELDS)
    Path("clients").mkdir(exist_ok=True)
    Path("scratch").mkdir(exist_ok=True)


def show_menu() -> None:
    table = Table(title="Recruitment Outreach Automation")
    table.add_column("Option", style="cyan", justify="right")
    table.add_column("Action", style="white")
    rows = [
        ("1", "Search LinkedIn for a candidate"),
        ("2", "Setup/test LinkedIn login session"),
        ("3", "View scraped recruiter records"),
        ("4", "Send outreach for a candidate"),
        ("5", "Send eligible follow-ups"),
        ("6", "Check Gmail replies"),
        ("7", "Generate analytics report"),
        ("8", "Run full pipeline for all candidates"),
        ("9", "Exit"),
    ]
    for option, action in rows:
        table.add_row(option, action)
    console.print(table)


def choose_candidate() -> str:
    candidates = list(CANDIDATE_ROLES)
    if not candidates:
        console.print("[red]No candidates configured in client_config.py[/red]")
        raise SystemExit(1)
    for index, candidate in enumerate(candidates, start=1):
        name = CLIENTS[candidate]["name"]
        console.print(f"[cyan]{index}[/cyan]. {name} ({candidate})")
    choice = console.input("Candidate number: ").strip()
    if not choice.isdigit() or not 1 <= int(choice) <= len(candidates):
        raise SystemExit("Invalid candidate selection")
    return candidates[int(choice) - 1]


def view_recruiters() -> None:
    rows = csv_store.read_rows("recruiters.csv")
    if not rows:
        console.print("[yellow]No recruiter records found[/yellow]")
        return
    table = Table(title=f"{len(rows)} Recruiters")
    table.add_column("Name")
    table.add_column("Email")
    table.add_column("Role")
    table.add_column("Status")
    for row in rows[-30:]:
        table.add_row(
            row["recruiter_name"],
            row["recruiter_email"],
            row["role"],
            row["email_sent_status"],
        )
    console.print(table)


def main() -> None:
    load_dotenv()
    initialize_databases()
    while True:
        show_menu()
        choice = console.input("Choose an option: ").strip()
        try:
            if choice == "1":
                candidate = choose_candidate()
                linkedin_scraper.scrape_candidate(candidate)
            elif choice == "2":
                linkedin_login.setup_login_session()
            elif choice == "3":
                view_recruiters()
            elif choice == "4":
                candidate = choose_candidate()
                gmail_sender.send_pending(candidate)
            elif choice == "5":
                followup_sender.send_followups()
            elif choice == "6":
                imap_reply_detector.check_replies()
            elif choice == "7":
                path = analytics.generate_report()
                console.print(f"[green]Report generated:[/green] {path}")
            elif choice == "8":
                linkedin_login.ensure_session()
                limit = int(console.input("Global daily send limit: ").strip() or "20")
                for candidate in CANDIDATE_ROLES:
                    linkedin_scraper.scrape_candidate(candidate)
                    gmail_sender.send_pending(candidate, daily_limit=limit)
                imap_reply_detector.check_replies()
                analytics.generate_report()
            elif choice == "9":
                console.print("Goodbye.")
                break
        except (KeyboardInterrupt, EOFError):
            console.print("\n[yellow]Operation cancelled[/yellow]")
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}")


if __name__ == "__main__":
    main()
