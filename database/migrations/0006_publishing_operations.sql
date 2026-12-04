BEGIN;
-- Tokens are envelope-encrypted by the application/KMS. Only ciphertext is stored.
CREATE TABLE app.social_accounts (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), workspace_id UUID NOT NULL REFERENCES app.workspaces(id) ON DELETE RESTRICT,
 provider TEXT NOT NULL CHECK (provider IN ('facebook','instagram','youtube','tiktok','linkedin','x')),
 provider_account_id TEXT NOT NULL, account_name TEXT NOT NULL, account_type TEXT,
 granted_scopes TEXT[] NOT NULL DEFAULT '{}',
 connection_status TEXT NOT NULL DEFAULT 'active' CHECK (connection_status IN ('active','reauthorisation_required','revoked','disconnected')),
 connected_by UUID NOT NULL REFERENCES app.users(id) ON DELETE RESTRICT,
 connected_at TIMESTAMPTZ NOT NULL DEFAULT now(), last_verified_at TIMESTAMPTZ, disconnected_at TIMESTAMPTZ,
 UNIQUE(workspace_id,provider,provider_account_id), UNIQUE(id,workspace_id)
);
CREATE TABLE app.social_credentials (
 social_account_id UUID PRIMARY KEY, workspace_id UUID NOT NULL,
 access_token_ciphertext BYTEA NOT NULL, refresh_token_ciphertext BYTEA,
 encryption_key_id TEXT NOT NULL, token_expires_at TIMESTAMPTZ,
 token_version INTEGER NOT NULL DEFAULT 1 CHECK (token_version>0), updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 FOREIGN KEY (social_account_id,workspace_id) REFERENCES app.social_accounts(id,workspace_id) ON DELETE CASCADE
);
CREATE TABLE app.social_oauth_states (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), workspace_id UUID NOT NULL REFERENCES app.workspaces(id) ON DELETE CASCADE,
 initiated_by UUID NOT NULL REFERENCES app.users(id) ON DELETE CASCADE, provider TEXT NOT NULL,
 state_hash CHAR(64) NOT NULL UNIQUE, pkce_verifier_ciphertext BYTEA, redirect_uri TEXT NOT NULL,
 expires_at TIMESTAMPTZ NOT NULL, consumed_at TIMESTAMPTZ, created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE app.publication_approvals (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), workspace_id UUID NOT NULL,
 content_item_id UUID NOT NULL, content_version_id UUID NOT NULL, social_account_id UUID NOT NULL,
 asset_manifest JSONB NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(asset_manifest)='array'),
 manifest_sha256 CHAR(64) NOT NULL, scheduled_for TIMESTAMPTZ NOT NULL,
 approved_by UUID NOT NULL REFERENCES app.users(id) ON DELETE RESTRICT,
 approved_at TIMESTAMPTZ NOT NULL DEFAULT now(), revoked_at TIMESTAMPTZ,
 FOREIGN KEY (content_version_id,content_item_id,workspace_id) REFERENCES app.content_versions(id,content_item_id,workspace_id),
 FOREIGN KEY (social_account_id,workspace_id) REFERENCES app.social_accounts(id,workspace_id),
 UNIQUE(id,workspace_id)
);
CREATE TABLE app.scheduled_publications (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), workspace_id UUID NOT NULL, approval_id UUID NOT NULL,
 idempotency_key UUID NOT NULL,
 status TEXT NOT NULL DEFAULT 'scheduled' CHECK (status IN ('scheduled','queued','publishing','published','failed','cancelled','reconciliation_required')),
 scheduled_for TIMESTAMPTZ NOT NULL, next_attempt_at TIMESTAMPTZ NOT NULL,
 attempt_count INTEGER NOT NULL DEFAULT 0 CHECK (attempt_count>=0),
 max_attempts INTEGER NOT NULL DEFAULT 5 CHECK (max_attempts BETWEEN 1 AND 10),
 lease_owner TEXT, lease_expires_at TIMESTAMPTZ, provider_post_id TEXT, published_at TIMESTAMPTZ,
 last_error_code TEXT, created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 FOREIGN KEY (approval_id,workspace_id) REFERENCES app.publication_approvals(id,workspace_id),
 UNIQUE(workspace_id,idempotency_key), UNIQUE(id,workspace_id)
);
CREATE INDEX scheduled_publications_due_idx ON app.scheduled_publications(next_attempt_at,scheduled_for)
 WHERE status IN ('scheduled','queued','failed');
CREATE TABLE app.publication_attempts (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), workspace_id UUID NOT NULL,
 scheduled_publication_id UUID NOT NULL, attempt_number INTEGER NOT NULL CHECK (attempt_number>0),
 status TEXT NOT NULL CHECK (status IN ('started','succeeded','failed','unknown_outcome')),
 provider_request_id TEXT, provider_post_id TEXT, error_code TEXT, safe_error_summary TEXT,
 started_at TIMESTAMPTZ NOT NULL DEFAULT now(), completed_at TIMESTAMPTZ,
 FOREIGN KEY (scheduled_publication_id,workspace_id) REFERENCES app.scheduled_publications(id,workspace_id),
 UNIQUE(scheduled_publication_id,attempt_number)
);
CREATE TABLE app.publishing_audit_events (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), workspace_id UUID NOT NULL REFERENCES app.workspaces(id) ON DELETE RESTRICT,
 actor_user_id UUID REFERENCES app.users(id) ON DELETE SET NULL, event_type TEXT NOT NULL,
 entity_type TEXT NOT NULL, entity_id UUID,
 safe_metadata JSONB NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(safe_metadata)='object'),
 occurred_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
ALTER TABLE app.social_accounts ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.social_accounts FORCE ROW LEVEL SECURITY;
CREATE POLICY social_accounts_select ON app.social_accounts FOR SELECT USING (app.can_access_workspace(workspace_id));
CREATE POLICY social_accounts_insert ON app.social_accounts FOR INSERT WITH CHECK (app.can_edit_workspace(workspace_id) AND connected_by=app.current_user_id());
ALTER TABLE app.social_credentials ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.social_credentials FORCE ROW LEVEL SECURITY;
CREATE POLICY social_credentials_select ON app.social_credentials FOR SELECT USING (app.can_access_workspace(workspace_id));
CREATE POLICY social_credentials_insert ON app.social_credentials FOR INSERT WITH CHECK (app.can_edit_workspace(workspace_id));
ALTER TABLE app.social_oauth_states ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.social_oauth_states FORCE ROW LEVEL SECURITY;
CREATE POLICY social_oauth_states_select ON app.social_oauth_states FOR SELECT USING (initiated_by=app.current_user_id() AND app.can_access_workspace(workspace_id));
CREATE POLICY social_oauth_states_insert ON app.social_oauth_states FOR INSERT WITH CHECK (initiated_by=app.current_user_id() AND app.can_edit_workspace(workspace_id));
ALTER TABLE app.publication_approvals ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.publication_approvals FORCE ROW LEVEL SECURITY;
CREATE POLICY publication_approvals_select ON app.publication_approvals FOR SELECT USING (app.can_access_workspace(workspace_id));
CREATE POLICY publication_approvals_insert ON app.publication_approvals FOR INSERT WITH CHECK (app.can_access_workspace(workspace_id) AND approved_by=app.current_user_id());
ALTER TABLE app.scheduled_publications ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.scheduled_publications FORCE ROW LEVEL SECURITY;
CREATE POLICY scheduled_publications_select ON app.scheduled_publications FOR SELECT USING (app.can_access_workspace(workspace_id));
CREATE POLICY scheduled_publications_insert ON app.scheduled_publications FOR INSERT WITH CHECK (app.can_edit_workspace(workspace_id));
ALTER TABLE app.publication_attempts ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.publication_attempts FORCE ROW LEVEL SECURITY;
CREATE POLICY publication_attempts_select ON app.publication_attempts FOR SELECT USING (app.can_access_workspace(workspace_id));
ALTER TABLE app.publishing_audit_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.publishing_audit_events FORCE ROW LEVEL SECURITY;
CREATE POLICY publishing_audit_events_select ON app.publishing_audit_events FOR SELECT USING (app.can_access_workspace(workspace_id));
COMMIT;