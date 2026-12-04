# Engineering Status

The repository was empty when work began. This commit establishes an initial PostgreSQL schema and publishing architecture, not a complete runnable application.

## Migration order

- 0001: identity, organisations, workspaces, memberships.
- 0002: workspace access helpers and row-level security.
- 0003: brand and audience profiles.
- 0004: content briefs, items and append-only versions.
- 0005: asset metadata, version attachments and quality assessments.
- 0006: social accounts, encrypted credential storage, OAuth state, approvals, schedules, attempts and audit events.

## Remaining implementation

- Add FastAPI application, Alembic configuration, dependency lock and automated migration tests.
- Harden SQL function ownership/grants for the production database roles.
- Implement KMS-backed envelope encryption in the credential service.
- Implement canonical approval hashing and atomic publishing preflight.
- Implement Facebook OAuth and Graph API adapter only after verifying current Meta app settings, scopes and review requirements.
- Implement worker leases, bounded retries and ambiguous-outcome reconciliation.
- Test PostgreSQL RLS with two isolated workspaces.
- Implement privacy export/deletion, backup expiration, monitoring and deployment.

No social account was connected, no post was published and no production deployment was performed.
