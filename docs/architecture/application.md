# Creator OS Application Architecture

## Application shape

The initial product is a modular monolith with two deployable interfaces:

- **Creator OS Studio:** Next.js + TypeScript customer interface.
- **Creator OS Core:** FastAPI API and Celery worker.

PostgreSQL is the source of truth. Redis supports rate limits and background jobs. Social publishing, AI providers, object storage and billing are separate future integrations.

## Current request paths

### Authentication

1. The browser requests a short-lived CSRF bootstrap value.
2. The browser submits registration or login with the CSRF value in a request header.
3. The API validates input and applies a Redis-backed IP rate limit.
4. Passwords are hashed using Argon2id.
5. The API creates a random opaque session token and a separate CSRF token.
6. Only SHA-256 hashes are stored in PostgreSQL.
7. The session token is returned only as an HttpOnly, SameSite=Lax cookie.
8. Subsequent requests resolve the session through a narrow database function.
9. Logout revokes the server-side session and clears cookies.

Production requires HTTPS and `COOKIE_SECURE=true`. The frontend and API should be deployed on the same site (for example, app and api subdomains) unless cookie and CSRF settings are deliberately redesigned and reviewed.

### Workspace provisioning

1. The authenticated API starts a transaction.
2. It sets `app.user_id` with transaction-local PostgreSQL context.
3. It creates an organisation.
4. It creates a workspace associated with that organisation.
5. It creates the initial owner membership.
6. PostgreSQL RLS policies enforce the workspace boundary.

The API database role must not own tenant tables and must not have `BYPASSRLS`. The migration role owns schema objects; the application role is separate.

### Content idea capture

1. The user chooses a workspace and content format.
2. The user types an idea or uses supported browser speech recognition.
3. The user can review and edit the recognised text.
4. Only when the user saves the idea does the API store a content brief.
5. The brief remains a draft. No AI generation or publishing is implied by saving it.

## Voice interaction boundary

The first voice-input increment uses the browser's speech-recognition API when available. Browser support and language recognition vary. The user must accept a visible notice before microphone use. The browser/provider may process audio; Creator OS does not receive or retain raw audio in this implementation. The transcript remains in the page until the user submits the idea.

This is not yet a full voice agent: spoken AI responses, interruption handling, conversational onboarding and server-side speech processing are future work.

## Background jobs

Celery is configured with JSON-only task serialization, late acknowledgement and a single-message prefetch. The initial health-check task proves worker discovery only. No production task queue or scheduled publishing job is enabled yet.

## Deployment boundary

Docker Compose is a local-development baseline. Production requires managed PostgreSQL, Redis, TLS, secrets management, private object storage, backup/restore validation, monitoring, alerting and an operational incident process.
