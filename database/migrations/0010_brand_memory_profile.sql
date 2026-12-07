BEGIN;
-- One durable brand memory profile per workspace. This becomes the source of
-- truth for future AI drafting, while remaining editable by workspace editors.
CREATE UNIQUE INDEX brand_profiles_one_per_workspace
ON app.brand_profiles(workspace_id);
COMMIT;
