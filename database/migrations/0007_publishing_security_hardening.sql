BEGIN;

-- Break the recursive RLS path: membership rows are visible only to their
-- own authenticated user. The SECURITY DEFINER helpers then evaluate that
-- user's own membership without recursively invoking can_access_workspace.
DROP POLICY memberships_workspace_select ON app.workspace_memberships;
CREATE POLICY memberships_self_select ON app.workspace_memberships
  FOR SELECT USING (user_id = app.current_user_id());

CREATE OR REPLACE FUNCTION app.can_approve_workspace(target_workspace UUID)
RETURNS BOOLEAN
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog, app
AS $$
  SELECT EXISTS (
    SELECT 1 FROM app.workspace_memberships m
    WHERE m.workspace_id = target_workspace
      AND m.user_id = app.current_user_id()
      AND m.status = 'active'
      AND m.role IN ('owner','admin','approver')
  )
$$;

-- Ciphertext is still sensitive material. No ordinary workspace-member
-- SELECT policy is allowed; only a narrowly scoped credential service role
-- with a separately reviewed BYPASSRLS path may decrypt/read it.
DROP POLICY IF EXISTS social_credentials_select ON app.social_credentials;

-- Approval is a distinct permission from content editing.
DROP POLICY publication_approvals_insert ON app.publication_approvals;
CREATE POLICY publication_approvals_insert
  ON app.publication_approvals
  FOR INSERT
  WITH CHECK (
    app.can_approve_workspace(workspace_id)
    AND approved_by = app.current_user_id()
  );

COMMIT;
