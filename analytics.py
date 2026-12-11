from __future__ import annotations

from collections import Counter
from pathlib import Path
from html import escape

import csv_store


def generate_report(output: str = "analytics_report.html") -> str:
    recruiters = csv_store.read_rows("recruiters.csv")
    history = csv_store.read_rows("email_sent_history.csv")

    sent = sum(row["email_sent_status"] == "sent" for row in history)
    replied = sum(row["replied"] == "1" for row in history)
    followups = sum(int(row["followup_count"] or 0) for row in history)
    reply_rate = (replied / sent * 100) if sent else 0.0
    candidates = Counter(row["candidate"] for row in history if row["candidate"])

    candidate_rows = "".join(
        f"<tr><td>{escape(name)}</td><td>{count}</td></tr>"
        for name, count in candidates.most_common()
    )
    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Outreach Analytics</title>
  <style>
    body {{ margin: 0; background: #0b1220; color: #e8eef8; font-family: Segoe UI, sans-serif; }}
    main {{ max-width: 960px; margin: 40px auto; padding: 24px; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 16px; }}
    .card {{ background: #151f32; border: 1px solid #26344d; border-radius: 12px; padding: 20px; }}
    .value {{ font-size: 36px; font-weight: 700; color: #65b7ff; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 24px; background: #151f32; }}
    th, td {{ border-bottom: 1px solid #26344d; padding: 12px; text-align: left; }}
  </style>
</head>
<body>
  <main>
    <h1>Outreach Analytics</h1>
    <div class="grid">
      <div class="card"><div class="value">{len(recruiters)}</div><div>Recruiters scraped</div></div>
      <div class="card"><div class="value">{sent}</div><div>Emails sent</div></div>
      <div class="card"><div class="value">{followups}</div><div>Follow-ups sent</div></div>
      <div class="card"><div class="value">{replied}</div><div>Replies</div></div>
      <div class="card"><div class="value">{reply_rate:.1f}%</div><div>Reply rate</div></div>
    </div>
    <table><thead><tr><th>Candidate</th><th>Emails sent</th></tr></thead>
    <tbody>{candidate_rows}</tbody></table>
  </main>
</body>
</html>
"""
    path = Path(output)
    path.write_text(html, encoding="utf-8")
    return str(path.resolve())
