# Note Sharing App contributor instructions

Phase 0 is documentation and design review. Begin Phase 1 only after the three-member team approves the plan and records decisions in PROJECT_STATUS.md. Follow the instructor guidelines for academic requirements and Report V3 for proposed product scope. Use REQUIREMENTS.md for numbered rules, CONTRACTS.md for shared interfaces, TRACEABILITY.md for coverage, and ROADMAP.md for gates.

Preserve the Incremental Model, Layered Monolith and Vertical Feature Slicing. Use Python 3, Flask, SQLAlchemy/SQLite, Jinja2/Bootstrap, Werkzeug hashing, pytest and Git. Routes handle HTTP and templates, services enforce authorization and business rules, and repositories and private file storage handle persistence. Use shared transactions, seeded fixtures and small fakes to let each member deliver their feature across layers.

Use feature branches and focused commits. Coordinate schema, route and contract changes with affected owners and update models and tests together. Obtain approval before pushing, merging or overwriting another member's work. Keep secrets, local databases and uploads out of version control.

Check authorization, server-side validation and CSRF on every applicable route. Derive actor ID and role from server-validated session state. Keep uploaded files private and domain checking separate from email ownership verification.

A feature is done after integration, acceptance and negative tests, documented observed results, and a live explanation the team can give. Update README and PROJECT_STATUS after implementation with setup, configuration, database initialization, run/test commands, seed/demo instructions, implemented and incomplete features, limitations and key decisions. Record date, commit, environment, command and outcomes after each increment. Report files, decisions, results, open issues, dependencies and next task at each phase gate.
