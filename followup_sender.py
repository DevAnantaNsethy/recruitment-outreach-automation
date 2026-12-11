from __future__ import annotations

import os
import smtplib
import ssl
import time
from pathlib import Path
from email.message import EmailMessage
from email.utils import make_msgid
from datetime import datetime, timedelta

import csv_store
import resume_customizer
from client_config import CLIENTS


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


def send_followups(days: int = 7, daily_limit: int = 10) -> int:
    gmail_email = os.getenv("GMAIL_EMAIL")
    app_password = os.getenv("GMAIL_APP_PASSWORD")
    if not gmail_email or not app_password:
        raise RuntimeError("Gmail SMTP credentials are missing from .env")

    cutoff = datetime.now() - timedelta(days=days)
    history = csv_store.read_rows("email_sent_history.csv")
    eligible = []
    for row in history:
        if (
            row["email_sent_status"] == "sent"
            and row["followup_count"] == "0"
            and row["replied"] == "0"
            and row["timestamp"]
        ):
            try:
                sent_at = datetime.strptime(row["timestamp"], "%Y-%m-%d %H:%M:%S")
            except ValueError:
                continue
            if sent_at <= cutoff:
                eligible.append(row)

    smtp = smtplib.SMTP("smtp.gmail.com", 587, timeout=30)
    smtp.starttls(context=ssl.create_default_context())
    smtp.login(gmail_email, app_password)
    sent = 0
    try:
        for row in eligible[:daily_limit]:
            candidate = CLIENTS.get(row["candidate"], {})
            message = EmailMessage()
            message["From"] = gmail_email
            message["To"] = row["recruiter_email"]
            if candidate.get("email"):
                message["CC"] = candidate["email"]
            message["Subject"] = (
                row["subject"] if row["subject"].lower().startswith("re:")
                else f"Re: {row['subject']}"
            )
            original_id = row["message_id"].strip()
            if original_id:
                message["In-Reply-To"] = original_id
                message["References"] = original_id
            message["Message-ID"] = make_msgid()
            message.set_content(
                f"Hi {row['recruiter_name']},\n\n"
                f"I wanted to follow up regarding the {row['role']} opportunity "
                "and confirm whether my candidate's profile could be a fit.\n\n"
                "Please let me know if you need additional details or availability.\n\n"
                f"Regards,\n{candidate.get('name', row['candidate'])}"
            )
            resume_path = resume_customizer.customize_resume(
                row["candidate"], row["role"], candidate
            )
            message.add_attachment(
                Path(resume_path).read_bytes(),
                maintype="application",
                subtype="pdf",
                filename=os.path.basename(resume_path),
            )
            smtp.send_message(message)
            row["followup_count"] = "1"
            row["last_followup_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
            sent += 1
            time.sleep(3)
    finally:
        smtp.quit()

    csv_store.write_rows("email_sent_history.csv", HISTORY_FIELDS, history)
    print(f"Follow-ups complete: {sent} sent.")
    return sent
