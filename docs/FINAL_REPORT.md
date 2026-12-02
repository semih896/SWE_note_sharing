# Note Sharing App

### Semester project report

Project target date: 4 December 2026. Evidence snapshot: 2 December 2026. The team must confirm the official submission date, submission channel, and presentation slot with the instructor.

| Submission details | Details / team confirmation |
| --- | --- |
| Course | Software Engineering — Semester Team Project |
| Project title | Note Sharing App |
| Three team members | `[Member 1 name, student ID]` · `[Member 2 name, student ID]` · `[Member 3 name, student ID]` |
| Instructor | `[Instructor name]` (confirm team & topic registration) |
| Submission date | 4 December 2026 |
| Source repository | `https://github.com/semih896/SWE_note_sharing` *(earlier baseline history in `CanY0nd/SWE_note_sharing`: `0cb9381`, `73eee80`; record final commit hash after push)* |
| Live deployment | `https://semihvrl.pythonanywhere.com` (PythonAnywhere WSGI, Python 3.10) |

## 1. Problem, idea and scope

University course notes are dispersed across messaging groups, personal cloud drives, and phone photos. Files get lost in long chat histories, it is often unclear which course or topic a file belongs to, students cannot easily judge note quality, and nobody reviews wrong or inappropriate uploads. The Note Sharing App provides one browser-based platform for students to share authorized study material and retrieve relevant notes by course code or title. Star ratings help readers evaluate usefulness, while a report queue and automatic hiding threshold allow moderators to keep content appropriate.

### Objectives
1. Centralize university course notes in one searchable library organized by course code and title.
2. Enable fast note discovery (search response under 2 seconds) with inline file previews and safe downloads.
3. Surface material quality through 1–5 student ratings with automatic averages.
4. Maintain content integrity via user reporting, automatic hiding at three open reports, and moderator review.

### Version 1 scope

| Included in version 1 | Explicitly outside the scope |
| --- | --- |
| Registration, login, logout with university email domain check | Email mailbox ownership verification and university SSO |
| Validated upload (PDF, JPG, PNG ≤ 10 MB) with title, course code, optional description | Mobile applications (iOS/Android) |
| Case-insensitive search by course code or title + course filter chips | Real-time collaborative note editing |
| Inline PDF/image preview and authorized file download | Comments and direct messaging between users |
| Owner note management (`/notes/mine`) and logical removal | Email or push notifications |
| 1–5 ratings (upsert + average) and owner self-rating prevention | Selling notes or payment processing |
| Reporting, 3-report auto-hide, and moderator review queue | Cloud object storage (analyzed as future change in Section 8) |

### Assumptions and constraints
- The initial deployment targets one university domain (`mail2.gantep.edu.tr`, configurable via environment variable). Domain matching establishes address eligibility only and does not verify mailbox ownership.
- The application is accessed through a standard web browser and backed by SQLite plus private local file storage (`instance/uploads/`).
- Users may upload only material they have permission to distribute; uploads are capped at 10,000,000 bytes and restricted to PDF, JPG/JPEG, and PNG formats.
- A three-member team delivered the system under a shortened deadline (4 December 2026).

## 2. Requirements engineering

Requirements derive from the problem statement, the working report baseline, the project brief, and scenario analysis of typical campus workflows (such as exam-night search, uploading an invalid or oversized file, duplicate reporting, and moderator review). No formal interviews or field observations were claimed; any user feedback is documented only when conducted.

### Stakeholders and user roles

| Stakeholder | Role / interest |
| --- | --- |
| Student (primary user role) | Registers, logs in/out, uploads validated notes, searches/previews/downloads visible notes, rates, reports, and manages/removes own uploads. |
| Moderator (primary user role) | Inherits all student capabilities and additionally views the open report queue, inspects hidden note metadata, accepts/dismisses reports, and removes notes. |
| System administrator | Provisions moderator accounts administratively, configures secrets/environment variables, and maintains deployment backups. |
| Course instructor (indirect) | Indirect beneficiary of better-organized, peer-reviewed course material. |

### Functional requirements

| ID | Increment | Functional acceptance criteria |
| --- | --- | --- |
| FR1 | 1 | Unique approved-domain email, salted password hash, login/logout, and administrative moderator provisioning. |
| FR2 | 1 | Signed-in user uploads required title, course code, optional description, and validated PDF/JPG/PNG file (≤ 10 MB). |
| FR3 | 1 | Signed-in user lists and searches visible notes by course code or title (case-insensitive) with a clear empty state. Course content (description, inline preview, file download and search results) is never shown without sign-in; visitors see only aggregate counts and summaries of recent visible notes (title, course code, file type, rating, date) on the landing page. |
| FR4 | 1 | Signed-in user views metadata, previews files inline, and downloads visible content via authorized routes. |
| FR5 | 2 | Eligible non-owner user rates a visible note with an integer 1–5 and sees the computed average. |
| FR6 | 2 | Eligible non-owner user reports a visible note with a nonblank reason (1–500 characters). |
| FR7 | 2 | Moderator lists open reports with reasons and counts, inspects hidden metadata, accepts or dismisses reports, and can logically remove notes. |
| FR8 | 1 | Owner manages active uploads (`/notes/mine`) and logically removes their own note; related records and private files are retained. |

### Non-functional requirements and business rules

- **NFR1 (Performance):** Maximum search response time under 2 seconds across 10 requests over 100 seeded notes (verified: max **0.0363 s**).
- **NFR2 (Security):** Store salted password hashes only (Werkzeug) and enforce authentication, CSRF, and role/ownership authorization server-side.
- **NFR3 (Upload constraint):** Accept only PDF, JPG/JPEG, or PNG files with matching magic-byte signatures and size ≤ 10,000,000 bytes.
- **NFR4 (Usability):** Three new volunteers each complete their first upload within 3 minutes. **Status:** Evaluation deferred / pending timed volunteer trial before submission.
- **Business rules:** **BR1** one rating per user/note (resubmitting updates the score); **BR2** owners cannot rate their own notes; **BR3** three distinct open reports automatically set a visible note to `HIDDEN` until moderator review (dismissal restores `VISIBLE` when `< 3` open reports remain; acceptance sets terminal `REMOVED` and closes remaining open reports); **BR4** only the owner or a moderator can remove a note; **BR5** one lifetime report per user/note and no self-reporting; **BR6** ordinary search/detail/file routes exclude `HIDDEN` and `REMOVED`, while moderators may inspect `HIDDEN` metadata only; **BR7** removal is logical and terminal, retaining database records and private files; **BR8** public registration always assigns `STUDENT`.

### User stories and acceptance criteria

**Student story (US1 — Upload a note).** As a student, I want to upload my course notes with a course code so classmates can find them easily.
- *Given* an authenticated student provides a nonblank title, course code, optional description, and a valid PDF/JPG/PNG file ≤ 10,000,000 bytes, *when* submitted, *then* the file is stored privately and the note becomes `VISIBLE` and searchable.
- *Given* missing required fields, an unsupported extension, a mismatched file signature, or a file > 10,000,000 bytes, *when* submitted, *then* the upload is rejected (`400`) without creating a file or database record (and client-side validation highlights invalid inputs immediately).
- *Given* database persistence fails after the private file is written, *when* commit rolls back, *then* the service attempts compensating file deletion, logs any cleanup failure safely, and returns a safe `500` error.

**Moderator story (US2 — Review reports).** As a moderator, I want to review reported notes so I can remove inappropriate material quickly.
- *Given* open reports exist, *when* the moderator opens `/moderation/reports`, *then* the queue displays each report's reason, per-note open count, note status, and a `BR3 3+ threshold` warning when three or more open reports have hidden the note.
- *Given* the moderator accepts a report, *then* the note transitions terminally to `REMOVED`, remaining open reports on that note close as `DISMISSED`, and file access is denied.
- *Given* the moderator dismisses a report, *then* that report becomes `DISMISSED` and visibility is restored to `VISIBLE` only if fewer than three open reports remain.

### Alternate and exceptional flows
- **Invalid or oversized file:** Rejected client-side before upload and re-validated server-side (`400` / `413` above envelope limit) with zero database or disk side effects.
- **Storage write failure / mid-stream I/O error:** Partial files are unlinked immediately inside `LocalFileStorage.save`, no database row is created, and a safe `500` error is returned.
- **Database commit failure after storage:** Transaction rolls back, stored file is deleted, and cleanup failure (if any) is logged without leaking internal error details.
- **Duplicate report or stale moderation decision:** Rejected with `409 Conflict` (rendered as an error page on standard form POST or an in-page warning toast on JS fetch).
- **Empty search result:** Displays a clear empty state (`No notes match your search.`) with reset and upload actions.
- **Unauthorized access:** Anonymous requests to protected routes redirect to `/login`; authenticated forbidden actions return `403`; hidden or removed content returns `404` on standard routes.

## 3. Process choice and project planning

### Methodology rationale
The **Incremental Model** was chosen because the deadline was shortened to 4 December 2026 for a three-member team. Delivering Increment 1 first guaranteed an end-to-end working student workflow (accounts, upload, search, preview/download, owner removal) before adding Increment 2 (ratings, reporting, auto-hide, moderation) and finalizing the UI/UX layer. Vertical feature slices gave each workstream end-to-end ownership across routes, services, persistence, and tests, decoupled by shared actor, repository, and storage protocols.
- *Why not pure plan-driven (Waterfall)?* Postponing implementation and integration until late in a two-week window would leave no demonstrable software if late integration failed.
- *Why not full Scrum?* Multi-sprint ceremonies, velocity tracking, and formal retrospectives add unnecessary overhead for three developers over two weeks; lightweight daily check-ins and a prioritized gate checklist provided sufficient coordination.

### Work breakdown and responsibilities

| Work package | Main tasks | Assigned workstream / owner | Presentation segment |
| --- | --- | --- | --- |
| WP1 — Analysis & Planning | Problem definition, scope, FR1–FR8, NFR1–NFR4, BR1–BR8, risk plan | Member 1 (Workstream A) | Problem, requirements, process & plan (10–12 min) |
| WP2 — UML & Architecture | Use Case, Activity, Class, Sequence, Architecture diagrams & contracts | Member 2 (Workstream B) | UML models, architecture & design patterns (10–12 min) |
| WP3 — Increment 1 (Core) | Auth/sessions (A), upload/storage/detail/removal (B), search/layout (C) | All members (vertical slices) | Live code walkthrough (`auth.py`, `notes.py`, `storage.py`) |
| WP4 — Increment 2 (Quality) | Ratings (A), reporting & BR3 threshold (B), moderator queue/review (C) | All members (vertical slices) | Live code walkthrough (`quality.py`, `database.py`) |
| WP5 — UI/UX & Deployment | 60-30-10 dark/light theme, previews, modals/toasts, PythonAnywhere WSGI | Member 3 + team integration | Live end-to-end demonstration |
| WP6 — Testing & Final Report | Unit/integration/system/performance tests, traceability, report, rehearsal | All members | Testing results, evaluation & Q&A (10–12 min + 4 min Q&A) |

### Original plan compared with actual delivery

| Baseline milestone | Original plan | Observed delivery & deviation |
| --- | --- | --- |
| Foundation & Phase 0 | 28 Nov | Phase 0 analysis, contract decisions, and team approval were completed on 30 Nov (workspace initially held design drafts only). |
| Increment 1 (Core demo) | 29–30 Nov | Integrated and verified on 30 Nov (24 pytest tests + headless Chrome PNG workflow run). |
| Increment 2 & feature freeze | 1–2 Dec | Increment 2 (ratings, reporting, BR3 auto-hide, moderation) and `/notes/mine` were verified on 30 Nov (31 pytest tests + Chrome moderation rehearsal). On 2 Dec, the 60-30-10 dark/light UI/UX redesign, Python 3.10 WSGI deployment (`semihvrl.pythonanywhere.com`), and 9 additional automated tests (unit fake-repo, full CSRF, T16 cleanup-log, T21 partial-write, UI/UX) were completed (**40 pytest tests passing**); the FR3 visitor-boundary test raised the suite to **41**. |
| Testing & final package | 3–4 Dec | Automated verification is complete (41/41 passed) and the time-stamped PDF report was regenerated. Pending: verified member names/IDs/contributions, optional NFR4 volunteer trial, and live 3-presenter rehearsal. |

### Risk management

| Risk | Type | Potential impact | Practical mitigation / contingency |
| --- | --- | --- | --- |
| Compressed deadline | Project | Incomplete workflows at demo time | Deliver releasable Increment 1 first; gate reporting, auto-hide, and moderation together as one atomic slice; document any deferred trial honestly. |
| Coupled cross-layer dependencies | Project | Developers blocked waiting on other layers | Agree shared service, repository, and DTO contracts (`CONTRACTS.md`) up front; use fakes and isolated pytest fixtures. |
| Upload storage or DB commit failure | Product / technical | Orphaned files on disk or inconsistent DB rows | Validate extension, magic bytes, and exact 10 MB limit before saving; unlink partial writes; delete stored file and log cleanup errors on DB rollback. |
| Unauthorized access or report race conditions | Product / security | Exposure of hidden/removed files or inconsistent BR3 hiding | Enforce server-side actor/role checks and CSRF on all state-changing routes; serialize eligibility and state updates in SQLite `BEGIN IMMEDIATE` transactions. |
| Deployment runtime mismatch (Python version / WSGI) | Technical | Application crashes on hosting server | Provide dedicated `wsgi.py` loading server `.env`, add Python 3.10 `StrEnum` fallback in `models.py`, and verify with `python -m pytest` on PythonAnywhere. |

## 4. UML models

### Figure 1. Use case model

![usecase diagram](uml/rendered/usecase.svg)

Visitors view the public landing overview (aggregate visible counts and recent visible note titles only), register, or sign in. Authenticated students upload, search, view/download, rate, report, and delete their own notes, while moderators extend the student role with report review, hidden-metadata inspection, and note removal. Upload includes file validation, and reporting extends to automatic hiding at three open reports.

### Figure 2. Upload activity

![activity diagram](uml/rendered/activity.svg)

The browser first pre-checks required fields, file type, and size so common mistakes are fixed before submission; this check is advisory only. The server then checks authentication, CSRF, required metadata, file signature, and the 10,000,000-byte limit before writing the file under an opaque key. If database commit fails after storage, the system rolls back, attempts file cleanup, and logs any cleanup failure while returning a safe error.

### Figure 3. Domain class model

![class diagram](uml/rendered/class.svg)

Each note has one owner, normalized course code, opaque `file_key`, trusted `content_type`, and explicit `NoteStatus`. Ratings and reports link one user to one note with database uniqueness constraints and score/reason checks. Logical removal (`REMOVED`) retains related records for auditability rather than cascading physical deletes.

### Figure 4. Report creation sequence

![sequence diagram](uml/rendered/sequence.svg)

The report service opens a serialized `BEGIN IMMEDIATE` SQLite transaction before verifying visibility, non-ownership, and lifetime uniqueness via repositories. Inserting the `OPEN` report, counting open reports, and transitioning to `HIDDEN` at threshold occur atomically in one transaction, with full rollback on persistence failure. Standard HTML submissions return `303` redirects or error pages, while progressive-enhancement `app.js` requests (`X-Requested-With: fetch`) receive `200`/`409` JSON responses for in-page toast feedback.

*Model-to-code consistency note:* Central user stories (US1 upload, US2 moderation) and business rules (BR1–BR8) appear consistently across all four diagrams and the implementation. Domain responsibilities shown as helper methods in the conceptual class diagram (`verifyPassword()`, `isVisible()`, `updateScore()`, `accept()`, `dismiss()`) are executed inside the service layer (`auth.py`, `notes.py`, `quality.py`) so SQLAlchemy ORM entities remain lightweight persistence models.

## 5. Architecture and design decisions

### Figure 5. Layered monolith

![architecture diagram](uml/rendered/architecture.svg)

### Architectural style, justification, and trade-offs
The system uses a **Three-Layer Monolithic Client–Server Architecture** deployed as a single Flask web application:
1. **Presentation Layer:** Flask blueprints (`auth.py`, `notes.py`, `discovery.py`, `quality.py`), Jinja2 templates, local Bootstrap 5.3.3, and zero-dependency `app.css` / `app.js`. Handles HTTP requests, sessions, CSRF, form parsing, and HTML/JSON rendering.
2. **Service Layer:** `AccountService`, `Notes`, `Ratings`, and `Reports`. Owns all authorization checks, business rules (BR1–BR8), and SQLite transaction boundaries.
3. **Data Access Layer:** SQLAlchemy repositories (`SqlUserRepository`, `SqlNoteRepository`, `SqlRatingRepository`, `SqlReportRepository`) and the private `LocalFileStorage` adapter writing outside `static/`.

- **Fit for team size, project needs, and quality attributes:** One codebase and single WSGI deployment unit keep setup simple for three developers under a two-week schedule. Centralizing BR1–BR8 exclusively in services improves **maintainability** (e.g., changing `HIDE_THRESHOLD = 3` touches one constant) and **security** (authorization and validation cannot be bypassed across scattered routes).
- **Alternatives rejected:** *Microservices* would add network orchestration, cross-service transactions, and deployment overhead unwarranted for a single-university app. A *separate SPA front end (e.g., React) + REST API* would duplicate routing, build tooling, and validation logic for minimal v1 gain over server-rendered Jinja2 enhanced with lightweight vanilla JS.
- **Primary trade-off:** SQLite serializes writes (`BEGIN IMMEDIATE`), which guarantees atomic BR3 threshold transitions with zero external DB server overhead, but scales vertically only as a single node and would become a write bottleneck under heavy university-wide concurrency.

### Justified design patterns

**Pattern 1 — Repository (`UserRepository`, `NoteRepository`, `RatingRepository`, `ReportRepository`)**
- *Problem:* Mixing SQLAlchemy queries directly into service methods couples business rules (e.g., lifetime report uniqueness, BR3 visibility transitions) to SQLite, making rule verification slow and harder to read.
- *Responsibility sketch:* `UserRepository` (`find_by_id`, `find_by_email`, `find_emails_by_ids`, `insert`), `NoteRepository` (`find_by_id`, `save`, `search_visible`, `list_visible_courses`, `visible_stats`, `list_recent_visible`, `list_owned`, `update_status`), `RatingRepository` (`upsert`, `average`, `summary`, `summaries`, `find_user_score`), `ReportRepository` (`find_by_id`, `find_by_pair`, `has_report`, `insert`, `list_open`, `count_open`, `update_status`, `close_open`). Services execute zero direct SQL queries; repositories never commit; services own the shared transaction.
- *Benefit:* Business rules can be unit-tested directly with in-memory fake repositories (verified in `tests/test_ui_ux.py`), and migrating SQLite to PostgreSQL confines changes to repository adapters and engine configuration.
- *Trade-off:* Adds protocol definitions and an extra indirection layer for a small application.

**Pattern 2 — Strategy (`FileStorage` / `LocalFileStorage`)**
- *Problem:* Hard-coding local filesystem writes across upload, preview, download, and rollback paths would require rewriting `Notes` whenever storage moves to cloud object storage.
- *Responsibility sketch:* `FileStorage` protocol defines `save(file) -> key`, `open(key) -> BinaryIO`, `delete(key) -> None`, and `size(key) -> int | None`. `LocalFileStorage` confines opaque 32-hex keys inside `instance/uploads/` and unlinks partial writes on failure; a future `CloudFileStorage` can implement the exact same interface.
- *Benefit:* Upload rollback simply invokes `storage.delete(key)`, storage failures are isolated behind one seam, and switching backends requires adding one class and wiring it in `create_app()`.
- *Trade-off:* Adds a small upfront abstraction while only one concrete storage backend exists in version 1.

## 6. Implementation and collaboration

### Modules and technologies

| Technology | Used for | Reason |
| --- | --- | --- |
| Python 3.10+ & Flask 3.1.3 | Web server, blueprints, WSGI routing | Familiar to all team members; lightweight, explicit, and easy to deploy on PythonAnywhere via `wsgi.py`. |
| SQLite + SQLAlchemy 2.1.9 | Relational persistence & constraints | Zero-server setup, enforces `FK`/`CHECK`/`UNIQUE` constraints and `BEGIN IMMEDIATE`, trivial to isolate per pytest run. |
| Flask-WTF 1.3.0 & Werkzeug | CSRF tokens & salted password hashing | Meets SEC1 and NFR2 out of the box without custom cryptography. |
| Jinja2 + Bootstrap 5.3.3 + `app.css`/`app.js` | Server-rendered UI & progressive UX | Fast server rendering with offline Bootstrap plus a custom 60-30-10 dark/light theme, drag-and-drop pre-check, inline previews, and modal/toast feedback with zero external JS libraries. |
| pytest 9.2.0 | Unit, integration, system & performance tests | Clean fixture isolation (`tmp_path`) and direct Flask test client integration. |
| Git + GitHub + PythonAnywhere | Version control & live hosting | Shared history, reproducible deployment via `git clone`/`git pull`, and live HTTPS demo URL. |

**Implemented modules:**
- `note_sharing/auth.py` & `auth_context.py`: registration, exact domain check, salted password hashing, login/logout, and per-request session actor resolution.
- `note_sharing/notes.py` & `storage.py`: upload validation (extension, magic bytes, 10 MB cap), private `LocalFileStorage` adapter, authorized inline/attachment serving, `/notes/mine`, batch metadata enrichment, landing overview, and logical removal.
- `note_sharing/discovery.py`: authenticated listing/search (`unicode_casefold`) and visible course filter chips.
- `note_sharing/quality.py`: 1–5 rating upsert/average, lifetime-unique reporting, BR3 auto-hiding, moderator queue/hidden inspection/review, and progressive-enhancement JSON responses (`X-Requested-With: fetch`) for in-page star updates and `409 Conflict` toasts.
- `note_sharing/models.py`, `database.py`, `contracts.py`, `cli.py`, `errors.py`, `wsgi.py`: SQLAlchemy schema with Python 3.10+ compatible `StrEnum` and `CHECK`/`UNIQUE`/`FK` constraints, `BEGIN IMMEDIATE` transaction manager, shared DTOs/protocols, `init-db`/`seed-demo` CLI commands, and WSGI entry point.
- `note_sharing/templates/*.html`, `static/css/app.css`, `static/js/app.js`: responsive 60-30-10 dark (default) and light theme (`localStorage`), hero search landing page, card-based browse view with course chips and `/` shortcut, drag-and-drop upload pre-validation, inline `<img>`/`<iframe>` detail previews, interactive 5-star rating, report modal, and toast notifications.

### Feature status (December 2, 2026)

| Feature | Requirement | Status |
| --- | --- | --- |
| Register, log in, log out, university domain check & roles | FR1, BR8, NFR2 | Completed |
| Upload note with drag-and-drop pre-check, signature & 10 MB validation, rollback | FR2, NFR3 | Completed |
| Search and browse visible notes by course code or title + course chips | FR3, NFR1 | Completed |
| Note detail with inline PDF/image preview and authorized download | FR4, BR6 | Completed |
| Interactive 1–5 rating with upsert and owner self-rating guard | FR5, BR1, BR2 | Completed |
| Modal reporting, lifetime duplicate 409 check, and 3-report auto-hide | FR6, BR3, BR5 | Completed |
| Moderator queue, BR3 3+ badge, hidden metadata inspection, accept/dismiss | FR7, BR3, BR6 | Completed |
| Owner `/notes/mine` management and logical removal by owner or moderator | FR8, BR4, BR7 | Completed |

*Design refinements vs. early Nov 23 draft:* During implementation, the team tightened security and consistency by requiring authentication on `/notes` search (while `/` shows aggregate counts and visible note summaries that route through login), replacing hard-delete cascade with terminal logical removal (`REMOVED`, BR7) to retain audit history, normalizing `course_code` directly on `Note`, and standardizing browser form posts on PRG `303 See Other` (with optional JSON responses for in-page JS toasts).

### Collaboration, version control, and live screenshots
Development followed vertical feature slices coordinated around shared contracts (`CONTRACTS.md`) and incremental regression gates (`0cb9381` for Increment 1 core, `73eee80` for Increment 2 ratings/moderation, followed by `/notes/mine`, the December 2 UI/UX redesign, Python 3.10 compatibility, and WSGI deployment published to `https://github.com/semih896/SWE_note_sharing` and hosted live at `https://semihvrl.pythonanywhere.com`). Secrets (`.env`), local databases (`instance/*.sqlite3`), private uploads (`instance/uploads/`), and virtual environments (`.venv/`) remain excluded via `.gitignore`.

*(Before exporting the final PDF, attach 2–3 brief screenshots from `https://semihvrl.pythonanywhere.com` illustrating the Browse view with course chips, the Note Detail view with inline preview & 5-star rating, and the Moderator Review queue with the BR3 `3+` badge; do not paste raw source-code listings into the report.)*

## 7. Testing and evaluation

### Test strategy across levels
1. **Unit tests (`pytest` with in-memory fakes):** Verify `Ratings.rate` (BR1 upsert, BR2 self-rating, invalid scores), `Reports.create_report` (BR3 threshold, BR5 duplicate/self-report), `LocalFileStorage` key confinement/partial-write cleanup, and `current_actor` session resolution without HTTP or SQLite.
2. **Integration tests (Flask test client + temporary SQLite & private upload directory):** Exercise full route → service → repository → SQLite/storage flows, CSRF enforcement across all state-changing routes, concurrency races via `ThreadPoolExecutor` + `Barrier`, and forced DB/storage failure rollbacks.
3. **System & browser acceptance tests:** Validate the end-to-end user journey (register → login → upload → search → view/download → logout) in both Flask client and earlier headless Chrome rehearsals (PNG upload/download and full moderation lifecycle).
4. **Performance verification (NFR1):** Time 10 consecutive search requests over 100 seeded notes and assert maximum latency `< 2.0 s`.

### Test execution summary
The **40-case automated pytest suite** passed in **12.46 seconds** on Windows, Python 3.12.0, Flask 3.1.3, SQLAlchemy 2.1.9, Flask-WTF 1.3.0, and pytest 9.2.0 (`.\.venv\Scripts\python.exe -m pytest -v -s`), and was also verified on PythonAnywhere (Linux, Python 3.10, `python -m pytest -q`). After the FR3 clarification, the added visitor-boundary test brought the suite to **41 passed** (Windows, Python 3.14.3, 48.43 s).

| Case / level | Condition or input | Expected outcome | Observed outcome (Dec 2, 2026) | Result |
| --- | --- | --- | --- | --- |
| T01 / system | Register, login, upload valid PDF, search, open, download | Matching metadata and PDF bytes | Passed end-to-end; PDF bytes, headers (`private, no-store`), and logout auth check verified. | Pass |
| T02–T03 / integration (boundary) | 10,000,001 bytes vs. exact 10,000,000 bytes | Reject oversize; accept boundary | Oversize returned `400` with no row/file; exact 10 MB persisted intact. | Pass |
| T04 / integration (negative) | `.exe` file and executable renamed `.pdf` | Reject both with no side effects | Both returned `400`; upload directory and DB remained empty. | Pass |
| T05 / integration (negative) | Omit title, course code, file individually; omit description | Reject missing required fields; allow optional description | Missing required fields returned `400`; optional description succeeded. | Pass |
| T06 / integration | Case-insensitive course/title search with visible, unrelated, and hidden notes | Return only matching visible notes | Returned exact visible matches; excluded hidden/unrelated notes; wildcard `%` escaped literally. | Pass |
| T07–T08 / unit & integration (BR1, BR2) | Same user rates 3 then 5; owner self-rates or submits 0/6/3.5 | Single row updated to 5; invalid/self ratings rejected | Verified both via pure fake-repository unit test and HTTP integration (mean `3.5 / 5`; self `403`, invalid `400`). | Pass |
| T09–T10 / unit & integration (BR3, BR5) | 1st, 2nd, 3rd distinct open reports; self-report & duplicate report | Visible after 2, `HIDDEN` after 3; duplicate `409` | Verified via fake-repository unit test and HTTP integration; hidden on 3rd report (`404` on student routes); duplicate returned `409` (HTML & JSON). | Pass |
| T11, T20 / integration (negative) | Wrong password, duplicate email, unapproved domain, `role=MODERATOR` tampering | No session on bad login; wrong domain rejected; role always `STUDENT` | Bad login `401`, duplicate `409`, bad domain `400`, stored role verified `STUDENT` with salted hash. | Pass |
| T12–T13 / integration (BR3, FR7) | Moderator accepts report vs. dismisses report from 3 to 2 open | Accept → `REMOVED` & close others; dismiss → `VISIBLE` | Status transitions, queue counts, and hidden metadata inspection (no download link) matched contract. | Pass |
| T14–T15, T32 / integration (BR4, BR7) | Non-owner removal, student moderator access, owner & moderator removal | Unauthorized `403`; authorized terminal `REMOVED` | Non-owner/student actions returned `403`; removal retained files/history and updated `/notes/mine`. | Pass |
| T16, T21 / unit & integration (fault) | Mid-stream storage write failure; DB commit failure with cleanup and forced cleanup failure | No partial file; safe `500`, rollback, cleanup attempted and logged | Mid-stream stream failure left `uploads/` empty; DB commit failure deleted file; forced cleanup failure returned safe `500` and logged error. | Pass |
| T25, T28, T30 / integration (concurrency & security) | Concurrent duplicate/threshold reports, missing/invalid CSRF across all POST routes, forced report/review rollback | Unique pair, `400` on bad CSRF, atomic rollback | Concurrency barrier produced `[303, 409]` and `[303, 404]`; all Increment 1 & 2 POST routes rejected missing/invalid CSRF (`400`); report/note rolled back together. | Pass |
| UI/UX suite (`test_ui_ux.py`) | Landing overview stats, course chips, inline `<img>`/`<iframe>`, BR2 notice, AJAX fetch JSON | Visible-only stats, preview tags, `200`/`409` JSON | All UI/UX regression assertions passed. | Pass |
| FR3 visitor boundary / integration | Anonymous visitor opens `/`, `/notes`, search, detail, `/view`, `/download` | Landing shows title/course code only (no description); every content route redirects to `/login` | Matched; description absent from landing, all five routes returned `/login`. | Pass |
| T18 / performance (NFR1) | 10 searches over 100 seeded notes | Max response time `< 2.0 s` | Observed max **0.0363 s** (range `0.0233–0.0363 s`). | Pass |
| T19 / acceptance (NFR4) | Three first-time volunteers upload a note | Each completes within 3 minutes | Deferred by the team; no volunteer timings recorded yet. | Not run |

### Defects caught and resolved during testing
- **Moderator queue copy regression:** While redesigning `moderation.html`, adding explanatory subtitle text containing `"3 open"` caused `test_reporting_visibility_dismiss_and_accept` (`queue.data.count(b"3 open") == 3`) to fail (`4 == 3`). Rewording the subtitle fixed the regression immediately.
- **Python 3.10 hosting compatibility:** Deploying to PythonAnywhere (Python 3.10) revealed that `enum.StrEnum` requires Python 3.11+. Adding a clean `try/except ImportError` fallback in `note_sharing/models.py` preserved identical behavior across Python 3.10–3.13 without schema changes.

## 8. Quality, maintenance and future evolution

### Quality attributes

| Quality attribute | Why it matters | How the design addresses it | How tests verify it |
| --- | --- | --- | --- |
| **Security** | Student credentials and private/hidden/removed uploads must not be misused or exposed. | Salted Werkzeug password hashing (NFR2), per-request server-side session actor & role resolution, Flask-WTF CSRF on all state-changing forms, extension + magic-byte + 10 MB upload checks, opaque 32-hex keys confined in private `instance/uploads/`, `private, no-store` and `nosniff` file headers. | T02–T04, T11, T14, T17, T20, T22–T23, T28 (full Increment 1 & 2 CSRF matrix). |
| **Maintainability** | Rules, UI, and storage backends evolve after version 1 without breaking core behavior. | All business rules (BR1–BR8) live solely in the service layer; Repository and `FileStorage` Strategy decouple persistence and file I/O; DTO enrichment and the full 60-30-10 UI redesign landed with zero schema changes. | 41-case automated regression suite (unit fake-repo tests + integration + rollback tests T07–T16, T30). |

### Realistic future change: migrating uploaded files to cloud object storage
If adoption grows from one department to the whole university, local disk capacity and single-server backups become bottlenecks, motivating a move from `instance/uploads/` to managed cloud object storage (e.g., S3 or Google Cloud Storage):

| Impacted area | Expected impact |
| --- | --- |
| **Requirements** | Add availability, durability, and backup-recovery NFRs; evaluate revised file-size limits and transfer timeouts. |
| **Components** | Implement `CloudFileStorage` conforming to the `FileStorage` protocol (`save`/`open`/`delete`/`size`) and wire it in `create_app()` configuration; `Notes`, routes, and templates stay largely unchanged while continuing to enforce visibility via authorized routes. |
| **Data** | Retain opaque `Note.file_key` as the cloud object key; run a one-time migration script transferring existing local files with checksum verification. |
| **Tests** | Add mocked cloud-client integration tests for network timeouts, retries, and cleanup compensation; re-run T01–T04, T16, T21, and authorization/visibility tests against the new adapter. |

### Known technical debt and limitations
- **Search scalability:** Search relies on SQLite `unicode_casefold` substring matching without full-text indexing (FTS5) or pagination. It is fast for 100 notes (max `0.0363 s`), but response sizes and scan times will grow linearly at thousands of notes.
- **Logical removal retention:** Because BR7 retains database rows and private files on disk after removal, a future retention/archival purge job is needed to bound disk growth.
- **Security boundaries:** Magic-byte checks verify file format prefixes rather than performing antivirus/malware scanning, and exact-domain checks confirm email address eligibility rather than mailbox ownership.

## 9. Conclusion, contributions and references

The application delivers all eight functional requirements (FR1–FR8), business rules (BR1–BR8), and security/performance targets (NFR1–NFR3) in a responsive dark/light campus web experience deployed live on PythonAnywhere and backed by **41 passing automated tests**. Remaining items prior to final grading are filling in verified team member identities/individual contributions, running the optional 3-volunteer NFR4 timing trial (or keeping it honestly marked `Not run`), embedding live screenshots, and completing the 3-presenter rehearsal (30–40 minutes total, ≥ 10 minutes per member).

### Lessons learned
1. **Agreeing shared contracts before coding prevented rework:** Defining `Actor`, DTOs, repository protocols, and HTTP error conventions early allowed vertical feature slices and the later UI/UX redesign to integrate cleanly without schema migrations.
2. **Transaction boundaries matter for business rules:** Concurrency testing proved that report uniqueness, counting `OPEN` reports, and transitioning to `HIDDEN` must execute inside one serialized `BEGIN IMMEDIATE` transaction.
3. **Automated regression tests pay off immediately during UI changes:** A minor subtitle wording change in `moderation.html` was caught within seconds by `pytest`, preventing a subtle verification mismatch before demo day.
4. **Testing on the target hosting runtime early catches environment gaps:** Deploying to PythonAnywhere caught the Python 3.10 `StrEnum` difference and reinforced keeping environment assumptions explicit.

### Individual contributions

| Team member | Verified name & student ID | Main contributions (replace placeholders with actual evidence) |
| --- | --- | --- |
| Member 1 | `[Name, Student ID]` | Problem/requirements/planning; authentication, roles, sessions, and rating workflow + tests (`auth.py`, `quality.py`). |
| Member 2 | `[Name, Student ID]` | UML models, architecture, schema, upload validation, private storage Strategy, reporting, and rollback tests (`models.py`, `notes.py`, `storage.py`). |
| Member 3 | `[Name, Student ID]` | Discovery/search, moderator review queue, 60-30-10 UI/UX layer, PythonAnywhere deployment, and regression testing (`discovery.py`, `templates/`, `static/`, `tests/`). |

### References

1. Sommerville, I. *Software Engineering*, 10th ed. Pearson, 2016.
2. Object Management Group. *Unified Modeling Language (UML) Specification*, Version 2.5.1, 2017 (`omg.org/spec/UML/2.5.1`).
3. Gamma, E., Helm, R., Johnson, R., Vlissides, J. *Design Patterns: Elements of Reusable Object-Oriented Software*. Addison-Wesley, 1994 (Strategy pattern).
4. Fowler, M. *Patterns of Enterprise Application Architecture*. Addison-Wesley, 2002 (Repository pattern).
5. Flask, SQLAlchemy, Flask-WTF, SQLite, pytest, and Bootstrap 5.3.3 documentation (MIT license vendored in `note_sharing/static/bootstrap.LICENSE`).
6. Software Engineering Semester Project Guidelines, pp. 1–4, and team repository history/traceability artifacts.

**AI assistance disclosure.** Earlier report drafts and initial UML models used Claude (Anthropic). Planning, core implementation, tests, diagram synchronization, and report updates used ChatGPT/Codex. The December 2 UI/UX design system, template modernization, DTO enrichment, Python 3.10 compatibility, WSGI setup, expanded unit/CSRF/partial-write/UI tests (`test_ui_ux.py`), and report/documentation synchronization were assisted by Antigravity (Gemini). The post-redesign architecture review, FR3 clarification and visitor-boundary test, activity-diagram pre-check update, and the time-stamped PDF report build were assisted by Claude (Anthropic). All outputs were reviewed, executed, and verified against the running codebase; the team takes full responsibility and should adapt this disclosure to university policy before submission.
