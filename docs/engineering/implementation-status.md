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
- 0012: workspace-scoped daily AI generation request, success/failure and token-usage accounting with row-level security.
- 0013: expanded creator profile preferences and workspace-isolated proactive idea recommendations with saved/dismissed/converted feedback states.
- 0014: multi-family source provenance, evidence kinds, source coverage notes and scan diagnostics for news, social and academic providers.
- 0015: expands research-language preferences to up to 12 codes from the supported 22-language GDELT/Bluesky set.
- 0016: registers the World Bank Indicators API as an official-data provider and records official indicator observation counts.
- 0017: expands creator output language validation to the 22-language research set, stores audience-market preferences, adds multi-perspective opportunity fields and evidence-family counts, and adds editorial planning fields/indexes.
- 0018: adds workspace-editor-only UPDATE permission for editorial brief planning; it does not grant publishing approval.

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
- OpenAI Responses API adapter for structured text drafts, with server-side secret handling, explicit consent at the UI, output validation and safe provider error mapping.
- Draft generation endpoint that loads the saved brief and brand profile, enforces workspace edit permission, account-scoped Redis hourly/daily request throttling and an atomic daily workspace quota, then saves an immutable content version.
- Daily usage tracking for successful/failed requests and input/output tokens; no provider API key or raw request headers are stored.
- Draft editing creates a new immutable content version, updates the current-version pointer under a row lock and preserves the previous version.
- Version-history endpoint returns the workspace-authorized version timeline; edits are limited to private draft status.
- Workspace brand memory API to create, read and update brand identity, description, niche, target audience, audience markets/regions, goals, content pillars, preferred platforms/formats/languages, avoided topics, tone guidance, words to avoid and visual direction.
- Shared 22-language code catalogue used by workspace defaults, content briefs, brand preferences and creator idea output. Creator profiles may select up to 12 preferred languages; browser speech capture remains limited to English, Sinhala and Tamil.
- Multi-perspective creator opportunities use a controlled 14-lens taxonomy and include audience problem, unique angle, practical takeaway, risks/caveats, regional relevance, opportunity type and production effort. Evidence status and source-family counts are derived from the exact evidence IDs accepted by the API, not trusted from model output.
- Editorial calendar endpoints expose workspace-scoped backlog and date-range items, and allow editors to plan briefs without granting publication approval.
- Advisory quality assessment endpoint evaluates the current immutable content version, records the result against that exact version, and exposes assessment history. It explicitly reports factual accuracy as not verified and language fluency as not independently assessed.
- Profile-driven idea generation API that does not require a user-supplied topic; it combines the creator profile, recent briefs/drafts, previous idea feedback and recent Watchtower evidence metadata.
- Ranked creator idea records with profile-fit rationale, audience value, hook, format/platform/language recommendations, freshness/relevance/confidence scores and exact linked evidence references.
- Idea feedback endpoints for save/dismiss and conversion into a content brief; conversion is one-time and requires workspace edit permission.
- Celery worker with a 60-second Celery Beat dispatcher for opted-in research monitoring.
- GDELT DOC 2.0 multilingual news-index adapter; stores headline, article URL, publisher domain, reported country/language and index timestamp, not article bodies.
- Bluesky public AppView search adapter; stores a bounded sample count, observation window and search link only, never post text, handles or author identifiers. Its geography is explicitly unknown and the sample is not representative.
- arXiv API adapter; stores descriptive preprint metadata only, labels peer-review status as unverified and enforces the one-request-per-three-seconds limit globally through a shared Redis atomic rate limiter.
- World Bank Indicators API v2 adapter for mapped GDP, inflation, employment, population, poverty, education, health, internet access, renewable energy, emissions and trade topics. It retains latest available indicator values with year, unit, country/region and series links; these are periodic historical observations, not real-time news.
- Publisher-domain corroboration counts are calculated only from news-article evidence. Social samples, preprints and official data have distinct evidence kinds and are never counted as independent news publishers.
- Research preferences support up to 12 languages from a 22-language code set. Region labels are search hints, not guaranteed geographic filters.
- Workspace-scoped Watchtower API exposes source families, evidence provenance, coverage caveats and run diagnostics including provider failures, social sample size, academic records and official-data records.

### Web application

- Next.js + TypeScript Creator OS Studio.
- Landing, registration and sign-in pages.
- Responsive workspace onboarding and content starter.
- Private creator profile editor in Studio for niche, audience, goals, content pillars, preferred platforms/formats/languages and avoided topics.
- Proactive idea engine panel with explicit AI data-sharing consent, a seedless 'Generate ideas for me' action, multi-perspective opportunity cards, regional context, evidence status, research references, save/dismiss feedback and conversion to the saved content library.
- 22-language content preference and brand-language selectors, plus audience-market preferences.
- Editorial calendar with month navigation, backlog and human-controlled planning status/date/notes.
- Advisory quality-check panel on generated drafts, including the exact assessed version, checklist warnings and clear limitations.
- Saved ideas library with platform and content-format selection.
- Explicit AI data-sharing consent before generation; users are warned that the saved idea and brand profile are sent to OpenAI.
- Generated draft library with copy action, carousel slide details, video script details, fact-check reminders, editable fields and version-history timeline.
- Global Intelligence Watchtower panel with topic/region/22-language research preferences, cadence, daily cap, manual/research mode, enable/pause and scan-now controls. Discoveries show evidence families and source limitations.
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
- A PostgreSQL 16 CI job successfully applied migrations 0001–0018 to a fresh database and ran the migration runner a second time to verify idempotency.
- Real PostgreSQL tests using the restricted API role passed for two-user workspace isolation, rejection of cross-tenant content writes and isolation of AI usage counters.
- The end-to-end HTTP test covers registration, CSRF rejection, sign-in, workspace creation, brand memory create/read/update, profile-driven idea generation with a mocked provider, idea save/dismiss/convert workflow, content brief creation/listing, mocked AI draft generation, immutable draft persistence, shared daily quota enforcement, tenant-isolation checks, logout and session invalidation.
- Idea provider unit tests verify profile/history/research prompt context, multi-perspective evidence instructions, 22-language output support, strict structured output, score validation, exact source reference handling and store=false request configuration.
- Editorial unit tests verify evidence classification for news, social, academic and official data; GDELT country versus broad-region query behaviour; coverage endpoint behaviour; calendar planning validation; missing video-script detection; and the non-fact-checking limitations of the quality score.
- API flow tests cover regional profile preferences, multilingual brand settings, idea-to-calendar planning and quality assessments tied to successive immutable content versions.
- Intelligence provider tests cover GDELT country/language metadata, privacy-preserving Bluesky aggregates, arXiv preprint metadata and World Bank latest-value/country-region selection.
- PostgreSQL RLS integration tests verify creator idea rows are isolated between two workspaces and cross-tenant inserts are rejected.
- AI provider unit tests verify prompt construction, structured output parsing, refusal/empty-output handling, server-side request configuration and `store=false`.
- Account-scoped Redis rate-limit tests verify that a user remains rate-limited across different IP addresses/devices.
- The latest feature-branch GitHub Actions run passed all four jobs: API checks, PostgreSQL migration/RLS integration, web checks and the Docker Compose local-stack smoke test.
- The first HTTP test attempt exposed a FastAPI/OpenTelemetry logger incompatibility; pinning the compatible OpenTelemetry API range resolved it.
- The full Docker Compose build-and-smoke test passed: PostgreSQL initialisation and migrations completed, the API readiness endpoint responded, the Next.js Studio served its landing page and the Celery worker stayed running.
- A local first-run issue exposed a missing Python `packaging` dependency in Celery's Redis transport. The dependency is now explicit; CI verifies the Redis transport import and confirms that the worker service stays running.
- The PostgreSQL integration job passed brand profile create/read/update, saved-idea listing, duplicate-language validation, cross-workspace privacy checks and AI usage RLS isolation.

## Global Intelligence Watchtower groundwork

- Monitoring is opt-in per workspace; automatic polling requires the explicit `research` autonomy setting.
- Initial connector uses GDELT DOC 2.0 for news-index metadata. This is not exhaustive global coverage and does not establish truth or source credibility. The proactive idea engine may use these workspace discoveries as context, but the Watchtower itself does not independently verify stories.
- Article evidence is retained as links and metadata; no article body is copied into the application.
- Repeated headlines are deduplicated with Unicode-aware normalisation; independent source domains are counted as corroboration indicators, not fact verification.
- Scheduled work is claimed in small batches, respects a per-workspace daily discovery cap and is pauseable.
- No AI model is connected to research yet. The monitor does not generate or publish content. External publishing, spending and account changes remain unavailable and require future explicit approvals.

## Current Creator Brain increment

The first text-drafting workflow and the first profile-driven, seedless idea recommendation workflow are implemented in the feature branch. The current increment adds 22-language content selection, audience-market preferences, multi-perspective evidence-labelled opportunities, an editorial calendar and version-bound advisory quality checks. A user saves an idea, explicitly consents to AI processing, and requests a draft. The API combines the brief with the selected workspace brand profile, calls the OpenAI Responses API with structured JSON output and `store=false`, validates the result, and saves it as a new content item/version. Carousel slides, scripts, alternative hooks, visual direction and fact-check notes are retained in version metadata.

The endpoint is protected by workspace edit permissions, Redis rate limiting and a workspace-scoped daily request quota. Model, prompt version, response ID and token counts are recorded. This is a first-generation text drafting adapter, not a fully autonomous content agent. The Vercel preview has no backend origin or OpenAI API key configured, so live provider generation and profile-driven recommendations have not been exercised. Idea batches are currently generated on user request after explicit consent; scheduled automatic idea delivery remains future work.

## Not implemented yet

- Email verification, password reset, MFA and account recovery.
- Full multilingual UI translations, native-language evaluation by human reviewers and spoken AI responses. The 22-language selector does not mean all languages have been quality-certified.
- Scheduled automatic idea delivery, advanced AI orchestration, multilingual model evaluations, independent factual verification, source registry/coverage dashboard, fully automated research-to-draft workflows, image generation and video generation.
- Additional regional, licensed and platform-approved intelligence sources, independent source-quality review, semantic event clustering, timezone-aware quiet hours, notification delivery and richer run observability. The current four-family source mix is not exhaustive worldwide coverage.
- Private object storage integration and asset scanning workers.
- Privacy export/deletion workflows, retention automation and backup-expiration verification.
- Billing, subscriptions, paid-plan entitlements and payment webhook handling.
- Facebook OAuth, Meta permissions/app review, provider adapter and real publishing.
- Production secret/KMS integration, deployment, monitoring, incident response and independent security review.
- Actual GitHub Codespaces creation and browser session verification (repository configuration is prepared but has not been opened in a paid or personal Codespace).

## Global product research

The first-pass worldwide creator-market, competitor, platform API, evidence-quality, regional strategy, commercial hypotheses and phased release plan are documented in `docs/product/global-creator-intelligence-strategy.md`. The research explicitly distinguishes product-provider claims from independent validation and modelled market estimates from official statistics.

## Safety and release status

No real social account has been connected, no post has been published and no production backend infrastructure has been provisioned. No live OpenAI API key is configured and no paid provider call has been made. Facebook publishing and paid subscriptions remain disabled. Do not treat this branch as production-ready until the remaining security, privacy, operations and product requirements are completed.


## Latest verification snapshot — 15 December 2026

Commit: 84663a4b75f1e2ab57f61506b650e7b5297706ec

- GitHub Actions run 49580985979: all four jobs passed (API checks, web checks, PostgreSQL migration/RLS integration and local-stack smoke test).
- API: 38 passed, 2 skipped; Ruff clean.
- PostgreSQL migration/RLS integration: 40 passed, including migration idempotency and workspace isolation.
- Web: lint/type checks and production build passed.
- No live OpenAI request was made; provider calls remain mocked in CI.
- The Vercel preview is a separate frontend deployment. It does not have a configured backend origin, production secrets or a live database.
