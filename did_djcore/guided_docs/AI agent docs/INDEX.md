# Agent documentation index

Canonical entry point: ../START-HERE.md. Read [../CONFIGURATION.md](../CONFIGURATION.md)
first for authoritative settings, then use ../README-API.md for API/JWT projects,
../README-SESSION.md for session projects, or ../README-HYBRID.md when both modes
are used. For security and code architecture
consult SECURITY.md, API-ARCHITECTURE.md, SESSION-ARCHITECTURE.md, and WORKFLOW.md.
Package version is 1.1.0 (under review); distribution `did-djcore`, import `did_djcore`.
Preserve the Django app label `django_project_core_settings` when migrating
existing databases. Project-specific business rules and user models remain in
the consumer project.

For private media follow ../START-HERE.md; use the private storage alias, enforce object authorization, and verify deployment access controls. For production, provider configuration, and existing-database upgrades also read ../HOSTING.md.

For the repository upgrade status and evidence, read the project-root
`DEVELOPMENT_CHECKLIST.md` and `DEVELOPMENT_HANDOFF.md` before reporting a
release or claiming provider verification.
