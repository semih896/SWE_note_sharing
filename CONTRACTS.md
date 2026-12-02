# Shared contracts

The team approved these contracts in Phase 0 and synchronized them with the delivered Increments 1–2 and UI/UX layer (December 2, 2026). Names are logical signatures with Python implementations using `snake_case`. Services accept typed inputs and return view DTOs without password hashes or storage keys. Route adapters handle sessions, CSRF, parsing, and templates. Repositories share the service operation's SQLAlchemy session and transaction.

## Entities and storage

| Entity | Fields and constraints |
|---|---|
| User | Integer PK, unique normalized email, required password hash, `STUDENT` or `MODERATOR`. |
| Note | Integer PK, required owner FK, nonblank title and normalized course code, nullable description, unique opaque file key, trusted content type, creation timestamp, `VISIBLE`/`HIDDEN`/`REMOVED`. New notes start `VISIBLE`. |
| Rating | User/note FKs with unique pair, integer score with range constraint 1–5. |
| Report | Integer PK for review, user/note FKs with lifetime unique pair, nonblank reason, `OPEN`/`ACCEPTED`/`DISMISSED`. New reports start `OPEN`. |

Enable foreign keys (`PRAGMA foreign_keys = ON`) and constrain persisted role and status values. Use stable note and report IDs. Retain related data on logical removal. Display DTOs (`NoteSummary`, `OwnedNote`, `NoteDetail`, `LandingOverview`) exclude account secrets and storage keys, and expose safe presentation fields (`content_type`, optional `file_size` computed via storage, `owner_label` derived from the email local part, rating `average`/`rating_count`, and per-actor `user_rating`/`has_reported` on detail views). Use generated download names based on the ID and trusted file type.

## Services

| Owner | Interface | Behavior |
|---|---|---|
| A | `AuthService.register(email, password)`, `login(email, password)` → `Actor` | Normalize trimmed email to lowercase; exact domain allowlist, password unchanged during hashing and checks, generic invalid credentials error (`401`). Ignore submitted role. Only login establishes the session. |
| A | `AuthService.current_actor(session_user_id)` → `Actor \| None` | Actor contains user ID and database role. Reloaded on every request (`before_app_request`). Route clears old state on login and clears session on logout. |
| B | `NoteService.upload(actor, title, course_code, description, filename, file)` → `NoteSummary` | Trim metadata, uppercase course code, treat blank description as absent. Validate extension, magic-byte signature, and exact 10,000,000 byte limit; persist note only after file write and attempt cleanup on DB failure. |
| B | `NoteService.get_visible(actor, note_id)`, `download(actor, note_id)` → `NoteDetail` or `NoteFile` | Require an authenticated actor and a `VISIBLE` note; `get_visible` returns enriched metadata (`content_type`, `file_size`, `owner_label`, `average`, `rating_count`, `user_rating`, `has_reported`), and `download` opens through private storage. |
| B | `NoteService.list_owned(actor)` → `list[OwnedNote]`; `remove(actor, note_id)` → `None` | `list_owned` lists the actor's active (`VISIBLE`/`HIDDEN`) uploads. `remove` authorizes owner or moderator by object and applies terminal `REMOVED` policy + open-report closure. |
| C | `NoteService.search_visible(actor, query)` → `list[NoteSummary]`; `list_visible_courses(actor)` → `list[str]`; `landing_overview(limit)` → `LandingOverview` | Authenticated search uses trimmed literal substring matching on title or course code, case-insensitively (`unicode_casefold`), batch-enriching owner labels and rating stats without N+1 queries. Blank query lists all visible notes newest-first (ID tie-break). `landing_overview` supplies aggregate counts and recent `VISIBLE` summaries for `/` with safe fallback before `init-db`. |
| A | `RatingService.rate(actor, note_id, score)` → `float` | Require `VISIBLE` note and non-owner, upsert score by `(user_id, note_id)`, calculate mean from persisted scores. Detail displays unrated state when empty. |
| B/C | `ReportService.create_report(actor, note_id, reason)` → `int` | Require `VISIBLE` note, non-owner, and nonblank trimmed reason; create one lifetime report, count `OPEN`, and set `HIDDEN` at threshold (`>= 3`) in one serialized write transaction. |
| C/B | `ReportService.list_open(actor)` → `list[ReportSummary]`; `inspect_hidden(actor, note_id)` → `NoteDetail`; `review(actor, report_id, decision)` → `NoteStatus` | Moderator only. Hidden inspection exposes metadata only (no file download). Decisions `accept`/`dismiss` require an `OPEN` report on a non-removed note and distinguish stale review (`409`) from validation error (`400`). |

Actor role governs privileges and self-action checks apply to both roles. Role assignment uses dev seed (`seed-demo`) for local demos and an administrative process for deployment. Enforced validation limits: password 8–128 chars, title 1–200, course code 1–32, description ≤ 2,000, reason 1–500, query ≤ 200, email ≤ 254 with nonempty local part and single `@`.

## Interfaces and consistency

- Services never issue SQL; only repositories do. User repository finds by ID or normalized email, inserts users, and batch-loads emails for owner labels (`find_emails_by_ids`). Note repository finds by ID, saves, searches visible notes, lists owned active notes, updates status, and supplies display reads (`list_visible_courses`, `visible_stats`, `list_recent_visible`). Rating repository upserts, calculates average, returns per-note average/count (`summary`, `summaries`) and one actor's score (`find_user_score`). Report repository finds by ID or lifetime pair, reports whether an actor already reported a note (`has_report`), inserts, lists/counts open reports, updates one status, and closes remaining open reports. Repository methods never commit. Shared transactions commit or roll back once.
- Serialize write operations that read eligibility and change ratings, reports, or note status before reading current state, using SQLite `BEGIN IMMEDIATE` with bounded busy timeout (`timeout=3`). Flush the new report before counting. Use database uniqueness to resolve duplicate writes and return `409 Conflict` when appropriate. Keep file writes outside write transactions.
- `FileStorage.save(validated binary stream)` returns an opaque 32-hex key only after a complete write; `open(key)` returns a readable stream; `delete(key)` supports cleanup; `size(key)` (part of the `FileStorage` interface) safely returns byte size or `None` when absent. Private local adapter validates key format and path confinement, uses exclusive creation (`xb`), and removes partial writes. Rewind validated input before saving. Bound multipart requests (`MAX_CONTENT_LENGTH=11_000_000`) separately from the file byte limit (`10_000_000`). Roll back on metadata failure, attempt file deletion, and log any cleanup error with the key.
- State transitions: `VISIBLE` at `OPEN` count `>= 3` after report creation becomes `HIDDEN`. Dismissal changes the selected `OPEN` report to `DISMISSED`, then sets `HIDDEN` if count `>= 3`, otherwise `VISIBLE`. Acceptance sets selected report `ACCEPTED`, note `REMOVED`, and remaining `OPEN` reports `DISMISSED`. Direct removal sets note `REMOVED` and remaining `OPEN` reports `DISMISSED`. Preserve past decisions. `REMOVED` is terminal. New ratings and reports require `VISIBLE`.

## HTTP and fixtures

| Routes | Methods | Notes |
|---|---|---|
| `/` | GET | Interactive landing hub with live visible counts, hero search, and recent visible summaries (safe fallback before `init-db`). |
| `/register`, `/login` | GET, POST | Account creation (`STUDENT` only) and session sign-in (`303` to `/notes`). |
| `/logout` | POST | Clears session and redirects (`303` to `/login`). |
| `/notes`, `/notes/mine` | GET | Authenticated discovery/search with course chips, and signed-in owner's active uploads (`VISIBLE`/`HIDDEN`). |
| `/notes/new` | GET, POST | Validated upload form (drag-and-drop client pre-check + server validation/rollback). |
| `/notes/<id>`, `/notes/<id>/view`, `/notes/<id>/download` | GET | Authorized detail with inline preview (`<img>`/`<iframe>`), inline file stream, and attachment download (`private, no-store`, `nosniff`). |
| `/notes/<id>/remove` | POST | Owner or moderator terminal logical removal (`return_to=mine` returns to `/notes/mine`). |
| `/notes/<id>/ratings`, `/notes/<id>/reports` | POST | Standard form POST redirects `303` (or renders error `400`/`403`/`404`/`409`). When `X-Requested-With: fetch` is sent by browser JS, returns JSON with the same HTTP status code (`200`/`400`/`403`/`404`/`409`) for in-page star updates and toast notifications. |
| `/moderation/reports`, `/moderation/notes/<id>` | GET | Moderator-only open report queue and hidden note metadata inspection (no file download). |
| `/moderation/reports/<id>/review` | POST | Moderator decision (`accept` or `dismiss`), redirects `303` to queue. |

Apply CSRF protection (`Flask-WTF`) to all state-changing routes including registration, login, and logout. Successful standard form submissions redirect with `303`. Anonymous protected browser requests redirect to `/login`. Use `400` for invalid input/CSRF, `401` for invalid login credentials, `403` for authenticated forbidden actions, `404` for missing or unavailable content, `409` for duplicates/stale decisions, `413` at request envelope limit, and `500` with a safe message for storage or persistence failure. Duplicate report conflict applies on a visible note, with unavailable notes returning `404` first.
