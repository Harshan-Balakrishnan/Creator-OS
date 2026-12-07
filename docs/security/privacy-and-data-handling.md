# Privacy and Data Handling — Current Implementation

## Product commitments

Creator OS is designed around data minimisation, workspace isolation, explicit consent and human control. These are engineering goals; this document distinguishes implemented controls from future work.

## Data currently stored

- Account email and optional display name.
- Argon2id password hash (never the plaintext password).
- SHA-256 hash of the opaque session token.
- SHA-256 hash of the CSRF token.
- Workspace, organisation and membership information.
- Content brief objective, topic, content format, platform and language when the user explicitly saves an idea.
- Workspace brand profile details explicitly entered by a workspace member: brand name, description, tone guidance, visual direction and preferred content languages.
- Session creation, expiry, last-seen and revocation timestamps.

The application does not currently store raw microphone audio.

## Voice-input disclosure

Voice-to-text uses the browser's speech-recognition service when available. Depending on the browser and device, audio may be processed by the browser vendor or its configured speech provider. The user must accept an on-screen notice before starting microphone capture.

- Raw audio is not uploaded to the Creator OS API by this implementation.
- Recognised text is held in page state and can be edited or cleared.
- The text is sent to Creator OS only when the user submits the content idea.
- Browser speech recognition is not available in every browser and may not support every dialect equally.
- Users should not speak passwords, financial details or other sensitive information into the speech field.

## Authentication controls implemented

- Argon2id password hashing.
- Opaque random session tokens; only token hashes are stored.
- HttpOnly session cookie.
- SameSite=Lax cookie policy.
- Double-submit CSRF protection bound to a session-side hash.
- Redis-backed registration and login rate limits.
- Server-side session revocation on logout.
- Production startup rejects insecure cookies.

Email verification, password recovery, MFA, session-management UI and suspicious-login notifications are not implemented yet.

## Tenant isolation controls implemented

- Dedicated application database role with `NOBYPASSRLS`.
- Tenant-scoped queries set `app.user_id` transaction-locally.
- Workspace rows and related content are protected by PostgreSQL RLS.
- Auth tables are accessed through narrow database functions; the application role has no direct row access.
- PostgreSQL integration tests create two separate users and verify that one cannot read or write the other's workspace content.

RLS does not replace API authorisation, secure database credentials, parameterised SQL, or independent security review.

## Brand memory

Brand memory is stored in the workspace's PostgreSQL records and protected by workspace row-level security. One profile is allowed per workspace. It is included in an AI drafting request only after the user checks the explicit AI data-sharing consent control and requests a draft.

## Third-party processing

### AI drafting provider

The first text-drafting adapter uses the OpenAI Responses API. When the user explicitly consents and requests a draft, the API sends:
- The saved content brief (objective, topic, format, platform and language).
- The selected workspace brand profile (brand name, description, tone guidance, visual direction and preferred languages).

The API request uses `store: false` and structured output. This prevents the response from being stored as application state by the Responses API; it is not a promise of zero provider-side retention. OpenAI's API data controls, abuse-monitoring retention and contractual terms still apply. The application stores the generated draft in the user's workspace so it can be reviewed and edited.

- The OpenAI API key is read only by the server from `OPENAI_API_KEY`; it is never sent to the browser or stored in PostgreSQL.
- The user must check the consent notice before the generation endpoint is called.
- Users are told not to submit sensitive personal information in the brief or brand profile.
- The generated draft remains private and is not published or scheduled.
- The application records model name, response ID, prompt version and token usage for cost and quality monitoring; it does not store the API key or raw request headers.
- The provider can process the submitted text under its API policies. Do not claim zero retention or regulatory certification.

Image-generation, video-generation, social-network and external object-storage providers are not connected. Each future integration needs a documented purpose, data-flow assessment, retention policy, access scope and user-facing disclosure.

## Not yet available

- Privacy dashboard.
- Data export and account deletion.
- Transcript and content retention controls.
- Backup expiry and verified deletion from backups.
- AI provider data controls and contractual review.
- KMS-backed envelope encryption for social credentials.
- Formal privacy impact assessment and jurisdiction-specific legal review.

Do not market these unfinished controls as available features or claim regulatory certification.
