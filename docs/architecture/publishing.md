# Creator OS Publishing Architecture

Facebook is the first provider integration. Other networks plug into a provider adapter boundary; approval, scheduling and audit logic remain provider-neutral.

## Required flow

1. An authenticated workspace administrator starts OAuth.
2. The API creates a short-lived, single-use state bound to the user and workspace; use PKCE where supported.
3. The API exchanges the authorization code server-side. Tokens are envelope-encrypted using a managed KMS. Store ciphertext and key version only.
4. Persist account identity and exact granted scopes. Explain scopes to the user.
5. Prepare the content version and ensure attached media has passed scanning and provenance checks.
6. Build canonical JSON for content, account, asset manifest and scheduled time; calculate its SHA-256 digest server-side.
7. A human explicitly approves that exact digest. Any material edit, account change, asset change or schedule change requires new approval.
8. A worker rechecks approval, digest, account status, scopes, asset readiness and schedule immediately before provider submission.
9. Store provider post ID and safe response metadata.
10. Expose status, safe retry, cancellation and disconnect controls.

## Non-negotiable approval invariant

No worker may publish unless a non-revoked approval matches the exact content version, social account, canonical asset manifest and scheduled timestamp. Silence, an AI recommendation or an expired approval is never consent.

## Provider adapter contract

Each adapter implements authorization URL creation, code exchange, account identity, capability validation, publish, publication-status lookup where supported, credential refresh where supported and revocation where supported. Represent provider capabilities explicitly; never assume feature parity.

## Retry safety

A timeout after submission may mean the provider accepted the post. Mark the attempt as unknown and move the job to reconciliation. Do not blindly resubmit. Use provider request IDs/status lookup where available or an operator review. Apply bounded exponential backoff with jitter only to known retryable errors. Do not automatically retry revoked-token, permission, invalid-media or policy failures.

Workers must claim jobs atomically with row locks/SKIP LOCKED or an equivalent lease. Idempotency keys prevent duplicate internal jobs but do not prove the external provider did not publish.

## Token and privacy controls

- Never request a social password or return tokens to the browser.
- Decrypt tokens only inside a narrowly scoped credential service.
- Exclude tokens, auth codes, callback URLs and private content from logs.
- Use least-privilege scopes.
- OAuth state is random, hashed at rest, single-use, short-lived and bound to the initiating user/workspace.
- Verify webhook signatures.
- Use private object storage and short-lived signed media URLs.
- Disconnect/revocation removes credentials subject to a documented security-retention policy.

## Meta launch caveat

Graph API permissions, Page eligibility, media rules and app-review requirements depend on the use case and current API version. Verify them in the Meta developer app before enabling production publishing. Manual export remains available if review or permissions are unavailable.
