
# Pheasant

### AI-Powered Gmail Cleaner

**A smarter inbox. Less clutter. More control.**

Pheasant is an intelligent Gmail cleaning agent designed to analyze, organize, and identify unnecessary emails using AI.

It helps users maintain a cleaner inbox by identifying promotional messages, outdated notifications, newsletters, duplicates, and other potentially irrelevant emails.

Instead of manually checking hundreds or thousands of emails, Pheasant analyzes them and recommends which messages should be kept or removed.

---

## Overview

Pheasant connects to Gmail through the official Google Gmail API and uses AI-powered email classification to understand the relevance and importance of messages.

The application is designed with user control and account security in mind.

Emails are analyzed first, and deletion recommendations are presented for review before any cleanup action is performed.

## Features

### Email Analysis
- Scan Gmail inbox messages.
- Extract sender, subject, date, and message content.
- Identify promotional and subscription emails.
- Detect potentially outdated notifications.
- Identify duplicate messages.

### AI Classification
- Classify emails locally using heuristic scoring (keywords, sender patterns, Gmail labels, and bulk-mail signals).
- Identify promotional, newsletter, social, and potentially unnecessary messages.
- Explain why an email is recommended for removal.
- Distinguish important messages from ordinary inbox clutter.

### Smart Cleanup
- Review AI-generated recommendations.
- The oldest inbox emails are scanned and displayed first.
- Old low-value promotions/newsletters (and old social notifications) can be marked as Cleanup Candidates.
- Select a Cleanup Candidate email and move it to Gmail Trash after confirmation.
- Undo the last Trash action from the current session.
- Maintain a history of cleanup activities.

### Security
- Official Gmail API integration.
- Google OAuth 2.0 authentication.
- Gmail modify scope used only for explicit Trash/undo actions.
- User approval before deletion.
- No permanent deletion; Trash actions are reversible.
- Local storage of application data.

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application |
| Gmail API | Gmail integration |
| Google OAuth 2.0 | Authentication |
| PySide6 | Desktop interface |
| SQLite | Local database |
| AI / LLM | Email analysis and classification |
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
├── credentials.json
├── token.json
│
├── core/
│   ├── __init__.py
│   ├── gmail_client.py
│   ├── email_scanner.py
│   ├── email_classifier.py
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
2. Enable the Gmail API.
3. Configure Google OAuth.
4. Create OAuth credentials using Desktop app.
5. Download the credentials JSON file.
6. Place it in the project root as `credentials.json`.

### 4. Run the application

```bash
python main.py
```

Sign in using your Google account when the browser authorization window appears.

---

## Security and Privacy

Pheasant is designed to prioritize account security and user control.

- Authentication is handled through Google's OAuth 2.0.
- Gmail access is provided through official API endpoints.
- Authentication tokens are stored locally.
- Credentials and tokens are excluded from Git.
- Initial development uses read-only Gmail permissions.
- Email deletion requires explicit user approval.

Never share your OAuth credentials or authentication tokens.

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
