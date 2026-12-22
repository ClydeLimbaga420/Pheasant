# TASKS.md

Current roadmap for Pheasant after restoring the `c11f270` baseline.

## 0. Baseline Restore
- [x] Restore repository to `c11f270` (`improve api control`).
- [x] Remove files added after that commit.
- [x] Re-add `AGENTS.md` and `TASKS.md`.
- [x] Verify Python files compile.

## 1. Stabilize Current App
- [ ] Verify a normal `python main.py` run on the restored baseline.
- [ ] Confirm first OAuth works with the existing `credentials.json`.
- [ ] Confirm scanning 50 inbox emails completes with the original simple scanner.
- [ ] Confirm classification and cleanup recommendations appear in the dashboard.
- [ ] Confirm scan results are saved to SQLite.
- [x] Display scanned emails oldest first after a scan.
- [x] Scan the oldest inbox emails first.
- [x] Improve heuristic classification so obvious promos/newsletters become cleanup candidates.

## 2. Fix Known Rough Edges
- [ ] Clean `requirements.txt` to minimal direct dependencies when requested.
- [ ] Add optional config/settings support only if requested.
- [ ] Improve user-facing error messages for auth/network/API failures without changing scan behavior.
- [x] Prevent long close waits if a scan is running.
- [ ] Ensure cancellation stops promptly between emails.

## 3. Safe Cleanup Feature
- [ ] Add checkbox multi-select for batch cleanup.
- [x] Add confirmation before any cleanup action.
- [x] Move only approved `Cleanup Candidate` emails to Gmail Trash.
- [x] Add session undo (untrash) and show per-item results.
- [ ] Persist cleanup decisions so re-scans respect user choices.
- [x] Never permanently delete emails.

## 4. Quality
- [ ] Add `pytest` tests for scanner parsing, classifier, cleanup rules, and DB round-trips.
- [ ] Add lint/typecheck tooling and document commands.
- [ ] Keep docs aligned after every feature change.

## 5. Cloud AI Classification
- [x] Use Anthropic Claude as the cloud AI provider with batched, validated JSON classification.
- [x] Configure `ANTHROPIC_API_KEY` and `ANTHROPIC_MODEL` through `.env` (see `.env.example`).
- [x] Fall back to local heuristic classification when unconfigured or on API errors.
- [x] Show the active classifier and AI reason in email details.
- [x] Document cloud data transfer and the local-only opt-out in `READMe.md`.

## 6. Gmail Storage and UI Polish
- [x] Capture Gmail `sizeEstimate` for scanned messages.
- [x] Display scanned inbox storage with a flat, per-category breakdown bar and legend.
- [x] Add a light/dark theme toggle persisted with `QSettings` (flat colors only, no gradients).
- [x] Refine spacing, card hierarchy, button states, and category/recommendation colors.

## 7. Account Storage Quota and Fetch Limit
- [x] Add `drive.metadata.readonly` scope with automatic one-time re-authorization when scopes change.
- [x] Fetch Google Account storage quota (`about.get`) on a background thread and display used/free space.
- [x] Add a 50 / 100 / 150 email fetch selector persisted with `QSettings`.

## Definition of Done
- Behave at least as fast and reliably as the `c11f270` baseline.
- No email is deleted or moved without explicit user confirmation.
- Secrets stay local; email content is sent only to Anthropic when explicitly configured.
- Changes are minimal and do not break scanning, categorization, or SQLite history.
