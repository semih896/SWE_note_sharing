# Requirements and verification

Model abbreviations refer to sources in `docs/uml/`. UC is usecase, ACT is upload activity, CLS is class, SEQ is the reporting sequence, and ARCH is architecture. Component names track the shared design. See the execution record below for actual results.

| Requirement or rule | Model | Component | Tests |
|---|---|---|---|
| FR1, BR8, SEC3 | UC, CLS, ARCH | Auth routes/service, user repo | T01, T11, T17, T20, T22 |
| FR2, NFR3 | ACT, ARCH | Upload route, NoteService, note repo, FileStorage | T01–05, T16, T21, T31 |
| FR3, FR4, BR6 | UC, CLS, ARCH | Search and detail/file routes, NoteService and note repo | T01, T06, T09, T15, T17, T23, T29 |
| FR5, BR1, BR2 | UC, CLS | RatingService and rating repo | T07–08, T24 |
| FR6, BR3, BR5 | UC, CLS, SEQ | ReportService and report/note repos | T09–10, T25, T30 |
| FR7, BR3–4 | UC, CLS, SEQ (creation only) | Moderator routes and report/review transaction | T12–14, T26–27, T30, T32 |
| FR8, BR4, BR7 | UC, CLS | Removal route and NoteService | T14–15, T27, T32 |
| NFR1, NFR2, NFR4 | ARCH | Search, auth/authorization, upload UI | T18; T14, T17, T22–23; T19 |
| SEC1, SEC2 | ARCH, ACT, SEQ | Form/ORM boundaries, storage and configuration | T03–05, T16–17, T21, T23, T28, T31, T33 |

## Planned cases and acceptance oracles

| ID / level | Input or condition | Expected outcome |
|---|---|---|
| T01 system | Register, log in, upload valid PDF, find and open note, download | Correct metadata and matching PDF bytes |
| T02 integration | File is 10,000,001 bytes | Reject without record or stored file |
| T03 integration | Valid file is exactly 10,000,000 bytes | Accept with intact payload |
| T04 integration | Unsupported extension and renamed executable fixture without PDF signature | Reject each; no write |
| T05 integration | Omit title, course and file individually; omit description separately | Required fields rejected, optional description accepted |
| T06 integration | Two visible matches, one unrelated and one hidden; search by mixed-case title and course code | Exactly visible matching results |
| T07 unit | Same eligible user rates 3 then 5 | One row with 5 and revised mean |
| T08 unit | Self-rating and scores 0, 6 and fractional | Reject separately without rating/mean changes |
| T09 integration | First, second and third distinct open reports | Note visible after two, hidden after three; absent from student search, detail and file access |
| T10 integration | Self-report, whitespace reason and repeated report after dismissal on visible note | Reject without duplicate or invalid row |
| T11 integration | Wrong password and same email registered with a case variant | No session for failed login; one account only |
| T12 integration | Moderator accepts one of three open reports | Note REMOVED, selected ACCEPTED and remaining OPEN closed per approved contract |
| T13 integration | Dismiss selected report and reduce three OPEN to two | Selected DISMISSED and note VISIBLE |
| T14 integration | Non-owner removes note and student requests moderator list/action | Forbidden with no changes |
| T15 integration | Owner removes own note | REMOVED; related rows retained and file access denied |
| T16 integration | Database commit fails after file persisted; cleanup also fails in a separate case | No note, cleanup attempted, safe failure logged if cleanup fails |
| T17 integration | Inspect password persistence and request hidden detail directly as student | Hash only; hidden detail denied |
| T18 performance | Ten searches over 100 seeds on stated hardware | Maximum <2 seconds and all timings recorded |
| T19 acceptance | Three new volunteers each make first upload | Each takes ≤3 minutes; each time recorded |
| T20 integration | Unapproved or lookalike domain; valid domain with role tampering | Wrong domain rejected; successful account is STUDENT |
| T21 integration | Storage fails during write | No note and no partial file |
| T22 integration | Log in, POST logout, replay protected page with resulting session | Access requires authentication again |
| T23 integration | Request direct view/download as anonymous or student for hidden/removed note; moderator requests removed file | Authentication required or access denied as applicable; no bytes returned |
| T24 integration | Ratings from distinct users and attempt to rate hidden/removed note | Mean shown correctly; unavailable-note mutation rejected |
| T25 integration | Concurrent duplicate reporter and race between distinct reporters near threshold | Unique pair; eligible committed transactions produce consistent count/status or safe conflict/unavailable outcome |
| T26 integration | Seed four OPEN on hidden note, then dismiss one | Count three keeps HIDDEN; seed is a defensive fixture because visible-only reporting normally stops at three |
| T27 integration | Attempt stale review and dismissal after removal | No status change and no restoration |
| T28 integration | Submit each state-changing form with missing or invalid CSRF token | Reject with no state mutations |
| T29 integration | No search matches; moderator opens hidden review detail | Empty state shown; moderator access follows approved inspection limits |
| T30 integration | Force report creation or moderation commit failure | Rollback report and note changes together |
| T31 integration | Valid JPG/PNG, conflicting signature/extension, identical hostile supplied filenames | Valid images accepted; mismatches rejected; keys confined and unique |
| T32 integration | Moderator removes another user's note; owner requests removal of own hidden note | Terminal state, retained history and open-report disposition per approved contract |
| T33 review | Inspect application config, routes and repository queries | Required secrets injected, upload directory private, input validated, queries parameterized |

Log date, commit, environment, case input, expected, actual, Pass/Fail/Not run, and defect reference. T01–06, T11, core cases of T14–18 and T20–23, core routes in T28, search in T29 and T31/T33 support the first increment. Execute moderation-dependent portions after Increment 2 or explicitly mark them unexecuted. Use temporary SQLite and file storage in integration tests, separate connections for concurrency, and a browser for acceptance. Preserve failed runs in the evidence log when rerunning fixes.

## Increment 1 execution record

November 30, 2026. Windows working tree and temporary SQLite/upload directories. See PROJECT_STATUS.md for runtime, command, browser run and timing samples.

| Cases | Status | Observed result |
|---|---|---|
| T01 | Pass | Flask client completed the PDF flow with matching bytes. Chrome completed the analogous PNG flow and verified actual image viewing and download. |
| T02–T05, T31 | Pass | Exact byte limit accepted. Oversize, renamed executable, unsupported format and missing required fields rejected. Optional description omitted successfully. PNG and JPEG signatures accepted and filenames mapped to private keys. |
| T06, T29 | Pass for core search | Visible matches returned for title and course. Hidden/unrelated notes were excluded. Literal wildcard and empty-state behavior verified. Moderator inspection remains Not run. |
| T11, T17, T20, T22 | Pass | Normalized duplicate rejected, incorrect password left session unauthenticated, hashed password stored, hidden detail denied, wrong domain rejected, submitted moderator role ignored and logout ended access. |
| T14, T15, T23, T32 | Pass for covered paths | Non-owner removal forbidden, direct hidden and removed file routes denied to students, anonymous file access redirected, and owner removal retained files. Hidden owner removal kept report history and closed the open report. Moderator queue access and moderator-only paths remain Not run. |
| T16, T21 | Pass for covered failures | Database commit failure rolled back and removed the file. Simulated storage write failure returned a safe error with no note. Forced cleanup failure and actual partial-write injection remain Not run. |
| T18 | Pass | Maximum observed request time 0.0050 s with 100 seeded notes and 10 requests. |
| T28 | Pass for covered forms | Missing token on removal and a generic POST rejected. Full per-route invalid-token matrix remains Not run. |
| T33 | Pass for Increment 1 review | Configuration requires injected secret, file root is private by default, services validate form input, and repositories use SQLAlchemy expressions. |
| T07–T10, T12–T13, T19, T24–T27, T30 | Not run | Increment 2 features or volunteer trial pending. |

## Increment 2 execution record

November 30, 2026. Working tree based on `0cb9381`. Full suite ran with temporary SQLite and private storage. See PROJECT_STATUS.md for command and environment.

| Cases | Status | Observed result |
|---|---|---|
| T07–T08, T24 | Pass | Resubmitting 3 then 5 left one row for that student. A second student's score of 2 produced 3.5. Self-ratings, out-of-range/fractional scores and writes to hidden or removed notes were rejected. |
| T09–T10 | Pass | First two open reports preserved visibility. Third hid the note and denied ordinary search/detail/file access. Self-report, blank reason and repeated report after dismissal were rejected. |
| T12–T14, T23, T27, T29, T32 | Pass | Acceptance removed the note and closed other reports. Dismissal from three to two reopened visibility. Students could not access moderator routes. Moderators could inspect hidden metadata but received 404 on ordinary hidden/removed file routes. Stale decisions could not restore removed notes. Direct moderator removal closed the remaining reports. |
| T25–T26 | Pass | Concurrent duplicate got one commit and one conflict. Concurrent threshold submissions got one commit and one unavailable response. Dismissing one of four seeded open reports left three and kept the note hidden. |
| T28 | Pass for Increment 2 mutations | Missing and invalid tokens on rating, reporting and review were rejected with no state changes. |
| T30 | Pass | Injected commit failures during report creation and moderator acceptance left both note and report state unchanged. |
| T18 | Pass | Repeat regression timing peaked at 0.0052 s across 10 requests. |
| T19 | Not run | Three-volunteer timed upload trial pending. |

## UI/UX & verification update (December 2, 2026)

December 2, 2026. Windows, Python 3.12.0, Flask 3.1.3, SQLAlchemy 2.1.9, pytest 9.2.0 (`.\.venv\Scripts\python.exe -m pytest -v -s`) and PythonAnywhere Linux Python 3.10 (`python -m pytest -q`). Full suite expanded from 31 to **40 passing automated tests** covering unit (in-memory fake repositories), integration, system, concurrency, CSRF, fault injection, and performance. The FR3 visitor-boundary test (`test_visitor_sees_summaries_but_not_course_content`) brings the suite to **41 passed** (Windows, Python 3.14.3, 48.43 s).

| Cases | Status | Observed result |
|---|---|---|
| T01–T15, T17, T20–T33 (regression) | Pass | All 31 prior foundation, Increment 1, My Notes, and Increment 2 cases passed after the 60-30-10 UI/UX redesign, DTO enrichment, and Python 3.10 `StrEnum` compatibility fallback. |
| T07–T10 (pure unit level) | Pass | Added `test_rating_service_unit_with_fake_repositories` and `test_report_service_unit_with_fake_repositories` in `tests/test_ui_ux.py`, verifying BR1–BR3 and BR5 directly against in-memory fakes without HTTP or SQLite. |
| T16 & T21 (complete fault cleanup) | Pass | Added `test_database_commit_and_cleanup_failure_logs_safely` (safe `500` + error log on failed cleanup) and `test_local_storage_cleans_partial_file_on_midstream_error` (zero partial files left in `uploads/` on mid-stream I/O error). |
| T28 (full Increment 1 & 2 CSRF matrix) | Pass | Added `test_increment_one_routes_reject_missing_and_invalid_csrf` covering `/register`, `/login`, `/logout`, and `/notes/new` alongside existing Increment 2 and `/remove` CSRF tests. |
| T18 (NFR1 repeat) | Pass | Ten searches over 100 seeded notes with batch-enriched card metadata peaked at **0.0363 s** (range `0.0233–0.0363 s`), well under the 2.0 s threshold. |
| UI/UX additions (`tests/test_ui_ux.py`) | Pass | Verified landing overview live stats and BR6 hidden-note exclusion, `/notes` course filter chips and card metadata, inline `<img>`/`<iframe>` detail previews with BR2 owner notice, and progressive-enhancement `X-Requested-With: fetch` rating upsert (`200`) and duplicate report (`409 Conflict`) JSON responses. |
| T19 (NFR4) | Not run | Three-volunteer timed first-upload trial remains pending for the team prior to submission. |
