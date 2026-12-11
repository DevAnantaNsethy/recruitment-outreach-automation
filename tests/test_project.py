import csv
from pathlib import Path

import analytics
import csv_store
import followup_sender
import gmail_sender
import linkedin_scraper
import resume_customizer


def test_strict_filter_rejects_bench_posts():
    assert linkedin_scraper.matches_strict_filter(
        "We have a Java developer on my bench available immediately"
    )


def test_usa_location_filter_rejects_india():
    assert linkedin_scraper.is_usa_job("Java opening in Dallas, TX")
    assert not linkedin_scraper.is_usa_job("Java opening in Pune, India")


def test_extract_emails_normalizes_and_deduplicates():
    text = "Send to Recruiter@Example.COM or recruit@example.com"
    assert linkedin_scraper.extract_emails(text) == [
        "recruit@example.com",
        "recruiter@example.com",
    ]


def test_build_hook_uses_job_keywords():
    hook = gmail_sender.build_hook(
        "Seeking Java, Spring Boot, and PostgreSQL experience"
    )
    assert "Java" in hook
    assert "Spring Boot" in hook


def test_pdf_resume_is_used_without_ai_rewriting(tmp_path: Path, monkeypatch):
    resume = tmp_path / "candidate.pdf"
    resume.write_bytes(b"%PDF-1.4")
    monkeypatch.chdir(tmp_path)
    result = resume_customizer.customize_resume(
        "candidate", "Java developer role", {"name": "Candidate", "resume_candidates": [str(resume)]}
    )
    assert Path(result) == resume


def test_followup_attaches_resume_and_threads_original(tmp_path: Path, monkeypatch):
    history_path = tmp_path / "email_sent_history.csv"
    resume_path = tmp_path / "candidate.pdf"
    resume_path.write_bytes(b"%PDF-1.4 test")
    sent_messages = []

    fields = followup_sender.HISTORY_FIELDS
    csv_store.write_rows(history_path, fields, [{
        "recruiter_name": "Recruiter",
        "recruiter_email": "recruiter@example.com",
        "role": "Java Developer",
        "post_url": "",
        "candidate": "ananta",
        "email_sent_status": "sent",
        "timestamp": "2020-01-01 10:00:00",
        "subject": "Java Developer C2C",
        "message_id": "<original@example.com>",
        "followup_count": "0",
        "last_followup_at": "",
        "replied": "0",
    }])

    class FakeSMTP:
        def __init__(self, *args, **kwargs):
            pass

        def starttls(self, **kwargs):
            pass

        def login(self, *args):
            pass

        def send_message(self, message):
            sent_messages.append(message)

        def quit(self):
            pass

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GMAIL_EMAIL", "sender@example.com")
    monkeypatch.setenv("GMAIL_APP_PASSWORD", "test-password")
    monkeypatch.setattr(followup_sender.smtplib, "SMTP", FakeSMTP)
    monkeypatch.setattr(followup_sender.time, "sleep", lambda _: None)
    monkeypatch.setattr(
        followup_sender.resume_customizer,
        "customize_resume",
        lambda candidate_key, role, candidate: str(resume_path),
    )
    monkeypatch.setitem(
        followup_sender.CLIENTS,
        "ananta",
        {"name": "Ananta", "email": ""},
    )

    assert followup_sender.send_followups() == 1
    message = sent_messages[0]
    assert message["In-Reply-To"] == "<original@example.com>"
    assert message["References"] == "<original@example.com>"
    assert any(part.get_filename() == "candidate.pdf" for part in message.iter_attachments())
    updated = csv_store.read_rows(history_path)[0]
    assert updated["followup_count"] == "1"


def test_csv_store_migrates_headers(tmp_path: Path):
    path = tmp_path / "records.csv"
    fields = ["name", "email", "status"]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["name", "email"])
        writer.writeheader()
        writer.writerow({"name": "Jane", "email": "jane@example.com"})

    csv_store.ensure_csv(path, fields)
    rows = csv_store.read_rows(path)
    assert rows == [{"name": "Jane", "email": "jane@example.com", "status": ""}]


def test_analytics_report_is_generated(tmp_path: Path, monkeypatch):
    recruiters = tmp_path / "recruiters.csv"
    history = tmp_path / "email_sent_history.csv"
    csv_store.write_rows(recruiters, ["recruiter_name", "recruiter_email", "role", "post_url", "job_description", "email_sent_status", "timestamp"], [])
    csv_store.write_rows(history, [
        "recruiter_name", "recruiter_email", "role", "post_url", "candidate",
        "email_sent_status", "timestamp", "subject", "message_id",
        "followup_count", "last_followup_at", "replied",
    ], [{
        "recruiter_name": "Sam",
        "recruiter_email": "sam@example.com",
        "role": "Java",
        "post_url": "",
        "candidate": "safi",
        "email_sent_status": "sent",
        "timestamp": "2026-01-01 10:00:00",
        "subject": "Java C2C",
        "message_id": "<test>",
        "followup_count": "0",
        "last_followup_at": "",
        "replied": "1",
    }])
    monkeypatch.chdir(tmp_path)
    output = analytics.generate_report()
    assert Path(output).exists()
    assert "Reply rate" in Path(output).read_text(encoding="utf-8")
