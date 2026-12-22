
# Pheasant

### AI-Powered Gmail Cleaner

**A smarter inbox. Less clutter. More control.**

Pheasant is an intelligent Gmail cleaning agent designed to analyze, organize, and identify unnecessary emails using AI.

It helps users maintain a cleaner inbox by identifying promotional messages, outdated notifications, newsletters, duplicates, and other potentially irrelevant emails.

Instead of manually checking hundreds or thousands of emails, Pheasant analyzes them and recommends which messages should be kept or removed.

---

## Overview

Pheasant connects to Gmail through the official Google Gmail API and uses Anthropic Claude for cloud AI email classification when an API key is configured, with a local heuristic fallback when it is not.

The application is designed with user control and account security in mind.

Emails are analyzed first, and deletion recommendations are presented for review before any cleanup action is performed.

## Features

### Email Analysis
- Scan Gmail inbox messages.
- Extract sender, subject, date, and message content.
- Identify promotional and subscription emails.
- Detect potentially outdated notifications.
- Identify duplicate messages.
- Display current Google Account storage condition (used/free of quota) and scanned inbox size with a per-category breakdown.

### AI Classification
- Classify emails through Anthropic Claude (`claude-haiku-5-5` by default) when `ANTHROPIC_API_KEY` is set.
- Fall back to local heuristic scoring (keywords, sender patterns, Gmail labels, and bulk-mail signals) when no key is configured or the API call fails.
- Protect starred, important, and personal-category mail from cloud downgrades.
- Identify promotional, newsletter, social, and potentially unnecessary messages.
- Explain why an email is recommended for removal.
- Distinguish important messages from ordinary inbox clutter.

### Smart Cleanup
- Switch between flat light and dark themes from the header; your choice is saved locally.
- Review AI-generated recommendations.
- Choose how many oldest inbox emails to fetch: 50, 100, or 150.
- The oldest inbox emails are scanned and displayed first.
- Old low-value promotions/newsletters (and old social notifications) can be marked as Cleanup Candidates.
- Select a Cleanup Candidate email and move it to Gmail Trash after confirmation.
- Undo the last Trash action from the current session.
- Maintain a history of cleanup activities.

### Security
- Official Gmail API integration.
- Google OAuth 2.0 authentication.
- Gmail modify scope used only for explicit Trash/undo actions.
- Drive metadata read-only scope used only to display your storage quota; it does not read Drive file contents.
- User approval before deletion.
- No permanent deletion; Trash actions are reversible.
- Local storage of application data.
- Email metadata and truncated body text are sent to Anthropic only when `ANTHROPIC_API_KEY` is configured; leave it unset to keep all analysis local.

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application |
| Gmail API | Gmail integration |
| Google Drive API | Account storage quota |
| Google OAuth 2.0 | Authentication |
| PySide6 | Desktop interface |
| SQLite | Local database |
| Anthropic Claude | Cloud AI email classification |
| python-dotenv | Environment configuration |

---

## Project Structure

```text
Pheasant/
│
├── main.py
├── README.md
├── requirements.txt
├── .gitignore
├── .env.example
├── credentials.json
├── token.json
│
├── core/
│   ├── __init__.py
│   ├── gmail_client.py
│   ├── email_scanner.py
│   ├── email_classifier.py
│   ├── cloud_classifier.py
│   ├── storage_client.py
│   ├── cleanup_engine.py
│   └── cleanup_actions.py
│
├── config/
│   └── settings.py
│
├── database/
│   └── db.py
│
└── ui/
    └── dashboard.py
```

*Note: credentials.json and token.json are local secret files and must never be committed to Git.*

---

## Installation

### Requirements

- Windows 10 or later
- Python 3.10 or later
- Internet connection
- Google account

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/Pheasant.git
cd Pheasant
```

### 2. Install dependencies

```bash
python -m pip install --upgrade pip

pip install -r requirements.txt
```

### 3. Configure Google Cloud

1. Create a Google Cloud project.
2. Enable the Gmail API and the Google Drive API.
3. Configure Google OAuth.
4. Create OAuth credentials using Desktop app.
5. Download the credentials JSON file.
6. Place it in the project root as `credentials.json`.

### 4. Configure Claude AI (optional)

1. Copy `.env.example` to `.env` in the project root.
2. Set `ANTHROPIC_API_KEY` to your Anthropic API key.
3. Optionally change `ANTHROPIC_MODEL` (default: `claude-haiku-5-5`).

With a key set, truncated email content is sent to Anthropic for classification. Without a key, or if the API call fails, Pheasant uses local heuristic classification. Never commit `.env`.

### 5. Run the application

```bash
python main.py
```

Sign in using your Google account when the browser authorization window appears. If you authorized an earlier version of Pheasant, you will be asked to re-authorize once so the storage quota scope is granted.

---

## Security and Privacy

Pheasant is designed to prioritize account security and user control.

- Authentication is handled through Google's OAuth 2.0.
- Gmail access is provided through official API endpoints.
- Authentication tokens are stored locally.
- Credentials and tokens are excluded from Git.
- Initial development uses read-only Gmail permissions.
- Email deletion requires explicit user approval.
- When Claude AI is enabled, email metadata and truncated body text are transmitted to Anthropic; no other external AI or telemetry service is used.

Never share your OAuth credentials, Anthropic API key, or authentication tokens.

---

## Development Roadmap

- [x] Project initialization
- [x] Google Cloud project creation
- [x] Gmail API configuration
- [x] OAuth credentials creation
- [x] Gmail authentication implementation
- [x] Email scanning engine
- [x] Email content extraction
- [x] AI email classification
- [x] Cloud AI classification (Anthropic Claude) with local heuristic fallback
- [x] Google Account storage quota display
- [x] Configurable fetch limit (50, 100, 150)
- [x] Smart cleanup recommendations
- [x] PySide6 dashboard
- [x] Email deletion and recovery workflow
- [ ] Automated inbox scanning
- [ ] Application packaging

---

## Project Philosophy

Pheasant aims to make email management easier through intelligent automation.

The goal is not simply to delete emails, but to understand which emails deserve attention and which ones are only taking up space.

**Your inbox, intelligently managed.**

---

## License

This project is currently developed for personal and educational purposes.
