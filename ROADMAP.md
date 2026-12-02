# Phase plan through December 4, 2026

The workspace starts on November 30 with design documents. V3's November 28–30 milestones remain the comparison baseline. December 4 is the planning deadline supplied in the brief. Confirm academic submission and presentation details with the instructor. Dates below assume same-day approval and three available members.

## Approval and delivery gates

| Date | Phase and gate |
|---|---|
| Nov 30 | Phase 0. Review sources, scope, decisions, contracts, models and test plan. Record all three approvals, confirm the university domain and assign owners. |
| Nov 30 after approval | Phase 1. A coordinates the factory, auth fixture and config; B defines shared models/constraints and storage fixture; C sets up test client, seed command/data and shared template shell. Agree schema, routes and fixture interfaces before branching. Include local configuration example and Git ignores. Verify app startup, DB initialization, seed and isolated test fixture. |
| Dec 1 | Phase 2 / Increment 1. Build the vertical slices in parallel with fakes and integrate in dependency order. Gate on registration → login → upload → search → detail/view → download, owner deletion, validation and access checks. Run core suite and keep a known working revision. |
| Dec 2 | Phase 3 / Increment 2 only after core gate. Integrate rating independently. Merge report creation, threshold and moderation together only if transition, access and rollback tests pass. Freeze features by end of day. |
| Dec 3 | Run full tests for delivered scope, perform seeded search timing and three-volunteer upload trial if available, resolve demo blockers, capture actual evidence, update README and report, and rehearse. |
| Dec 4 | Verify submission package and deliver one report through the confirmed channel. Present in the confirmed slot with a real code walkthrough and observed results. |

## Vertical ownership

| Branch example | Increment 1 | Increment 2 | Parallel dependency |
|---|---|---|---|
| feature/auth | A owns registration, session, logout and roles across UI, routes, services, persistence and tests. | Rating, average display and rating tests. | Use user repo fake; publish actor and session fixture first. |
| feature/notes | B owns upload, storage, detail, file access and deletion across layers and tests. | Report form, creation, transaction and hide rule. | Use fake actor/storage; publish detail and file route ownership. |
| feature/discovery | C owns listing/search, empty state and shared layout across layers and tests. | Moderator queue, review UI/actions and authorization tests. | Use seeded/fake note summaries; link to B's detail route. B/C jointly define report and moderation transaction behavior. |

Recommended integration order is shared app/schema and fixtures, auth, note routes, then discovery and end-to-end test. Use one reviewer per change and coordinate shared schema edits with B and affected owners. Establish or locate the team's repository before branching. Compare actual dates, reasons for deviations, review IDs and test runs against V3's milestones in the final report.

## Risk and fallback

| Risk | Impact | Mitigation |
|---|---|---|
| Approval, domain or repo unavailable | Foundation or branch setup slips | Confirm early. Use injected demo/test domain after approval. Compress stretch work and preserve the core gate. |
| Auth, note details and discovery dependencies | Developers idle or routes conflict | Agree actor and summary contracts, assign detail to B, use fakes and review integration daily. |
| Upload/commit failure | Orphaned files or invalid rows | Validate first, test compensation and log cleanup failures. |
| Threshold race or unauthorized access | Inconsistent moderation or private data exposure | One serialized write boundary; authorize every access; test stale actions and direct URLs. |
| Deadline or unavailable volunteers | Partial product or missing evaluation | Prioritize core MVP, then gated Increment 2. Defer incomplete rating or the entire report/hide/review group and report each gap and unexecuted trial honestly. |

Minimum viable demo includes account creation, login/logout, valid upload, search/listing, detail/view/download and owner deletion, with tested role/session enforcement. Show moderator role setup if moderation is deferred, and record the missing moderator workflow. Any necessary change to registered scope goes to the instructor. Keep the last day for defects and evidence. A suggested presentation split is A on requirements/process, B on UML/architecture and the upload code, C on the live workflow and evaluation, 10–12 minutes each with questions if time permits.
