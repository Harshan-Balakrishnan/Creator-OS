BEGIN;

-- The original brief policy was intentionally insert-only. Editorial planning
-- updates are now allowed only to members with workspace edit permission.
CREATE POLICY content_briefs_update
  ON app.content_briefs
  FOR UPDATE
  USING (app.can_edit_workspace(workspace_id))
  WITH CHECK (app.can_edit_workspace(workspace_id));

COMMIT;
