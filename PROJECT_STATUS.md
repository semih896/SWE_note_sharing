# Project status — December 2, 2026

## UI/UX redesign & verification (December 2, 2026)

- Implemented a 60-30-10 dark-default / light-mode design system (`note_sharing/static/css/app.css`) with CSS custom properties, `localStorage` persistence, `Plus Jakarta Sans` + `JetBrains Mono` typography, custom SVG brand mark, and zero-dependency vanilla JS interactions (`note_sharing/static/js/app.js`).
- Revamped all 10 Jinja templates (`base.html`, `index.html`, `account.html`, `list.html`, `upload.html`, `detail.html`, `my_notes.html`, `moderation.html`, `hidden_note.html`, `error.html`) while preserving the 3-layer monolith, SQLite schema, CSRF protection, and all FR1–FR8 / BR1–BR8 / NFR1–NFR4 rules:
  - Interactive landing hub (`/`) with working hero search, live visible-note/course/contributor stats (safe fallback before `init-db`), 3-step visual workflow, and featured visible notes.
  - Card-based discovery (`/notes`) with monospace course badges, PDF/JPG/PNG type badges, ratings, file sizes, uploader labels, one-click course filter chips, and `/` keyboard shortcut.
  - Drag-and-drop upload (`/notes/new`) with instant client-side type/10 MB pre-validation and file/image preview alongside server-side signature validation and atomic rollback.
  - Note detail (`/notes/<id>`) with inline `<img>` / `<iframe>` previews, interactive 5-star hover rating (BR1 update + BR2 owner notice), and modal-based reporting with `409 Conflict` / success toast notifications via progressive-enhancement JSON responses (`X-Requested-With: fetch`) while preserving standard `303`/`400`/`403`/`404`/`409` HTML form behavior.
  - Aligned My Notes, Moderator Queue (with BR3 `3+` threshold warning badge), Hidden Metadata Inspection (no download link), Account, and Error pages.
- Enriched view DTOs (`NoteSummary`, `OwnedNote`, `NoteDetail`, `LandingOverview`) in `contracts.py`, added batch metadata loading (zero N+1 queries) and `list_visible_courses` / `landing_overview` in `notes.py`, and added `LocalFileStorage.size` in `storage.py`.
- Added `wsgi.py` (with `dotenv.load_dotenv`) and Python 3.10 `StrEnum` compatibility fallback in `note_sharing/models.py` for live PythonAnywhere deployment (`https://semihvrl.pythonanywhere.com`, GitHub repo `https://github.com/semih896/SWE_note_sharing`).
- Added 9 new automated tests in `tests/test_ui_ux.py` covering landing stats + BR6 exclusion, course chips/metadata, inline PDF/PNG previews + BR2 notice, AJAX rating/duplicate-report `409` JSON handling, T16 DB-commit + cleanup-failure logging, pure fake-repository unit tests for `Ratings` and `Reports`, full Increment 1 CSRF matrix (`/register`, `/login`, `/logout`, `/notes/new`), and T21 mid-stream partial-write cleanup.
- **Verification run (December 2, 2026):** Windows, Python 3.12.0, Flask 3.1.3, SQLAlchemy 2.1.9, Flask-WTF 1.3.0, pytest 9.2.0.
  - `.\.venv\Scripts\python.exe -m pytest -v -s` → **40 passed in 12.46 s** (31 core/increment regression tests + 9 unit/CSRF/fault/UI tests).
  - December 2, 2026, Windows, Python 3.14.3: FR3 clarified (course content requires sign-in; visitors see only landing counts/summaries) and `test_visitor_sees_summaries_but_not_course_content` added → `pytest -q` **41 passed in 48.43 s**.
  - December 2, 2026, 14:36: use case and class diagrams re-laid out for legibility (no crossing lines, no overlapping multiplicities; content unchanged), report text inconsistencies fixed, and the final PDF rebuilt in the original report style as `output/pdf/Note_Sharing_Final_Report_2.12-14.36.pdf` (18 pages). Earlier PDFs (`Note_Sharing_Final_Report.pdf`, `_2.12-13`, `_2.12-14`) are kept in `output/pdf/` as an archive. Details: `docs/CLAUDE_DEGISIKLIKLERI.md`.
  - NFR1 / T18 search timing across 10 requests on 100 seeded notes: `0.0363, 0.0233, 0.0253, 0.0249, 0.0260, 0.0278, 0.0302, 0.0258, 0.0295, 0.0293` s (**max 0.0363 s**, well below 2.0 s).
- **Remaining before December 4 submission:** Enter verified member names, student IDs, real individual contributions, and instructor name in `docs/FINAL_REPORT.md`; attach 2–3 live screenshots from `https://semihvrl.pythonanywhere.com`; optionally complete the 3-volunteer timed upload trial (NFR4 / T19) or keep it marked Not run; regenerate `output/pdf/Note_Sharing_Final_Report.pdf` from updated `docs/FINAL_REPORT.md`; push final report/test updates to GitHub and pull/reload on PythonAnywhere; run the 3-presenter live rehearsal.

## Prior status — November 30, 2026

### My notes

Added the signed-in **My notes** view at `/notes/mine`. The list is scoped to the session actor and includes visible uploads and limited metadata for hidden uploads. Its removal form reuses the authorized removal service and returns to the list. Regression run `python -m pytest -q` returned **31 passed in 22.45 s**, including ownership isolation, hidden download denial, CSRF and list updates after removal.

## Submission preparation

- Built five diagrams from the current PlantUML sources and verified five SVGs in `docs/uml/rendered/`. Added an editable report in `docs/FINAL_REPORT.md` and a nine-page PDF with the diagrams in `output/pdf/`.
- Re-ran the full suite against `73eee80`. **30 passed in 21.62 s**. Maximum of ten search requests over 100 seeded notes was 0.0194 s.
- A separate headless Chrome rehearsal passed rating update, third-report hiding, denied hidden download, moderator inspection, dismissal and terminal removal. Used disposable local data. Added a 37-minute team rehearsal plan in `docs/SUNUM_PROVASI.md`.
- The team deferred the timed volunteer trial. Instructor logistics, verified member identities and contributions, and a live rehearsal with the three presenters are pending. The submission package is local.

## Phase 3 — Increment 2 integrated and verified

- The clean Increment 1 baseline was committed locally as `0cb9381`. The initial commit uses a command-scoped Codex identity because the repo had no configured author. Increment 2 is packaged in a separate commit for publication to the team repository.
- Added rating upsert and average display, lifetime report uniqueness and self-action checks, hiding at three distinct open reports, and a moderator queue and hidden metadata view. Acceptance, dismissal and direct removal share serialized SQLite write transactions. Current schema is compatible with the Increment 1 baseline.
- Ran `python -m pytest -q -s` on the same Windows/Python environment as Increment 1. Result **30 passed in 21.26 s**. This includes 24 foundation/core regression cases and six Increment 2 scenarios covering rules, authorization, state transitions, CSRF, concurrent report requests and atomic rollback. The maximum of 10 search requests over 100 seeded notes was 0.0052 s. Increment 1 Chrome evidence is recorded below. Increment 2 was exercised through the Flask test client and database tests.
- Synchronized the nine editable UML sources with the agreed workflow and architecture. Renderer output and updated final-report figures are pending. The original report PDF remains the design baseline. The team still needs the three-volunteer timed upload trial, final report evidence, instructor logistics and live rehearsal.

## Phase 2 — Increment 1 integrated and verified

- Workstream A covers registration, exact-domain validation, password hashing, login/logout and session-based actor resolution. Workstream B covers validated upload, metadata, authorized view/download and logical removal with transactional open-report closure. Workstream C covers listing, title/course search, the empty state and shared Bootstrap navigation. These labels describe feature ownership in the plan. Record team members' actual contributions in the final report.
- The layered monolith uses Flask blueprints, services, SQLAlchemy adapters and private storage. Shared models and SQLite schema stayed compatible with Phase 1. Search case folding runs in SQLite through a Python Unicode function. Bootstrap CSS and its MIT license are vendored for offline use.
- Windows, AMD Ryzen 9 9950X3D, Python 3.12, Flask 3.1.3, SQLAlchemy 2.1.9, pytest 9.2.0. Working tree run, no commit ID. `python -m pytest -q -s` returned **24 passed in 17.79 s**. Ten searches over 100 seeded notes returned every expected match. Observed times in seconds were 0.0050, 0.0022, 0.0021, 0.0021, 0.0026, 0.0021, 0.0021, 0.0021, 0.0021 and 0.0022.
- A headless Chrome run against a disposable local Flask server passed registration, login, PNG upload, course search, details, inline image view, byte-for-byte download, removal and logout. The initial sandboxed browser attempt could not reach localhost. The approved retry passed.
- The three-volunteer timed upload trial and final UML source/figure synchronization remain pending. Ratings and the report/hide/review group are planned for Phase 3. No new commit, push or merge. Retain the Increment 1 suite as the regression baseline.

## Phase 1 — shared foundation complete

The team authorized Phase 1, confirmed `mail2.gantep.edu.tr` and requested a local repository. Git is initialized. The initial branch is `master` because the workspace denied updating `.git/HEAD` during the rename attempt. GitHub setup is with the team. No remote, push or commit was made during Phase 1.

- Added the Flask factory, a Jinja base and home page, database initialization and opt-in demo seed commands, SQLite constraints and a shared transaction boundary, and a private local storage adapter under `note_sharing/`.
- Added service and repository protocols, actor/session helpers, CSRF configuration, and pytest fixtures with isolated SQLite and upload paths. The implementation uses Python snake_case names for the logical contracts. Credentials and live data are supplied locally.
- Added `README.md`, `.env.example`, `.gitignore` and `requirements.txt`. The developer runtime required installing dependencies into an ignored local target because its virtual environment bootstrap failed. The README uses a regular Python installation with venv.
- Verified November 30, 2026, in the local working tree on Windows with Python 3.12, Flask 3.1.3, SQLAlchemy 2.1.9 and pytest 9.2.0. Flask route listing and `init-db` succeeded. `python -m pytest -q` returned **6 passed**. Cases covered home/DB startup, opt-in repeatable seeding with hash verification and private file denial, FK enforcement, storage keys, session role resolution and missing-token CSRF rejection. The seed PNG passed Pillow verification. Git ignore checks passed for the env file, database, uploads and dependencies.
- Increment 1 and 2 acceptance cases in TRACEABILITY.md remain unexecuted. Product routes, Bootstrap styling, upload content validation, ORM repository adapters, and rating/report/moderation behavior are pending. Academic logistics still need instructor confirmation. Next task is Phase 2 core feature slices.

## Phase 0 baseline

Phase 0 review and planning are complete. The requester confirmed approval on behalf of all three team members. Workspace inspection found two PDFs and nine UML sources, with no application, tests, README, or Git repository metadata. Git status returned “not a git repository.” No application code or UML sources were changed. The six root planning files constitute this delivery.

Read all 13 V3 pages and all four guideline pages. Inspected the five embedded diagrams and every editable source. The four required UML and the separate architecture diagram exist and cover the intended workflows. Review was semantic and visual against the report figures. No PlantUML/Graphviz render or syntax check was run on the source files.

## UML review and proposed corrections

| Sources | Reviewed coverage and finding | Proposed resolution |
|---|---|---|
| usecase.puml, usecase.dot | Covers FR1–8, actor specialization, upload validation, threshold extension and review alternatives. Student specialization makes registration appear inherited. Hidden inspection and protected preconditions are implicit. | Treat registration as a visitor action resulting in STUDENT. Annotate authentication, moderator-only inspection and removal. Keep HIDDEN as conditional behavior of reporting. |
| activity.puml, activity.dot | Covers authentication/validation, private write, DB commit and retry. DOT omits optional description wording. PlantUML lacks cleanup-failure logging and uses a generic error. | Mark description optional in both and show storage failure, rollback, cleanup logging and safe error outcomes consistently. |
| class.puml, class.dot | Multiplicities, note/report states and lifetime relationships agree. PlantUML omits nullability and some constraints. Report has no review ID. Neither shows the proposed trusted media type. | Add Report ID and Note content type if approved. Align nullability, uniqueness, score bounds and FK constraints with the contract. |
| sequence.puml | Models authenticated report submission at service boundary, insertion/count, hide and rollback. PDF figure compresses failure handling. Route success is ambiguous between 201 and redirect. Current sequence lacks explicit visible-state guard and serialized start. | Document auth/CSRF check, VISIBLE and non-owner guard, serialized write before reads, DB conflict and a single 303 form convention. Refresh PDF figure after revision. |
| architecture.puml, architecture.dot | Browser → presentation → services → repositories/storage, with SQLite and private uploads. Search destination is implicit in the generic PlantUML layer view. | Document Search → NoteService and service-owned transaction. Keep Repository and FileStorage Strategy for test isolation, accepting small interface upkeep and serialized SQLite writes. |

The team approved the proposed corrections. Sync affected model variants and report figures before implementing dependent features and check final legibility, captions and agreement. Preserve the original report for baseline comparison.

## Approval log

November 30, 2026 — The requester confirmed in chat that approval represents all three team members and covers the Phase 0 plan and D1–D6 below. Approval covers the proposed resolutions. The domain, repository location and academic logistics still need confirmation.

| ID | Issue | Approved resolution / owner |
|---|---|---|
| D1 | Alternate report name in brief, no Git metadata here, and V3 dates preceding this review | Use the workspace copy named Note_Sharing_Report_V3.pdf as the revised baseline unless the team supplies a different draft. Locate the team's repository or confirm a new local repo. Use revised ROADMAP dates. All members. |
| D2 | Unknown domain and unconfirmed academic logistics, registration and scope approval | A confirms exact domain and administrative provisioning. Team checks registration, scope, date, channel and presentation slot with instructor. Use Dec 4 for planning. |
| D3 | BR3 says close other reports but omits status and direct removal semantics | Selected report ACCEPTED, other OPEN reports DISMISSED as administrative closure on acceptance/direct removal, earlier decisions retained, removal terminal. B/C. |
| D4 | BR6 permits hidden moderator inspection but does not specify file access or hidden owner deletion | Allow moderator-only hidden metadata in review. Ordinary view/download stays VISIBLE-only for everyone. Permit owners to remove their own hidden notes by ID without granting file or detail access, consistent with FR8/BR4. Confirm whether review needs moderator-only file inspection before implementing moderation. B/C. |
| D5 | Baseline lacks field limits, specific HTTP behavior, search ordering and precise priority when both availability and duplicate checks apply | Approve defaults in CONTRACTS.md including 303 redirects, validation limits, literal matching and availability-first behavior. A/B/C. |
| D6 | Report asks for tests and evidence despite absent implementation and possible time pressure | Approve traceability and fallback. Keep moderation/report/auto-hide together. Confirm evaluator and volunteers for timed trials and disclose incomplete features. All members. |

## Verification and next gate

Phase 0 performed PDF extraction, embedded-diagram inspection, source inventory and traceability review. All planned application cases are Not run. The team approval gate is complete. The next planned task is the Phase 1 shared foundation, followed by startup, database initialization, seed and fixture smoke checks.
