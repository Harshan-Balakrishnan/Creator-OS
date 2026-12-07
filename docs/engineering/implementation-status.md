# Creator OS Engineering Status

**Founder & Product Creator:** Harshan Balakrishnan  
**Current milestone:** Application foundation  
**Branch:** `feature/application-foundation-v1`

The repository began empty. The current branch establishes the first runnable application foundation and an ordered PostgreSQL baseline. It is not yet a complete commercial product.

## Implemented database baseline

Migrations are immutable after application; the runner records SHA-256 checksums and refuses to run if an applied migration file has changed.

- 0001: users, organisations, workspaces and memberships.
- 0002: workspace access helpers and row-level security.
- 0003: brand and audience profiles.
- 0004: content briefs, items and append-only content versions.
- 0005: asset metadata, version attachments and quality assessments.
- 0006: social accounts, encrypted credential fields, OAuth state, approvals, scheduled publications, attempts and audit events.
- 0007: membership RLS hardening, approver-only approval insertion and credential ciphertext isolation.
- 0008: opaque server-side sessions, authentication functions and workspace onboarding policies.
- 0009: agency workspace type.
- 0010: one durable brand memory profile per workspace.
- 0011: workspace-scoped Global Intelligence Watchtower settings, provider registry, discoveries, evidence and run history; row-level security and a bounded scheduled-work claim function.

## Implemented application foundation

### API

- FastAPI application with liveness and readiness endpoints.
- Argon2id password hashing.
- Registration and sign-in endpoints.
- Opaque random session cookies; only SHA-256 token hashes are stored.
- HttpOnly session cookie and double-submit CSRF protection.
- Redis-backed registration and login rate limiting.
- Session revocation on logout.
- Organisation and workspace creation for individual creators, businesses and agencies.
- Workspace-scoped content brief creation and private brief listing.
- Workspace brand memory API to create, read and update brand identity, description, tone guidance, words to avoid, visual direction and preferred languages.
- Celery worker with a 60-second Celery Beat dispatcher for opted-in research monitoring.
- GDELT DOC 2.0 metadata discovery adapter; stores headline, article URL, domain and indexed timestamp, not article bodies.
- Workspace-scoped Watchtower API for settings, manual scans, recent discoveries, evidence links, save/dismiss actions and run history.

### Web application

- Next.js + TypeScript Creator OS Studio.
- Landing, registration and sign-in pages.
- Responsive workspace onboarding and content starter.
- Private brand memory editor in Studio for each workspace, including English, Sinhala and Tamil preferences.
- Saved ideas library with platform and content-format selection.
- Global Intelligence Watchtower panel with topic/region/language settings, cadence, daily cap, manual/research mode, enable/pause and scan-now controls.
- Voice-to-text input using browser speech recognition where supported.
- Initial voice language choices: English, Sinhala and Tamil.
- Explicit notice before microphone use. Browser speech providers may process audio; raw audio is not uploaded to Creator OS by this implementation.
- Typed input remains available when speech recognition is unsupported.

### Database runtime security

- Local Compose provisions a separate `creator_os_app` role with `NOBYPASSRLS`.
- Migrations run as the database owner; the API uses the restricted role.
- Auth tables have no direct row policies for the API role and are accessed through narrow database functions.
- Workspace-scoped API transactions set `app.user_id` locally.
- Browser code never receives database credentials.

## Validation performed

- GitHub Actions has successfully run Ruff, API tests, ESLint, a Next.js 16 production build and an npm audit with no moderate-or-higher advisories.
- A PostgreSQL 16 CI job successfully applied migrations 0001–0010 to a fresh database and ran the migration runner a second time to verify idempotency.
- Real PostgreSQL tests using the restricted API role passed for two-user workspace isolation and rejection of a cross-tenant content write.
- The end-to-end HTTP test covers registration, CSRF rejection, sign-in, workspace creation, brand memory create/read/update, content brief creation/listing, tenant-isolation checks, logout and session invalidation.
- The first HTTP test attempt exposed a FastAPI/OpenTelemetry logger incompatibility; pinning the compatible OpenTelemetry API range resolved it.
- The full Docker Compose build-and-smoke test passed: PostgreSQL initialisation and migrations completed, the API readiness endpoint responded, the Next.js Studio served its landing page and the Celery worker stayed running.
- A local first-run issue exposed a missing Python `packaging` dependency in Celery's Redis transport. The dependency is now explicit; CI verifies the Redis transport import and confirms that the worker service stays running.
- The PostgreSQL integration job passed 10 tests, including brand profile create/read/update, saved-idea listing, duplicate-language validation and cross-workspace privacy checks.

## Global Intelligence Watchtower groundwork

- Monitoring is opt-in per workspace; automatic polling requires the explicit `research` autonomy setting.
- Initial connector uses GDELT DOC 2.0 for news-index metadata. This is not exhaustive global coverage and does not establish truth or source credibility.
- Article evidence is retained as links and metadata; no article body is copied into the application.
- Repeated headlines are deduplicated with Unicode-aware normalisation; independent source domains are counted as corroboration indicators, not fact verification.
- Scheduled work is claimed in small batches, respects a per-workspace daily discovery cap and is pauseable.
- No AI model is connected to research yet. The monitor does not generate or publish content. External publishing, spending and account changes remain unavailable and require future explicit approvals.

## Current Creator Brain groundwork

The product now captures structured brand memory and keeps saved ideas visible in a workspace-scoped library. These are inputs for future AI planning and drafting. No model provider is connected yet; no customer brand profile or idea is sent to an external AI service by the current application.

## Not implemented yet

- Email verification, password reset, MFA and account recovery.
- Full multilingual UI and spoken AI responses.
- AI orchestration, content generation, image/video generation and automatic use of brand memory during generation.
- Additional vetted official and licensed intelligence sources, source-quality review, timezone-aware quiet hours, notification delivery and richer run observability.
- Private object storage integration and asset scanning workers.
- Privacy export/deletion workflows, retention automation and backup-expiration verification.
- Billing, subscriptions and AI credit accounting.
- Facebook OAuth, Meta permissions/app review, provider adapter and real publishing.
- Production secret/KMS integration, deployment, monitoring, incident response and independent security review.
- Actual GitHub Codespaces creation and browser session verification (repository configuration is prepared but has not been opened in a paid or personal Codespace).

## Safety and release status

No real social account has been connected, no post has been published and no production infrastructure has been provisioned. Facebook publishing remains disabled. Do not treat this branch as production-ready until the remaining security, privacy, operations and product requirements are completed.
