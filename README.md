# Note Sharing App

A university note-sharing web application built with Python 3, Flask, SQLite, SQLAlchemy, Jinja2, locally served Bootstrap 5.3.3, and a custom 60-30-10 dark/light design system (`static/css/app.css`, `static/js/app.js`).

## Local setup on Windows

Use Python 3.10 or newer. In PowerShell, from the project directory:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
```

Set `NOTE_SECRET_KEY` in `.env` to the generated value. Registration checks that the address uses the exact configured domain, `mail2.gantep.edu.tr` by default. This is an eligibility check. Mailbox ownership verification is outside the current scope. The SQLite file and private uploads live under the ignored `instance/` directory.

```powershell
.\.venv\Scripts\python.exe -m flask --app note_sharing init-db
.\.venv\Scripts\python.exe -m flask --app note_sharing run
.\.venv\Scripts\python.exe -m pytest -q
```

Open [the local home page](http://127.0.0.1:5000/) after starting Flask. Tests use their own temporary database and upload directory. Database initialization creates missing tables. Schema migration support is pending.

## Demo data

For a disposable local database only, set `NOTE_ENABLE_DEMO=1` and choose a local `NOTE_DEMO_PASSWORD` of 8–128 characters in `.env`. Run:

```powershell
.\.venv\Scripts\python.exe -m flask --app note_sharing seed-demo
```

This seeds `demo.student@mail2.gantep.edu.tr`, `demo.moderator@mail2.gantep.edu.tr`, and one private PNG note for CS101. Both accounts can sign in with the local seed password. The command stores salted password hashes and preserves existing demo credentials on rerun. Use fictitious local credentials. Set `NOTE_ENABLE_DEMO=0` after seeding.

## Implemented features

- **Accounts & access control (FR1, BR8, NFR2, SEC3):** Registration restricted to the configured university domain, salted Werkzeug password hashing, login/logout with CSRF protection, and server-side session actor/role resolution. Public registration always assigns `STUDENT`; moderators are provisioned administratively.
- **Validated uploads & private storage (FR2, NFR3, SEC2):** Accepts PDF, JPEG, and PNG files with matching magic-byte signatures up to 10,000,000 bytes, stored under opaque keys in `instance/uploads/`. Includes a drag-and-drop upload zone with instant client-side type/size pre-validation and thumbnail/file preview while preserving server-side validation and atomic rollback with file cleanup.
- **Discovery, landing hub & inline previews (FR3, FR4, NFR1, BR6):** Interactive landing page (`/`) with hero search, live counts of visible notes/courses/contributors, a 3-step workflow guide, and featured visible notes. Authenticated discovery (`/notes`) provides card-based browsing with monospace course codes, file-type badges, ratings, file sizes, uploader labels, one-click course filter chips, and `/` search shortcut. Note detail (`/notes/<id>`) supports inline image (`<img>`) and PDF (`<iframe>`) previews plus authorized download (`private, no-store`, `nosniff`).
- **Ratings, reporting & moderation (FR5, FR6, FR7, BR1–BR5):** Interactive 5-star hover rating widget supporting single-rating upsert (BR1) and clear owner self-rating notice (BR2). Modal-based reporting enforces lifetime duplicate prevention (BR5) with `409 Conflict` / success toast feedback and automatically hides a note on the third distinct open report (BR3). Moderators review open reports in `/moderation/reports` (highlighting the BR3 `3+` threshold), inspect hidden note metadata in `/moderation/notes/<id>` without exposing file downloads, and accept (terminal removal + closing remaining open reports) or dismiss (recomputing visibility).
- **Owner management & logical removal (FR8, BR4, BR7):** Owners manage active (`VISIBLE` and `HIDDEN`) uploads at **My notes** (`/notes/mine`) and can remove their own notes logically. Moderators can also remove notes directly. Logical removal retains database records and private files while denying standard access.
- **UI & theme system:** Default dark mode (`#0D1117` / `#1B2432` / `#2EE59D`) and high-contrast light mode (`#F4F7F6` / `#1E293B` + `#FFFFFF` / `#00C48C` & `#008F66`) persisted in `localStorage`, built with zero external JS dependencies.

## Demo walkthrough

To demonstrate the full threshold workflow, upload a note as the seeded student and register three additional fictitious student addresses on the configured domain. Rate and update a score (BR1), submit a duplicate report to trigger the `409 Conflict` toast (BR5), then submit one report per account so the third report hides the note (BR3). Sign in as the seeded moderator to inspect hidden metadata, dismiss one report to restore visibility, and accept another to confirm terminal removal.

## Known limitations

Search uses literal case-insensitive substring matching without pagination. Logical removal retains private files and review history (physical retention/cleanup policy is deferred). Automated verification currently stands at **41 passing pytest cases** (unit, integration, system, concurrency, CSRF, rollback, FR3 visitor boundary, and performance); the timed volunteer trial for NFR4 remains pending. See [PROJECT_STATUS.md](PROJECT_STATUS.md), [TRACEABILITY.md](TRACEABILITY.md), and [docs/FINAL_REPORT.md](docs/FINAL_REPORT.md) for test evidence and [ROADMAP.md](ROADMAP.md) for ownership.
