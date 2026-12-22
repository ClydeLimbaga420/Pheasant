# AGENTS.md

Guidance for coding agents working in this repository.

## Project
- Pheasant is a PySide6 desktop app that scans a Gmail inbox, classifies emails, and recommends safe cleanup actions.
- Restored baseline: commit `c11f270` (`improve api control`).
- Entry point: `main.py` -> `ui.dashboard.launch_app()`.
- Core flow: `core.gmail_client.connect_gmail()` -> `core.email_scanner.scan_emails()` -> `core.email_classifier.classify_emails()` -> `core.cleanup_engine.evaluate_emails()` -> `database.db.save_scan_results()`.

## Commands
- Install deps: `python -m pip install -r requirements.txt`
- Run app: `python main.py`
- Quick syntax check: `python -m py_compile main.py core/gmail_client.py core/email_scanner.py core/email_classifier.py core/cloud_classifier.py core/storage_client.py core/cleanup_engine.py database/db.py ui/dashboard.py`
- No test/lint/typecheck suite is configured yet. If one is added, document it here.

## Current Repo Map
- `main.py` - application entry point.
- `ui/dashboard.py` - PySide6 UI, `ScanWorker` thread, scan controls, table, filters, details, storage display, flat light/dark toggle.
- `core/gmail_client.py` - Google OAuth desktop flow (`get_credentials()`, `gmail.modify` + `drive.metadata.readonly` scopes) and Gmail API service.
- `core/email_scanner.py` - simple sequential inbox scan: list references, fetch each email, parse headers/body/`sizeEstimate`, `format_storage_size()`.
- `core/email_classifier.py` - conservative keyword/label-based categories plus Claude classification with heuristic fallback.
- `core/cloud_classifier.py` - Anthropic Claude batched classification and response parsing.
- `core/storage_client.py` - Google Account storage quota lookup via Drive `about.get`.
- `.env.example` - template for `ANTHROPIC_API_KEY` and `ANTHROPIC_MODEL`.
- `core/cleanup_engine.py` - age/label/category policy -> `Keep` / `Review` / `Manual Review` / `Cleanup Candidate`.
- `core/cleanup_actions.py` - Gmail Trash/undo helpers for explicit cleanup actions.
- `database/db.py` - SQLite storage (`database/pheasant.db`): `scans`, `emails`, `scan_emails`.
- `READMe.md` - user-facing overview and roadmap.
- `TASKS.md` - current work plan.

## Current Limitations
- Trash/undo is available only for selected `Cleanup Candidate` emails; no permanent delete exists.
- Storage quota requires the Drive API enabled and a one-time OAuth re-authorization for the `drive.metadata.readonly` scope.
- No `config/` module; optional `.env` config via `.env.example` for Anthropic (`ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL`).
- No `requirements-dev.txt`, no external skills, no test suite.
- `requirements.txt` is a broad environment dump and should be cleaned only when explicitly requested.

## Safety & Privacy
- Never commit or print secrets: `credentials.json`, `token.json`, `.env`, `database/*.db`.
- Never auto-delete or auto-move emails. Deletion actions must be explicit, user-confirmed, and reversible.
- Do not widen Gmail OAuth scopes without strong justification and a README update.
- Treat classification as heuristic. When uncertain, prefer `Keep`, `Review`, or `Manual Review`.
- Email metadata and truncated body text are sent only to Anthropic when `ANTHROPIC_API_KEY` is configured; no other external services or telemetry.
- Keep tokens, API keys, and local email storage private.

## Conventions
- Python, 4-space indentation, small focused modules under `core/` and `ui/`.
- Keep long work in `QThread`; communicate with the UI via Qt signals.
- Prefer pure, testable functions in `core/`.
- Preserve clear user-facing status messages and the `[PHEASANT]` / `[PHEASANT DB]` console log style.
- Use flat colors only in the UI (no gradients); keep the light/dark theme toggle working.
- Make minimal changes. Do not add unrelated modules or complexity.
- Do not add code comments unless asked.
- Update `READMe.md` and `TASKS.md` when behavior or roadmap changes.
