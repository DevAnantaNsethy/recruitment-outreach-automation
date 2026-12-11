from __future__ import annotations

import os
import smtplib
import ssl
import time
from email.utils import make_msgid
from email.message import EmailMessage
from pathlib import Path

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

JD_KEYWORDS = [
    "Java", "Spring Boot", "Spring", "Microservices", "REST", "API",
    "PostgreSQL", "Oracle", "SQL", "AWS", "Azure", "Docker", "Kubernetes",
    "Kafka", "React", "Angular", "Python", "JavaScript", "TypeScript",
]


def build_hook(job_description: str) -> str:
    lower = job_description.lower()
    matches = [keyword for keyword in JD_KEYWORDS if keyword.lower() in lower]
    if not matches:
        return "My technical background and contract availability align with this opportunity."
    selected = ", ".join(matches[:3])
    return f"My hands-on experience with {selected} maps directly to what you are looking for."


def send_pending(candidate_key: str, dry_run: bool = False, daily_limit: int = 20) -> int:
    candidate = CLIENTS[candidate_key]
    recruiters = csv_store.read_rows("recruiters.csv")
    history = csv_store.read_rows("email_sent_history.csv")
    contacted = {
        (row["recruiter_email"].lower(), row["candidate"].lower())
        for row in history
        if row["email_sent_status"] == "sent"
    }

    sent_count = 0
    gmail_email = os.getenv("GMAIL_EMAIL")
    app_password = os.getenv("GMAIL_APP_PASSWORD")
    if not dry_run and (not gmail_email or not app_password):
        raise RuntimeError("Gmail SMTP credentials are missing from .env")

    smtp = None
    if not dry_run:
        smtp = _connect_smtp(gmail_email, app_password)

    try:
        for recruiter in recruiters:
            if sent_count >= daily_limit:
                break
            email = recruiter["recruiter_email"].strip().lower()
            if not email or (email, candidate_key.lower()) in contacted:
                continue
            if recruiter["email_sent_status"] not in ("pending", ""):
                continue

            subject = f"{candidate['name']} - {recruiter['role']} C2C"
            hook = build_hook(recruiter["job_description"])
            message = EmailMessage()
            message["From"] = gmail_email or "dry-run@example.com"
            message["To"] = email
            if candidate.get("email"):
                message["CC"] = candidate["email"]
            message["Subject"] = subject
            message["Message-ID"] = make_msgid()
            message.set_content(
                f"Hi {recruiter['recruiter_name']},\n\n"
                f"I saw your post for {recruiter['role']}.\n{hook}\n\n"
                f"{candidate['name']} is available {candidate.get('availability', 'immediately')} "
                "and open to a C2C engagement.\n\n"
                "Please let me know if this role is a fit.\n\n"
                f"Regards,\n{candidate['name']}\n{candidate.get('phone', '')}"
            )

            if not dry_run:
                pdf_path = resume_customizer.customize_resume(
                    candidate_key, recruiter["job_description"], candidate
                )
                message.add_attachment(
                    Path(pdf_path).read_bytes(),
                    maintype="application",
                    subtype="pdf",
                    filename=Path(pdf_path).name,
                )
                smtp.send_message(message)

            history.append(
                {
                    "recruiter_name": recruiter["recruiter_name"],
                    "recruiter_email": email,
                    "role": recruiter["role"],
                    "post_url": recruiter["post_url"],
                    "candidate": candidate_key,
                    "email_sent_status": "sent",
                    "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "subject": subject,
                    "message_id": message["Message-ID"] or "",
                    "followup_count": "0",
                    "last_followup_at": "",
                    "replied": "0",
                }
            )
            recruiter["email_sent_status"] = "sent"
            sent_count += 1
            if not dry_run:
                time.sleep(3)
    finally:
        if smtp:
            smtp.quit()

    csv_store.write_rows("recruiters.csv", [
        "recruiter_name", "recruiter_email", "role", "post_url",
        "job_description", "email_sent_status", "timestamp",
    ], recruiters)
    csv_store.write_rows("email_sent_history.csv", HISTORY_FIELDS, history)
    print(f"Outreach complete: {sent_count} email(s) processed.")
    return sent_count


def _connect_smtp(email: str, password: str) -> smtplib.SMTP:
    try:
        smtp = smtplib.SMTP("smtp.gmail.com", 587, timeout=30)
        smtp.starttls(context=ssl.create_default_context())
        smtp.login(email, password)
        return smtp
    except Exception:
        smtp = smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30)
        smtp.login(email, password)
        return smtp
