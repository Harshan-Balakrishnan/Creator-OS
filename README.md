# Creator OS

**Founder & Product Creator:** Harshan Balakrishnan

Creator OS is a global-first, privacy-first AI operating system for individual creators, small businesses and agencies. It makes professional content creation accessible through natural voice interaction, multilingual assistance and human-approved workflows.

## Product principles

- Voice-first, multilingual interaction; English, Sinhala and Tamil are initial priorities.
- Human approval is mandatory for every publication. Silence is never consent.
- Private-by-default customer data and strict workspace isolation.
- No shared-model training on private customer content by default.
- Facebook is the first social integration; other platforms use provider adapters.
- Evidence-led quality checks and asset provenance; no guaranteed growth or monetisation claims.

## Initial architecture

| Layer | Technology |
|---|---|
| Web application | Next.js + TypeScript |
| API | Python + FastAPI |
| Database | PostgreSQL + pgvector |
| Background jobs | Redis + Celery |
| Object storage | Private S3-compatible storage |
| AI integration | Provider-independent orchestration and model gateway |
| Monitoring | Sentry + OpenTelemetry |
| Delivery | Docker + managed cloud hosting |

Start as a modular monolith. Split services only when measured scale or reliability needs justify it.

## Repository status

This repository was created as an empty repository. The first implementation work reconstructs a coherent, ordered database migration baseline before adding the publishing layer. Earlier migration drafts existed outside this repository and were not executed; they are not treated as applied database state.

## Database migrations

Migrations are ordered and intended for a fresh PostgreSQL database:

1. Identity, organisations, workspaces and memberships.
2. Workspace access helpers and row-level security.
3. Brand and audience profiles.
4. Content briefs, items and append-only versions.
5. Asset metadata, version attachments and quality assessments.
6. Social accounts, encrypted credential storage, OAuth state, approvals, schedules, attempts and audit events.
7. RLS hardening: non-recursive membership visibility, approver-only approval creation and credential ciphertext isolation.

See `database/migrations/` and `docs/architecture/publishing.md`.

## Security boundaries

- Never collect social-network passwords.
- OAuth tokens are encrypted by the application before database storage.
- Raw audio is not retained by default.
- Every publication is tied to the exact approved content version, account, asset manifest and scheduled time.
- An uncertain network outcome is not blindly retried; it enters reconciliation to avoid duplicate posts.
- RLS is a defence-in-depth boundary. The API must authenticate users before setting transaction-scoped identity context; browser clients must never connect directly using a shared database credential.

## Status

The PRD is a foundational specification, not a certification or a claim of production readiness. Meta permissions, app review, privacy/legal obligations, infrastructure, provider contracts and real-account publishing must be validated before commercial launch.
