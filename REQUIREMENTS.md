# Requirements

Source authority is the instructor guidelines (G), pp. 1–4, for academic deliverables and the revised working draft at `docs/Note_Sharing_Report_V3.pdf` (V3), pp. 1–13, for proposed product scope. The alternate filename `Note_Sharing_Revised_Report_V3.pdf` is absent. The supplied Phase 0 brief adds explicit security, test and approval requirements.

## Scope and stakeholders

Students share and discover notes they have permission to distribute. Moderators review reports. The administrator provisions moderators and handles deployment/backup. Instructors are indirect beneficiaries. V3 derives requirements from assumptions and scenarios. Record interviews or observations only if conducted. Target one university and private local storage. Ownership verification, SSO, mobile apps, editing, comments, payments, notifications and cloud storage are outside scope.

## Functional requirements

| ID | Increment | Acceptance criteria |
|---|---|---|
| FR1 | 1 | Register a unique normalized email from the configured university domain, hash password, log in with correct credentials, and end the session on logout. Provision moderators administratively. |
| FR2 | 1 | Signed-in user submits required title, course code and file, plus optional description. Valid upload becomes visible and searchable. Validation or storage failure creates no row. Failed database save rolls back and triggers file cleanup. |
| FR3 | 1 | Signed-in user lists/searches visible notes by course code or title, case-insensitively. Empty matches have a clear UI state. Course content (description, preview, file, search results) requires sign-in; visitors may see only aggregate counts and summaries of recent visible notes (title, course code, file type, rating, date) on the landing page. |
| FR4 | 1 | Signed-in user sees metadata and can view/download visible content through authorized routes. |
| FR5 | 2 | Eligible user rates a visible note with an integer 1–5 and sees the computed average. |
| FR6 | 2 | Eligible user can report a visible note with a nonblank reason. |
| FR7 | 2 | Moderator lists open reports with reasons and counts, accepts or dismisses an open report, and can logically remove notes. |
| FR8 | 1 | Owner removes their own note logically. It becomes inaccessible and related records are retained. |

## Business rules (V3 pp. 2–3)

| ID | Rule |
|---|---|
| BR1 | One rating per user/note. A subsequent rating replaces the score. |
| BR2 | Owners cannot rate their notes. |
| BR3 | Three distinct open reports hide a visible note. Dismissal closes the selected report and recomputes visibility. Acceptance sets REMOVED and closes remaining open reports. |
| BR4 | Only owner or moderator can remove a note. |
| BR5 | One report per user/note for its lifetime. Owners cannot report their notes. |
| BR6 | Student search, detail and download exclude HIDDEN and REMOVED. Moderator may inspect HIDDEN notes. |
| BR7 | REMOVED is terminal and access to the file is denied. Metadata, related records and private files remain. Physical cleanup is deferred. |
| BR8 | Public registration always grants STUDENT. Moderator role is assigned administratively. |

## Quality and constraints

| ID | Requirement |
|---|---|
| NFR1 | Maximum search response time <2 seconds across 10 requests with 100 seeded notes. Record hardware, data and timings. |
| NFR2 | Store password hashes only and enforce authorization server-side. |
| NFR3 | Accept only PDF/JPG/PNG with matching content signature and file size ≤10,000,000 bytes. |
| NFR4 | Each of three new volunteers completes their first upload within three minutes in a timed trial. |
| SEC1 | Validate all user input server-side and protect state-changing forms with CSRF. Use ORM or parameterized queries. |
| SEC2 | Use opaque collision-safe keys and private storage. Reject unsafe paths, never commit secrets, and keep hidden/removed file access under BR6–7. |
| SEC3 | Match the exact configured university domain. This checks address eligibility only. Reject or ignore role input as specified in the approved contract. |

## Academic deliverables (G pp. 1–4)

Three-member team and topic registered with the instructor in person by Week 4. Verify registration, approved scope, submission channel, final deadline and presentation schedule with the instructor. No mandatory intermediate submission after Week 4. Project is 20% of the course grade, with 85 shared and 15 individual rubric points.

Submit one group report with nine numbered sections covering (1) problem, objectives and scope, (2) stakeholders, derivation, measurable requirements and one or two stories with criteria and exceptions, (3) methodology rationale, responsibilities, original versus actual milestones and at least three risks with mitigation, (4) four legible UML diagrams with two or three explanatory sentences each, (5) architecture, quality trade-off and one or two justified patterns, (6) implementation evidence and collaboration, (7) evaluation and at least six normal, negative and boundary or rule cases with expected and actual outcomes, (8) two quality attributes, future-change impact on requirements/components/data/tests and a limitation, and (9) outcomes, gaps, lessons, individual contributions, citations and applicable AI disclosure. Show real code at the presentation instead of including source listings in the report. Plan for 30–40 minutes with at least 10 minutes of substantive material per member. Demonstrate a complete workflow where available and explain partial results using actual evidence.
