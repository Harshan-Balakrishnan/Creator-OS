BEGIN;
CREATE OR REPLACE FUNCTION app.current_user_id() RETURNS UUID LANGUAGE sql STABLE AS $$
 SELECT NULLIF(current_setting('app.user_id',true),'')::uuid
$$;
CREATE OR REPLACE FUNCTION app.can_access_workspace(target_workspace UUID)
RETURNS BOOLEAN LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, app AS $$
 SELECT EXISTS (SELECT 1 FROM app.workspace_memberships m
 WHERE m.workspace_id=target_workspace AND m.user_id=app.current_user_id() AND m.status='active')
$$;
CREATE OR REPLACE FUNCTION app.can_edit_workspace(target_workspace UUID)
RETURNS BOOLEAN LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, app AS $$
 SELECT EXISTS (SELECT 1 FROM app.workspace_memberships m
 WHERE m.workspace_id=target_workspace AND m.user_id=app.current_user_id()
 AND m.status='active' AND m.role IN ('owner','admin','editor'))
$$;
ALTER TABLE app.workspaces ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.workspaces FORCE ROW LEVEL SECURITY;
CREATE POLICY workspaces_member_select ON app.workspaces FOR SELECT USING (app.can_access_workspace(id));
ALTER TABLE app.workspace_memberships ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.workspace_memberships FORCE ROW LEVEL SECURITY;
CREATE POLICY memberships_workspace_select ON app.workspace_memberships FOR SELECT USING (app.can_access_workspace(workspace_id));
-- API must authenticate the principal and set app.user_id transaction-locally.
-- Browser clients must never receive shared database credentials.
COMMIT;