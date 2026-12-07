BEGIN;

-- Authentication records are accessible only through narrowly scoped
-- SECURITY DEFINER functions. The API role receives no direct table access.
CREATE UNIQUE INDEX users_email_lower_unique ON app.users (lower(email));
ALTER TABLE app.users ENABLE ROW LEVEL SECURITY;

CREATE TABLE app.auth_sessions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES app.users(id) ON DELETE CASCADE,
  token_hash CHAR(64) NOT NULL UNIQUE,
  csrf_token_hash CHAR(64) NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  expires_at TIMESTAMPTZ NOT NULL,
  last_seen_at TIMESTAMPTZ,
  revoked_at TIMESTAMPTZ,
  CHECK (expires_at > created_at)
);
CREATE INDEX auth_sessions_user_active_idx
  ON app.auth_sessions(user_id, expires_at)
  WHERE revoked_at IS NULL;
ALTER TABLE app.auth_sessions ENABLE ROW LEVEL SECURITY;

CREATE OR REPLACE FUNCTION app.auth_register_user(
  p_email TEXT,
  p_display_name TEXT,
  p_password_hash TEXT
)
RETURNS TABLE(user_id UUID, email TEXT, display_name TEXT, status TEXT)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, app
AS $$
DECLARE
  v_user_id UUID;
BEGIN
  INSERT INTO app.users(email, display_name, password_hash)
  VALUES (pg_catalog.lower(pg_catalog.btrim(p_email)), NULLIF(pg_catalog.btrim(p_display_name), ''), p_password_hash)
  RETURNING id INTO v_user_id;

  RETURN QUERY
    SELECT u.id, u.email, u.display_name, u.status
    FROM app.users AS u
    WHERE u.id = v_user_id;
EXCEPTION
  WHEN unique_violation THEN
    RAISE EXCEPTION USING ERRCODE = '23505', MESSAGE = 'account_exists';
END;
$$;

CREATE OR REPLACE FUNCTION app.auth_get_user_by_email(p_email TEXT)
RETURNS TABLE(user_id UUID, email TEXT, display_name TEXT, password_hash TEXT, status TEXT)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = pg_catalog, app
AS $$
  SELECT u.id, u.email, u.display_name, u.password_hash, u.status
  FROM app.users AS u
  WHERE u.email = pg_catalog.lower(pg_catalog.btrim(p_email))
  LIMIT 1
$$;

CREATE OR REPLACE FUNCTION app.auth_create_session(
  p_user_id UUID,
  p_token_hash CHAR(64),
  p_csrf_token_hash CHAR(64),
  p_expires_at TIMESTAMPTZ
)
RETURNS UUID
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, app
AS $$
DECLARE
  v_session_id UUID;
BEGIN
  INSERT INTO app.auth_sessions(user_id, token_hash, csrf_token_hash, expires_at)
  SELECT u.id, p_token_hash, p_csrf_token_hash, p_expires_at
  FROM app.users AS u
  WHERE u.id = p_user_id AND u.status = 'active'
  RETURNING id INTO v_session_id;

  IF v_session_id IS NULL THEN
    RAISE EXCEPTION USING ERRCODE = '28000', MESSAGE = 'user_not_active';
  END IF;

  RETURN v_session_id;
END;
$$;

CREATE OR REPLACE FUNCTION app.auth_resolve_session(p_token_hash CHAR(64))
RETURNS TABLE(
  session_id UUID,
  user_id UUID,
  email TEXT,
  display_name TEXT,
  user_status TEXT,
  csrf_token_hash CHAR(64),
  expires_at TIMESTAMPTZ
)
LANGUAGE sql
SECURITY DEFINER
SET search_path = pg_catalog, app
AS $$
  UPDATE app.auth_sessions AS s
  SET last_seen_at = pg_catalog.now()
  FROM app.users AS u
  WHERE s.user_id = u.id
    AND s.token_hash = p_token_hash
    AND s.revoked_at IS NULL
    AND s.expires_at > pg_catalog.now()
    AND u.status = 'active'
  RETURNING s.id, s.user_id, u.email, u.display_name, u.status, s.csrf_token_hash, s.expires_at
$$;

CREATE OR REPLACE FUNCTION app.auth_revoke_session(p_token_hash CHAR(64))
RETURNS BOOLEAN
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, app
AS $$
DECLARE
  v_session_id UUID;
BEGIN
  UPDATE app.auth_sessions
  SET revoked_at = pg_catalog.now()
  WHERE token_hash = p_token_hash AND revoked_at IS NULL
  RETURNING id INTO v_session_id;
  RETURN v_session_id IS NOT NULL;
END;
$$;

-- Track the workspace creator so the first owner membership can be safely
-- bootstrapped before the new workspace is visible through member-only RLS.
ALTER TABLE app.workspaces ADD COLUMN created_by UUID REFERENCES app.users(id);
UPDATE app.workspaces AS w
SET created_by = o.created_by
FROM app.organisations AS o
WHERE o.id = w.organisation_id;
ALTER TABLE app.workspaces ALTER COLUMN created_by SET NOT NULL;

-- The table remains RLS-enabled for the non-owner API role. The migration
-- owner can see rows inside this narrow SECURITY DEFINER predicate.
ALTER TABLE app.workspaces NO FORCE ROW LEVEL SECURITY;
CREATE OR REPLACE FUNCTION app.is_workspace_creator(target_workspace UUID)
RETURNS BOOLEAN
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = pg_catalog, app
AS $$
  SELECT EXISTS (
    SELECT 1 FROM app.workspaces AS w
    WHERE w.id = target_workspace AND w.created_by = app.current_user_id()
  )
$$;

-- Workspace ownership and organisation access policies.
CREATE OR REPLACE FUNCTION app.can_manage_workspace(target_workspace UUID)
RETURNS BOOLEAN
LANGUAGE sql
STABLE
SET search_path = pg_catalog, app
AS $$
  SELECT EXISTS (
    SELECT 1
    FROM app.workspace_memberships AS m
    WHERE m.workspace_id = target_workspace
      AND m.user_id = app.current_user_id()
      AND m.status = 'active'
      AND m.role IN ('owner', 'admin')
  )
$$;

ALTER TABLE app.organisations ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.organisations FORCE ROW LEVEL SECURITY;
CREATE POLICY organisations_select ON app.organisations
  FOR SELECT USING (
    created_by = app.current_user_id()
    OR EXISTS (
      SELECT 1
      FROM app.workspaces AS w
      JOIN app.workspace_memberships AS m ON m.workspace_id = w.id
      WHERE w.organisation_id = organisations.id
        AND m.user_id = app.current_user_id()
        AND m.status = 'active'
    )
  );
CREATE POLICY organisations_insert ON app.organisations
  FOR INSERT WITH CHECK (created_by = app.current_user_id());

DROP POLICY workspaces_member_select ON app.workspaces;
CREATE POLICY workspaces_member_select ON app.workspaces
  FOR SELECT USING (app.can_access_workspace(id));
CREATE POLICY workspaces_insert ON app.workspaces
  FOR INSERT WITH CHECK (
    created_by = app.current_user_id()
    AND (EXISTS (
      SELECT 1 FROM app.organisations AS o
      WHERE o.id = organisation_id AND o.created_by = app.current_user_id()
    )
    OR EXISTS (
      SELECT 1
      FROM app.workspaces AS existing_workspace
      JOIN app.workspace_memberships AS m ON m.workspace_id = existing_workspace.id
      WHERE existing_workspace.organisation_id = workspaces.organisation_id
        AND m.user_id = app.current_user_id()
        AND m.status = 'active'
        AND m.role IN ('owner', 'admin')
    ))
  );
CREATE POLICY workspaces_update ON app.workspaces
  FOR UPDATE USING (app.can_manage_workspace(id))
  WITH CHECK (app.can_manage_workspace(id));

CREATE POLICY memberships_insert ON app.workspace_memberships
  FOR INSERT WITH CHECK (
    (
      user_id = app.current_user_id()
      AND role = 'owner'
      AND app.is_workspace_creator(workspace_id)
    )
    OR app.can_manage_workspace(workspace_id)
  );
CREATE POLICY memberships_update ON app.workspace_memberships
  FOR UPDATE USING (app.can_manage_workspace(workspace_id))
  WITH CHECK (app.can_manage_workspace(workspace_id));

COMMIT;
