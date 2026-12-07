# Creator OS — Preview Backend Deployment

## Current deployment boundary

The Vercel project currently hosts the Next.js frontend only. The project has no configured environment variables, and no managed PostgreSQL, Redis or container-host connection is available through the connected Vercel account.

The frontend preview can be built and viewed, but account registration, sign-in, workspace persistence and background intelligence scans remain unavailable until the backend services are provisioned.

Do not deploy the FastAPI application and long-running Celery worker as ordinary Next.js serverless routes. The API requires PostgreSQL and Redis during startup; the worker requires a persistent process and scheduled task execution.

## Recommended preview topology

- **Frontend:** Vercel Next.js project, root directory apps/web.
- **API:** container service built from repository root using apps/api/Dockerfile.
- **Database:** managed PostgreSQL 16 or compatible PostgreSQL service.
- **Queue and rate limits:** managed Redis 7 or compatible Redis service.
- **Worker:** a persistent container using the same API image and command shown below.
- **Migrations:** run python -m app.migrate as a one-off release job using the database owner/migration role before the API and worker start.

Worker command:

    celery -A app.celery_app.celery_app worker --beat --loglevel=INFO

## Frontend Vercel environment

Set these values in the Vercel Preview environment only after the API host exists:

| Variable | Value |
| --- | --- |
| NEXT_PUBLIC_API_BASE_URL | /api/backend/api/v1 |
| CREATOR_OS_API_ORIGIN | The HTTPS origin of the API service, without a path |
| NEXT_PUBLIC_BACKEND_CONNECTED | Set to true only after API, PostgreSQL, Redis/worker and end-to-end auth smoke tests pass |

The frontend uses a same-origin Next.js proxy. It forwards only the required request headers and rewrites API cookie paths to the first-party /api/backend route. This avoids exposing the API host to browser JavaScript and avoids relying on third-party cookies for the preview.

Never put database passwords, Redis URLs, API secrets or service credentials in NEXT_PUBLIC_* variables. Configure an OpenAI project service-account key in the API host's encrypted secret manager. Set OpenAI project spend alerts and a hard spend limit before enabling customer generation. The frontend must not receive the provider key.

## API service environment

| Variable | Requirement |
| --- | --- |
| APP_ENV | production |
| DATABASE_URL | Restricted application-role PostgreSQL URL using postgresql+psycopg:// |
| MIGRATION_DATABASE_URL | Separate database-owner/migration URL |
| REDIS_URL | Private Redis URL |
| FRONTEND_ORIGINS | Exact HTTPS Vercel preview origin; add any custom app origin separately |
| SESSION_TTL_HOURS | 168 or a shorter approved value |
| COOKIE_SECURE | true |
| OPENAI_API_KEY | Server-side OpenAI project service-account key; never a NEXT_PUBLIC variable |
| OPENAI_MODEL | gpt-6.1-terra (change only after quality and cost evaluation) |
| AI_DAILY_GENERATION_LIMIT | 10 per workspace per UTC day by default |
| AI_USER_DAILY_GENERATION_LIMIT | 20 per user per UTC day by default |
| AI_MAX_OUTPUT_TOKENS | 2200 by default; adjust with measured draft quality and spend |

Use separate, strong credentials for the database owner and restricted application role. Keep all secrets in the hosting provider's encrypted environment settings. Do not commit them to GitHub or paste them into chat.

## Health and release checks

1. Apply migrations once using the migration role.
2. Start the API and verify /health/live and /health/ready.
3. Start the persistent Celery worker/beat process.
4. Set Vercel Preview variables and deploy the matching frontend commit.
5. Verify the same-origin proxy returns API health and authentication bootstrap responses.
6. Test registration, login, session persistence after a page reload, logout, CSRF rejection, workspace creation, and a manual intelligence scan.
7. Confirm the Vercel preview remains protected and do not promote it to production until security and data-retention checks pass.

## Remaining prerequisites

A backend host plus managed PostgreSQL and Redis are still required. An OpenAI API key and an approved spend cap are also required before AI drafting can be enabled. No new paid infrastructure has been created by this change. The connected Vercel project currently has no environment variables, so the backend origin cannot yet be configured.
