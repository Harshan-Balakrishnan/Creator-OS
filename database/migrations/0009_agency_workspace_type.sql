BEGIN;
ALTER TABLE app.workspaces DROP CONSTRAINT IF EXISTS workspaces_workspace_type_check;
ALTER TABLE app.workspaces ADD CONSTRAINT workspaces_workspace_type_check
  CHECK (workspace_type IN ('creator', 'brand', 'client', 'agency'));
COMMIT;
