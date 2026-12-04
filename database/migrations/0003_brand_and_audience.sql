BEGIN;
CREATE TABLE app.brand_profiles (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 workspace_id UUID NOT NULL REFERENCES app.workspaces(id) ON DELETE RESTRICT,
 brand_name TEXT NOT NULL,
 description TEXT,
 tone_of_voice JSONB NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(tone_of_voice)='object'),
 visual_identity JSONB NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(visual_identity)='object'),
 preferred_languages JSONB NOT NULL DEFAULT '["en"]'::jsonb CHECK (jsonb_typeof(preferred_languages)='array'),
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 UNIQUE(id,workspace_id)
);
CREATE TABLE app.audience_profiles (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 workspace_id UUID NOT NULL REFERENCES app.workspaces(id) ON DELETE RESTRICT,
 name TEXT NOT NULL,
 description TEXT,
 attributes JSONB NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(attributes)='object'),
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 UNIQUE(id,workspace_id)
);
ALTER TABLE app.brand_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.brand_profiles FORCE ROW LEVEL SECURITY;
CREATE POLICY brand_profiles_select ON app.brand_profiles FOR SELECT USING (app.can_access_workspace(workspace_id));
CREATE POLICY brand_profiles_insert ON app.brand_profiles FOR INSERT WITH CHECK (app.can_edit_workspace(workspace_id));
CREATE POLICY brand_profiles_update ON app.brand_profiles FOR UPDATE USING (app.can_edit_workspace(workspace_id)) WITH CHECK (app.can_edit_workspace(workspace_id));
ALTER TABLE app.audience_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.audience_profiles FORCE ROW LEVEL SECURITY;
CREATE POLICY audience_profiles_select ON app.audience_profiles FOR SELECT USING (app.can_access_workspace(workspace_id));
CREATE POLICY audience_profiles_insert ON app.audience_profiles FOR INSERT WITH CHECK (app.can_edit_workspace(workspace_id));
CREATE POLICY audience_profiles_update ON app.audience_profiles FOR UPDATE USING (app.can_edit_workspace(workspace_id)) WITH CHECK (app.can_edit_workspace(workspace_id));
COMMIT;