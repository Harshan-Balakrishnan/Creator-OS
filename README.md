# Creator OS

**Founder & Product Creator:** Harshan Balakrishnan

Creator OS is a global-first, privacy-first AI operating system for individual creators, small businesses and agencies. It makes professional content creation accessible through natural voice interaction, multilingual assistance and human-approved workflows.

## Product principles

- Voice capture initially supports English, Sinhala and Tamil where browser speech recognition is available; creator profiles, briefs and AI content output support a broader 22-language code set, subject to language-specific evaluation.
- Human approval is mandatory for every publication. Silence is never consent.
- Private-by-default customer data and strict workspace isolation.
- No shared-model training on private customer content by default.
- Facebook is the first social integration; other platforms use provider adapters.
- Evidence-led quality checks and asset provenance; no guaranteed growth or monetisation claims.

## Architecture

| Layer | Technology |
|---|---|
| Web application | Next.js + TypeScript |
| API | Python + FastAPI |
| Database | PostgreSQL |
| Background jobs | Redis + Celery |
| Object storage | Private S3-compatible storage (integration pending) |
| AI integration | OpenAI Responses API adapter for structured text drafting; server-side key required |
| Monitoring | Sentry + OpenTelemetry (integration pending) |
| Delivery | Docker Compose for local development |

The application starts as a modular monolith. Services should be separated only when measured scale or reliability requirements justify it.

## Repository layout

- `apps/web`: Creator OS Studio (Next.js).
- `apps/api`: Creator OS Core API (FastAPI).
- `database/migrations`: ordered, checksum-verified PostgreSQL SQL migrations.
- `database/init`: local database role setup.
- `docs`: architecture and engineering notes.

## Local development

1. Install Docker Desktop and Docker Compose.
2. Copy `.env.example` to `.env`.
3. Keep the example passwords only for local development; use new secrets for any shared environment.
4. From the repository root, run:

   ```bash
   docker compose up --build
   ```

5. Open:
   - Studio: http://localhost:3000
   - API documentation: http://localhost:8000/docs
   - API readiness: http://localhost:8000/health/ready

The first database startup creates a restricted `creator_os_app` role with `NOBYPASSRLS`. The migration runner uses the database owner; the API uses the restricted role. Database initialisation scripts run only when the PostgreSQL data volume is first created.

To reset a local development database only when you are happy to erase its data:

```bash
docker compose down -v
docker compose up --build
```

## Cloud development without local Docker storage

If your computer does not have enough disk space for Docker images, you can use GitHub Codespaces to run the development environment on a cloud virtual machine. This repository includes a Codespaces development-container configuration with Docker support and private forwarded ports for Studio and the API.

1. Open the repository on GitHub and switch to the `feature/application-foundation-v1` branch.
2. Select **Code → Codespaces → Create codespace on feature/application-foundation-v1**.
3. Check the payer and machine details shown by GitHub before creating the Codespace.
4. When the browser-based VS Code environment opens, open its terminal and run:
   ```bash
   docker compose up --build -d
   ```
5. Open the forwarded **Creator OS Studio** port (3000). The API is on forwarded port 8000.

To stop the application without deleting its database volume, run `docker compose down`. Then stop the Codespace from GitHub when you are finished so it does not keep consuming active compute time.

**Cost and data notice:** Codespaces runs on GitHub-hosted compute and storage. Personal accounts have plan-specific included quotas; usage beyond the included quota can require a payment method and spending limit. Review the payer shown in the creation dialog and your [GitHub Codespaces usage](https://github.com/settings/billing) before starting. A Codespace stores a copy of the repository and its development data remotely. Do not place production customer data or production secrets in this development environment.

## Current application scope

- Account registration and sign-in with Argon2id password hashing.
- Opaque server-side sessions; only session hashes are stored.
- HttpOnly session cookie and double-submit CSRF protection.
- Redis-backed authentication rate limiting.
- Organisation and workspace creation for individual creators, businesses and agencies.
- Workspace-scoped content brief capture and saved-idea library.
- Private workspace creator profiles for niche, target audience, goals, content pillars, preferred platforms/formats/languages, topics to avoid, brand voice and visual direction.
- Profile-driven idea recommendations that do not require a user-supplied topic: the engine considers creator preferences, audience markets, recent briefs/drafts, previous saved/dismissed ideas and available Watchtower research.
- Multi-perspective opportunity records include audience problem, unique angle, practical takeaway, regional relevance, production effort, risks/caveats and perspective tags. Evidence status is derived from exact accepted evidence references and source-family metadata.
- Editorial calendar for backlog, planned, in-progress, ready-for-review, completed and cancelled briefs. Calendar planning never approves or publishes content.
- Advisory pre-publish quality checks are stored against the exact immutable content version assessed. The checks flag missing structure and likely review needs; they do not verify facts, language fluency, rights or platform compliance.
- Ranked idea cards explain profile fit, audience value, a suggested hook, format/platform/language and available evidence links; users can save, dismiss or convert an idea into a content brief.
- Voice-to-text capture using the browser speech service when available, with English, Sinhala and Tamil language choices.
- Raw audio is not uploaded to or stored by Creator OS in this implementation. Browser speech-recognition providers may process audio; the user is shown a consent notice before starting.
- Background worker with scheduled Celery Beat dispatch for opted-in research.
- Workspace-scoped Global Intelligence Watchtower with configurable topics, regions, languages, cadence and daily discovery limits.
- Multi-family Global Intelligence Watchtower: GDELT multilingual news-index discovery, Bluesky public discussion samples, arXiv scholarly preprint metadata and World Bank official development indicators.
- Research language selection across 22 language codes; region strings are query hints, not precise geographic filters.
- Publisher-domain corroboration counts apply only to news-article evidence. Social samples, preprints and official indicator series are separately labelled and never treated as equivalent proof.
- Bluesky ingestion retains only bounded sample metadata and search links; post text, handles and author identifiers are not stored. arXiv API calls use a shared Redis rate limiter to respect the global one-request-per-three-seconds limit.
- World Bank indicator discovery adds global and regional/country values where topic mappings exist; latest available years can lag and definitions/revisions vary.
- Saved discoveries preserve provider, source family, evidence type, country/language metadata, coverage caveats and scan failure/sample counters, with manual save/dismiss controls.
- Explicit-consent AI text drafting through the OpenAI Responses API, using the saved brief and workspace brand memory.
- Structured draft outputs for captions, hooks, carousel slide copy, video/reel scripts, hashtags, visual direction and fact-check reminders.
- Generated content is saved as an immutable content version; users can edit drafts, save new versions and inspect prior versions. Drafts remain private and are never published automatically.
- Workspace daily generation quotas and per-user/IP rate limits; token usage is recorded for cost control.
- Personalised idea generation uses OpenAI Structured Outputs with store=false, strict output validation, exact evidence-ID allow-listing and immutable saved recommendation records.
- Idea feedback (saved, dismissed or converted) is included in later recommendation context to reduce repetition and learn creator preferences.

AI drafting and personalised idea generation require a server-side OPENAI_API_KEY and are not active on the current Vercel preview because the backend has not been provisioned. When generating a draft, the selected brief and brand profile are sent to OpenAI. When generating personalised ideas, the creator profile, audience-market preferences, recent content history and available research metadata are sent. Both Responses API requests set store=false, but provider data handling and retention policies still apply. Image/video generation, object storage, billing, privacy export/deletion workflows and Facebook publishing are not connected. Global Intelligence uses four source families but is not exhaustive worldwide coverage. GDELT news headlines are discovery leads, Bluesky samples are not representative polls, arXiv preprints are not necessarily peer reviewed, and World Bank indicators are historical/periodic data rather than live measurements. Multiple news domains are corroboration signals, not fact verification. Some languages, countries, publishers and platforms remain underrepresented; regions are query hints rather than strict geofences. Automatic research is opt-in per workspace. Personalised idea batches are currently generated when the user requests them; scheduled automatic idea delivery is not implemented yet. Publishing, spending and account changes are not autonomous. No social account is connected and no post is automatically published.

## Global product strategy

The global market and competitor research, multi-perspective opportunity framework, source-quality plan, regional product strategy, platform API constraints, business-model hypotheses, trust requirements and phased roadmap are documented in [Global Creator Intelligence Strategy](docs/product/global-creator-intelligence-strategy.md). This is a first-pass desk review, not a representative survey of creators worldwide.

## Database and security

- Migrations are immutable once applied; the migration runner records SHA-256 checksums and rejects edited applied migrations. Migrations 0017–0018 add 22-language creator output support, audience-market preferences, structured opportunity analysis, editorial planning fields and workspace-editor-only planning updates.
- The API uses a dedicated database role with `NOBYPASSRLS`.
- Auth tables are accessed through narrow database functions; the API role has no direct row access to user or session tables.
- Workspace-scoped queries set `app.user_id` transaction-locally.
- Browser clients never receive database credentials.
- Production mode refuses to start unless secure cookies are enabled.
- Never log passwords, session cookies, CSRF values, access tokens or private customer content.

## CI and validation

GitHub Actions runs Ruff and pytest for the API, PostgreSQL migration and two-tenant RLS integration tests, ESLint and a Next.js production build, an npm security audit, and a Docker Compose build-and-smoke test on hosted runners.

## Not production-ready yet

This is an engineering foundation, not a security certification or public-launch claim. Before a commercial beta, complete database integration tests, independent security review, managed secret/KMS setup, production cookie/domain configuration, backup and deletion verification, provider/legal reviews, observability and incident response.
