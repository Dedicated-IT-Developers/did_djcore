# Package maintainer instructions

This repository maintains DID-DJCore itself. Start with docs/MAINTAINERS.md,
ROADMAP.md, DEVELOPMENT_HANDOFF.md and DEVELOPMENT_CHECKLIST.md.
Consumer integration instructions are in did_djcore/guided_docs/START-HERE.md;
its AGENTS.md is a consumer template, not package-maintenance instructions.

Preserve published tags, migrations and valid 1.1.0 defaults. Additive opt-in
features require tests and version-matched bundled documentation. Never copy
archive .git contents. Do not edit consumers or upgrade their pins as part of
package work. Do not publish, tag, merge or push without explicit authorization.
Use disposable databases; never infer permission to run migrations on consumers.
Read implementation before declaring a feature missing. Record actual command
results, skipped external services and compatibility risks in the handoff.
