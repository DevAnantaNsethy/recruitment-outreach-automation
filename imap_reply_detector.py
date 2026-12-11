from __future__ import annotations

import imaplib
import os
from email import policy
from email import message_from_bytes
from email.utils import parseaddr
from datetime import datetime, timedelta

import csv_store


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


def check_replies(days: int = 30) -> int:
    email_address = os.getenv("GMAIL_EMAIL")
    app_password = os.getenv("GMAIL_APP_PASSWORD")
    if not email_address or not app_password:
        raise RuntimeError("Gmail credentials are missing from .env")

    history = csv_store.read_rows("email_sent_history.csv")
    unreplied = [row for row in history if row["replied"] == "0"]
    if not unreplied:
        print("Reply sync complete: no pending replies.")
        return 0

    oldest = datetime.now() - timedelta(days=days)
    for row in unreplied:
        try:
            sent_at = datetime.strptime(row["timestamp"], "%Y-%m-%d %H:%M:%S")
            oldest = min(oldest, sent_at)
        except (KeyError, ValueError):
            pass

    imap = imaplib.IMAP4_SSL("imap.gmail.com", 993)
    imap.login(email_address, app_password)
    imap.select("INBOX", readonly=True)
    date_text = oldest.strftime("%d-%b-%Y")
    _, data = imap.search(None, "SINCE", date_text)
    message_ids = data[0].split() if data else []
    sender_addresses = set()

    for start in range(0, len(message_ids), 100):
        batch = message_ids[start:start + 100]
        _, messages = imap.fetch(",".join(str(value, "ascii") for value in batch).encode(), "(RFC822)")
        for item in messages:
            if not isinstance(item, tuple):
                continue
            message = message_from_bytes(item[1], policy=policy.default)
            sender_addresses.add(parseaddr(message.get("From", ""))[1].lower())

    updated = 0
    for row in history:
        if row["recruiter_email"].lower() in sender_addresses:
            if row["replied"] == "0":
                row["replied"] = "1"
                updated += 1

    imap.close()
    imap.logout()
    csv_store.write_rows("email_sent_history.csv", HISTORY_FIELDS, history)
    print(f"Reply sync complete: {updated} reply/replies detected.")
    return updated
