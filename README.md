# LinkedIn & Gmail Recruiter Outreach

A Windows-oriented Python command-line tool for organizing recruiter outreach. It can search
LinkedIn content, collect public recruiter contact details, filter likely irrelevant posts,
send candidate-approved Gmail messages with a resume attached, track replies and follow-ups,
and generate a local HTML report.

> **Use responsibly.** Follow LinkedIn's terms, Gmail policies, and applicable privacy,
> employment, and anti-spam laws. Contact only recipients for whom you have an appropriate
> business purpose and legal basis. Review the collected contacts and message content before
> sending. This project is not affiliated with LinkedIn or Google.

## Features

- Interactive CLI for login setup, LinkedIn search, outreach, reply sync, follow-ups, and reporting.
- Manual LinkedIn authentication in a visible Brave browser; credentials are not stored by the app.
- Playwright search of LinkedIn content, with configurable target roles and exclusion keywords.
- Email extraction and configurable location/bench-post filters.
- CSV persistence for recruiter records and outreach history, including duplicate checks.
- Gmail SMTP sending with a per-run daily limit and a resume attachment.
- Gmail IMAP reply detection and threaded follow-ups after the configured wait period.
- Dark-themed, local HTML analytics report.

## Current limitations

- LinkedIn may change its page structure or restrict automated browsing; search selectors may need
  maintenance. Scraping results are not guaranteed to be complete or accurate.
- Search results and message drafts should be reviewed by a person before outreach.
- Outreach currently attaches the original PDF resume. AI resume rewriting is disabled because
  the prior implementation could create unverified claims rather than use source experience.
- Reply matching compares the incoming sender address with the contacted address; replies from
  aliases or different addresses may not be recognized automatically.
- Microsoft Word is needed only if a DOCX resume must be converted to PDF.

## Requirements

- Windows 10/11
- Python 3.10 or later
- Brave browser for the provided manual login flow
- Gmail account with 2-Step Verification and an App Password
- IMAP enabled in Gmail for reply synchronization
- Microsoft Word if converting DOCX resumes

## Installation

Open PowerShell in the project directory:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m playwright install chromium
Copy-Item .env.example .env
Copy-Item client_config.example.py client_config.py
```

Edit `.env` locally with your Gmail address and App Password. LinkedIn sign-in is completed
manually in the browser, so LinkedIn passwords are not required in `.env`. Add candidate details
and a resume to `client_config.py` and `clients/`. Never commit `.env`, `session.json`, resumes,
CSV records, or candidate-specific configuration.

## Run

```powershell
python main.py
```

Menu options:

| Option | Action |
| --- | --- |
| 1 | Search LinkedIn for configured candidate roles |
| 2 | Open Brave for manual LinkedIn login and save a local session |
| 3 | Review scraped recruiter records |
| 4 | Send outreach for a candidate |
| 5 | Send eligible threaded follow-ups |
| 6 | Check Gmail for replies |
| 7 | Generate `analytics_report.html` |
| 8 | Run the multi-candidate pipeline |
| 9 | Exit |

Review the recruiter CSV before sending. Option 4 sends email, and option 5 sends follow-ups;
both contact external recipients. Option 5 only selects unreplied messages that have aged at
least seven days by default.

## Configuration

### `.env`

Copy `.env.example` to `.env`. Set:

- `GMAIL_EMAIL`: sending Gmail address.
- `GMAIL_APP_PASSWORD`: Gmail App Password (not the normal account password).
- `GEMINI_API_KEY` and `GEMINI_MODEL`: reserved for future, correctly grounded AI resume work;
  not currently used by the outreach flow.
- OpenRouter and Groq settings are also optional and currently unused.

Keep all actual credentials out of source control and chat. If a credential is exposed, revoke
it with its provider and create a replacement.

### Candidate profiles

Edit the local, ignored `client_config.py`, following `client_config.example.py`. Add the resume
path to `resume_candidates`, then place the resume under the ignored `clients/` directory.
Candidate configuration and documents are intentionally excluded from Git.

## Data and privacy

The app stores `recruiters.csv`, `email_sent_history.csv`, and `session.json` locally. These can
contain personal data and authentication state; protect them and do not commit or share them.
`.gitignore` excludes these files, local configuration, resumes, and generated reports.

## Tests

```powershell
python -m pytest -q
```
