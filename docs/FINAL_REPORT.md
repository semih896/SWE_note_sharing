# Note Sharing App

### Semester project report

Project target date: 4 December 2026. Evidence snapshot: 2 December 2026. The team must confirm the official date, submission channel, and presentation slot with the instructor.

| Submission details | Team confirmation required |
| --- | --- |
| Three team members | Enter verified names and student IDs before submission. |
| Instructor | Enter the instructor's name and confirm the team and project registration. |
| Source repository | `github.com/CanY0nd/SWE_note_sharing` (update with final commit hash after pushing December 2 UI/UX and test updates) |

## 1. Problem, idea and scope

University course notes are dispersed across messaging groups, personal cloud drives, and phone photos. The Note Sharing App provides one web platform for students to share authorized study material and retrieve relevant notes by course code or title. Star ratings help readers evaluate usefulness, while a report queue and automatic hiding threshold allow moderators to keep content appropriate.

The delivered application covers university-domain accounts, private local file storage, validated upload, discovery/search, inline preview and download, owner note management (`/notes/mine`) and logical removal, 1–5 ratings, reporting with automatic hiding, and moderator review. The initial deployment targets one university (`mail2.gantep.edu.tr`). Out-of-scope items remain strictly excluded: email mailbox ownership verification, university SSO, mobile applications, real-time collaborative editing, comments/messaging, email/push notifications, payments, and cloud file storage.

## 2. Requirements engineering

Requirements derive from the working report baseline, project brief, and scenario analysis. Students upload, discover, rate, and report notes. Moderators inherit student capabilities and additionally review open reports, inspect hidden metadata, and remove notes. The system administrator provisions moderator accounts and manages deployment/backup. Course instructors are indirect beneficiaries.

| ID | Functional acceptance criteria |
| --- | --- |
| FR1 | Unique approved-domain email, salted password hash, login/logout, and administrative moderator provisioning. |
| FR2 | Signed-in user uploads required title, course code, optional description, and validated PDF/JPG/PNG file (≤ 10 MB). |
| FR3 | Signed-in user lists and searches visible notes by course code or title (case-insensitive) with a clear empty state. Course content (description, inline preview, file download and search results) is never shown without sign-in; visitors see only aggregate counts and summaries of recent visible notes (title, course code, file type, rating, date) on the landing page. |
| FR4 | Signed-in user views metadata, previews files inline, and downloads visible content via authorized routes. |
| FR5 | Eligible non-owner user rates a visible note with an integer 1–5 and sees the computed average. |
| FR6 | Eligible non-owner user reports a visible note with a nonblank reason (1–500 characters). |
| FR7 | Moderator lists open reports with reasons and counts, inspects hidden metadata, accepts or dismisses reports, and can logically remove notes. |
| FR8 | Owner manages active uploads (`/notes/mine`) and logically removes their own note; related records and private files are retained. |

### Non-functional requirements and business rules

- **NFR1 (Performance):** Maximum search response time under 2 seconds across 10 requests over 100 seeded notes (verified: max **0.0349 s**).
- **NFR2 (Security):** Store salted password hashes only (Werkzeug) and enforce authentication, CSRF, and role/ownership authorization server-side.
- **NFR3 (Upload constraint):** Accept only PDF, JPG/JPEG, or PNG files with matching magic-byte signatures and size ≤ 10,000,000 bytes.
- **NFR4 (Usability):** Three new volunteers each complete their first upload within 3 minutes. **Status:** Evaluation deferred / pending timed volunteer trial before submission.
- **Business rules:** **BR1** one rating per user/note (resubmitting updates the score); **BR2** owners cannot rate their own notes; **BR3** three distinct open reports automatically set a visible note to `HIDDEN` until moderator review (dismissal restores `VISIBLE` when `< 3` open reports remain; acceptance sets terminal `REMOVED` and closes remaining open reports); **BR4** only the owner or a moderator can remove a note; **BR5** one lifetime report per user/note and no self-reporting; **BR6** ordinary search/detail/file routes exclude `HIDDEN` and `REMOVED`, while moderators may inspect `HIDDEN` metadata only; **BR7** removal is logical and terminal, retaining database records and private files; **BR8** public registration always assigns `STUDENT`.

**Student story (US1).** When an authenticated student uploads a valid PDF/JPG/PNG file with a title and course code, the note becomes visible and searchable. Missing required fields, unsupported formats, mismatched signatures, or files exceeding 10,000,000 bytes are rejected without saving a file or database row. If database persistence fails after the private file write, the service rolls back and attempts file cleanup, logging any cleanup failure safely.

**Moderator story (US2).** The moderation queue displays open report reasons, per-note open counts, and a visual `3+` threshold warning when BR3 has hidden a note. Dismissing a report restores visibility if fewer than three open reports remain. Accepting a report marks the note `REMOVED` terminally and closes remaining open reports. Ordinary routes deny hidden and removed files; moderators can inspect hidden note metadata without file downloads.

## 3. Process choice and project planning

The Incremental Model reduced schedule risk under the compressed December 4 deadline by delivering and testing the core student workflow (Increment 1) before integrating ratings, reporting, and moderation (Increment 2) and completing the UI/UX layer. Vertical feature slices gave each workstream end-to-end ownership across routes, services, persistence, and tests, decoupled by shared actor, repository, and storage protocols.

| Baseline milestone | Observed delivery |
| --- | --- |
| 28–29 Nov foundation & Increment 1 | Phase 0 review/approvals, Phase 1 foundation, and Increment 1 core workflow were integrated and verified on 30 Nov (24 pytest tests + Chrome workflow run). |
| 1–2 Dec Increment 2 & feature freeze | Increment 2 (ratings, reporting, BR3 auto-hide, moderation) and `/notes/mine` were verified on 30 Nov (31 pytest tests + Chrome moderation rehearsal). On 2 Dec, the 60-30-10 dark/light UI/UX layer, inline previews, drag-and-drop pre-validation, modal/toast feedback, and 5 additional regression tests (including T16 cleanup-failure logging) were completed (**36 pytest tests passing**). |
| 3–4 Dec final package & presentation | Pending final team verification of names/IDs/contributions, optional NFR4 volunteer trial, PDF regeneration, GitHub push, and live 3-presenter rehearsal. |

### Parallel ownership and risk

| Workstream or risk | Responsibility or mitigation |
| --- | --- |
| A / B / C | A owns accounts and ratings. B owns upload, storage, lifecycle, and reporting. C owns discovery, layout/UI, and moderator review. |
| Coupled dependencies | Agree shared service/repository/DTO contracts up front and test with isolated fixtures and fakes. |
| Upload or commit failure | Validate extension, magic bytes, and exact byte limit before writing; delete stored file and log cleanup failures on DB rollback. |
| Unauthorized access and report races | Enforce actor/role checks and CSRF server-side; serialize eligibility + state updates with SQLite `BEGIN IMMEDIATE`. |
| Deadline pressure | Keep Increment 1 independently releasable and gate reporting, auto-hide, and moderation together as one transactionally verified slice. |

## 4. UML models

### Figure 1. Use case model

![usecase diagram](uml/rendered/usecase.svg)

Visitors see landing summaries (counts plus title and course code of recent visible notes, never course content), register, or sign in. Authenticated students upload, search, view/download, rate, report, and delete their own notes, while moderators extend the student role with report review, hidden-metadata inspection, and note removal. Upload includes file validation, and reporting extends to automatic hiding at three open reports.

### Figure 2. Upload activity

![activity diagram](uml/rendered/activity.svg)

The browser first pre-checks required fields, file type, and size so common mistakes are fixed before submission; this check is advisory only. The server then checks authentication, CSRF, required metadata, file signature, and the 10,000,000-byte limit before writing the file under an opaque key. If database commit fails after storage, the system rolls back, attempts file cleanup, and logs any cleanup failure while returning a safe error.

### Figure 3. Domain class model

![class diagram](uml/rendered/class.svg)

Each note has one owner, normalized course code, opaque `file_key`, trusted `content_type`, and explicit `NoteStatus`. Ratings and reports link one user to one note with database uniqueness constraints and score/reason checks. Logical removal (`REMOVED`) retains related records for auditability rather than cascading physical deletes.

### Figure 4. Report creation sequence

![sequence diagram](uml/rendered/sequence.svg)

The report service opens a serialized `BEGIN IMMEDIATE` SQLite transaction before verifying visibility, non-ownership, and lifetime uniqueness. Inserting the `OPEN` report, counting open reports, and transitioning to `HIDDEN` at threshold occur atomically in one transaction, with full rollback on persistence failure. The same route answers a plain form post with a `303` redirect or an error page, and an `app.js` fetch request (`X-Requested-With: fetch`) with `200`/`403`/`404`/`409` JSON shown as a toast.

## 5. Architecture and design decisions

### Figure 5. Layered monolith

![architecture diagram](uml/rendered/architecture.svg)

The browser communicates with a single Flask deployment organized into three layers: Presentation (Flask blueprints, Jinja2 templates, `app.css`/`app.js`), Service Layer (all business rules BR1–BR8 and transaction boundaries), and Data Access (SQLAlchemy repositories + private local `FileStorage`). Pages are server-rendered; `app.js` adds progressive enhancement only (theme, upload pre-check, and `fetch` calls to the rating/report routes, which return JSON instead of a redirect). The public landing route reads aggregate data through `NoteService` like every other route.

- **Repository pattern:** Services depend on repository protocols (`UserRepository`, `NoteRepository`, `RatingRepository`, `ReportRepository`) rather than raw SQL; the `Sql*Repository` classes are the only application code that issues queries. The UI/UX redesign first added display queries (owner labels, rating statistics, course chips, landing counts) directly inside `Notes` and `Reports`; these were moved behind new repository methods (`find_emails`, `stats`, `find_score`, `list_visible_courses`, `visible_counts`, `recent_visible`) so services can again be unit-tested with fakes (`test_landing_overview_uses_injected_repositories`). Trade-off: modest protocol maintenance overhead.
- **Strategy pattern (`FileStorage`):** The `save`/`open`/`delete`/`size` interface decouples note workflows from `LocalFileStorage` so cloud object storage can be introduced later by adding one adapter and configuration wiring. Trade-off: small upfront abstraction before a second backend exists.
- **Monolith + SQLite trade-off:** A single deployable codebase with SQLite simplifies local setup and isolated testing for three developers. Serialized SQLite writes (`BEGIN IMMEDIATE`) guarantee atomic threshold decisions at the cost of lower write concurrency under heavy university-wide load.

## 6. Implementation and collaboration

### Modules and technologies

Python 3.12, Flask 3.1.3, SQLAlchemy 2.1.9, SQLite, Flask-WTF 1.3.0, Jinja2, local Bootstrap 5.3.3, custom CSS/JS (`static/css/app.css`, `static/js/app.js`), and pytest 9.2.0 implement the design:

- `note_sharing/auth.py` & `auth_context.py`: registration, exact domain check, salted password hashing, login/logout, and per-request session actor resolution.
- `note_sharing/notes.py` & `storage.py`: upload validation (extension, magic bytes, 10 MB cap), private `LocalFileStorage` adapter, authorized inline/attachment serving, `/notes/mine`, batch metadata enrichment, landing overview, and logical removal.
- `note_sharing/discovery.py`: authenticated listing/search (`unicode_casefold`) and visible course filter chips.
- `note_sharing/quality.py`: 1–5 rating upsert/average, lifetime-unique reporting, BR3 auto-hiding, moderator queue/hidden inspection/review, and progressive-enhancement JSON responses (`X-Requested-With: fetch`) for in-page star updates and `409 Conflict` toasts.
- `note_sharing/models.py`, `database.py`, `contracts.py`, `cli.py`, `errors.py`: SQLAlchemy schema with `CHECK`/`UNIQUE`/`FK` constraints, `BEGIN IMMEDIATE` transaction manager, shared DTOs/protocols, and `init-db` / opt-in `seed-demo` CLI commands.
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

*Design refinements vs. early Nov 23 draft:* During implementation, the team tightened security and consistency by requiring authentication on `/notes` search and all course content (FR3 now states explicitly that `/` shows visitors only aggregate counts and visible note summaries that route through login), replacing hard-delete cascade with terminal logical removal (`REMOVED`, BR7) to retain audit history, normalizing `course_code` directly on `Note`, and standardizing browser form posts on PRG `303 See Other` (with optional JSON responses for in-page JS toasts).

The Git history baseline records Increment 1 in `0cb9381` and Increment 2 in `73eee80`; commit and record the final December 2 UI/UX and test update hash plus actual individual PR/review evidence before submission.

## 7. Testing and evaluation

The **36-case automated pytest suite** passed in **11.67–14.23 seconds** on Windows, Python 3.12.0, Flask 3.1.3, SQLAlchemy 2.1.9, Flask-WTF 1.3.0, and pytest 9.2.0 (`.\.venv\Scripts\python.exe -m pytest -v -s` and `-q`). After the repository refactor and FR3 clarification, two cases were added and the **38-case suite** passed in 45.72 s on Windows with Python 3.14.3 (`-q`). All tests run against isolated temporary SQLite databases and private upload folders. Earlier headless Chrome rehearsals also verified end-to-end PNG upload/download and full moderation flows.

| Case / level | Condition or input | Expected outcome | Observed outcome (Dec 2, 2026) | Result |
| --- | --- | --- | --- | --- |
| T01 / system | Register, login, upload valid PDF, search, open, download | Matching metadata and PDF bytes | Passed end-to-end; PDF bytes, headers (`private, no-store`), and logout auth check verified. | Pass |
| T02–T03 / integration | 10,000,001 bytes vs. exact 10,000,000 bytes | Reject oversize; accept boundary | Oversize returned `400` with no row/file; exact 10 MB persisted intact. | Pass |
| T04 / integration | `.exe` file and executable renamed `.pdf` | Reject both with no side effects | Both returned `400`; upload directory and DB remained empty. | Pass |
| T05 / integration | Omit title, course code, file individually; omit description | Reject missing required fields; allow optional description | Missing required fields returned `400`; optional description succeeded. | Pass |
| T06 / integration | Case-insensitive course/title search with visible, unrelated, and hidden notes | Return only matching visible notes | Returned exact visible matches; excluded hidden/unrelated notes; wildcard `%` escaped literally. | Pass |
| T07–T08 / integration | Same user rates 3 then 5 (BR1); owner self-rates or submits 0/6/3.5 (BR2) | Single row updated to 5; invalid/self ratings rejected | Score updated cleanly (mean `3.5 / 5` with second rater); self-rating `403`, invalid scores `400`. | Pass |
| T09–T10 / integration | 1st, 2nd, 3rd distinct open reports (BR3); self-report & duplicate report (BR5) | Visible after 2, `HIDDEN` after 3; duplicate `409` | Hidden on 3rd report and blocked (`404`) on search/detail/file routes; duplicate returned `409` (HTML & JSON). | Pass |
| T11 / integration | Wrong password and case-variant duplicate email | No session on bad login; single normalized account | Bad login returned `401`; duplicate email returned `409`; stored hash verified. | Pass |
| T12–T13 / integration | Moderator accepts report vs. dismisses report from 3 to 2 open | Accept → `REMOVED` & close others; dismiss → `VISIBLE` | Status transitions, queue counts, and hidden metadata inspection (no download link) matched contract. | Pass |
| T14–T15, T32 / integration | Non-owner removal, student moderator access, owner & moderator removal (BR4/BR7) | Unauthorized `403`; authorized terminal `REMOVED` | Non-owner/student actions returned `403`; removal retained files/history and updated `/notes/mine`. | Pass |
| T16, T21 / integration | Storage failure; DB commit failure with cleanup and forced cleanup failure | Safe `500`, rollback, cleanup attempted and logged | Storage/DB failures returned safe `500` without leaking internals; file cleaned up; failed cleanup logged (`test_ui_ux.py`). | Pass |
| T25, T28, T30 / integration | Concurrent duplicate/threshold reports, missing/invalid CSRF, forced report/review rollback | Unique pair, `400` on bad CSRF, atomic rollback | Concurrency barrier produced `[303, 409]` and `[303, 404]`; missing/invalid CSRF returned `400`; report/note rolled back together. | Pass |
| UI/UX suite (`test_ui_ux.py`) | Landing overview stats, course chips, inline `<img>`/`<iframe>`, BR2 notice, AJAX fetch JSON | Visible-only stats, preview tags, `200`/`409` JSON | All 5 UI/UX and T16 cleanup-log regression cases passed. | Pass |
| FR3 visitor boundary / integration | Anonymous visitor opens `/`, `/notes`, search, detail, `/view`, `/download` | Landing shows title/course code only (no description); every content route redirects to `/login` | Matched; description absent from landing, all five routes returned `/login`. | Pass |
| Repository isolation / unit | `Notes.landing_overview` built with in-memory fake repositories and a storage that fails on `size()` | Counts and rating stats come only from injected fakes; no file system access | Matched without a database. | Pass |
| T18 / performance (NFR1) | 10 searches over 100 seeded notes | Max response time `< 2.0 s` | Observed max **0.0349 s** (range `0.0236–0.0349 s`). | Pass |
| T19 / acceptance (NFR4) | Three first-time volunteers upload a note | Each completes within 3 minutes | Deferred by the team; no volunteer timings recorded yet. | Not run |

*Defect caught during UI/UX integration:* While styling the moderator queue header in `moderation.html`, explanatory copy containing the phrase `"3 open"` caused `test_reporting_visibility_dismiss_and_accept` (`queue.data.count(b"3 open") == 3`) to fail with `4 == 3`; rewording the subtitle resolved the regression immediately and confirmed the value of the automated suite.

## 8. Quality, maintenance and future evolution

**Security.** Werkzeug stores salted password hashes (NFR2). Actor identity and role are loaded from SQLite on every request. Flask-WTF CSRF protects all state-changing forms, and `LocalFileStorage` confines opaque 32-hex keys inside `instance/uploads/` so submitted filenames never become paths. File responses send `Cache-Control: private, no-store` and `X-Content-Type-Options: nosniff`. Known security boundaries: magic-byte checks validate format prefixes rather than scanning for malware, and exact-domain checks verify address eligibility rather than mailbox ownership.

**Maintainability.** Keeping business rules strictly in the service layer behind repository and storage protocols allowed the full UI/UX redesign and DTO enrichment to land with zero schema changes and immediate regression verification. A post-redesign review found that new display queries had bypassed the repositories and that `size()` was called outside the `FileStorage` interface; both were corrected and are guarded by a fake-repository unit test (38 tests in total). Known technical debt: search uses substring matching without full-text indexing or pagination, and logical removal will eventually require a retention/purge policy.

**Future change — moving to cloud object storage.** Migrating `instance/uploads/` to cloud storage (e.g., S3/GCS) would add availability/backup requirements, introduce a `CloudFileStorage` class implementing `FileStorage` (`save`/`open`/`delete`/`size`), migrate existing opaque `file_key` objects with checksum verification, and require new mocked-client integration tests for timeouts, cleanup compensation, and access control—leaving `Notes`, routes, and templates largely unchanged while keeping visibility enforced through authorized server routes.

## 9. Conclusion, contributions and references

The application delivers all eight functional requirements (FR1–FR8), business rules (BR1–BR8), and security/performance targets (NFR1–NFR3) in a cohesive dark/light campus web experience backed by 38 passing automated tests. Serialized transaction tests proved that report uniqueness, counting, and visibility transitions must share one `BEGIN IMMEDIATE` transaction, and rollback tests verified private file cleanup and safe error logging on persistence failures. Remaining pre-submission tasks are confirming verified member names/IDs/contributions, running the NFR4 volunteer trial if volunteers are available, and rehearsing the 3-member presentation.

| Planned ownership | Contribution entry pending team verification |
| --- | --- |
| Member 1 | Confirm name, student ID, actual authentication/rating/requirements tasks and supporting evidence. |
| Member 2 | Confirm name, student ID, actual UML/architecture/note/storage/reporting tasks and supporting evidence. |
| Member 3 | Confirm name, student ID, actual discovery/UI-UX/moderation/testing tasks and supporting evidence. |

### References

1. Sommerville, I. *Software Engineering*, 10th ed. Pearson, 2016.
2. Object Management Group. *Unified Modeling Language (UML) Specification*, Version 2.5.1, 2017.
3. Gamma, E., Helm, R., Johnson, R., Vlissides, J. *Design Patterns: Elements of Reusable Object-Oriented Software*. Addison-Wesley, 1994 (Strategy pattern).
4. Fowler, M. *Patterns of Enterprise Application Architecture*. Addison-Wesley, 2002 (Repository pattern).
5. Flask, SQLAlchemy, Flask-WTF, SQLite, pytest, and Bootstrap 5.3.3 documentation (MIT license vendored in `note_sharing/static/bootstrap.LICENSE`).
6. Software Engineering Semester Project Guidelines, pp. 1–4, and team repository history/traceability artifacts.

**AI assistance disclosure.** Earlier report drafts and initial UML models used Claude (Anthropic). Planning, core implementation, tests, diagram synchronization, and report updates used ChatGPT/Codex. The December 2 UI/UX design system, template modernization, DTO enrichment, additional regression tests (`test_ui_ux.py`), and markdown synchronization were assisted by Antigravity (Gemini). The post-redesign architecture review, repository refactor, FR3 clarification, two added tests, UML/SVG updates, and report version 2.12-13 were assisted by Claude (Anthropic). All outputs were reviewed, tested, and verified against the running codebase; the team takes full responsibility and should tailor this disclosure to university policy before submission.
