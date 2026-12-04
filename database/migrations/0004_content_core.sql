BEGIN;
CREATE TABLE app.content_briefs (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 workspace_id UUID NOT NULL REFERENCES app.workspaces(id) ON DELETE RESTRICT,
 created_by UUID NOT NULL REFERENCES app.users(id) ON DELETE RESTRICT,
 objective TEXT NOT NULL, topic TEXT NOT NULL,
 content_format TEXT NOT NULL CHECK (content_format IN ('text_post','image_post','carousel','video','reel','story','article','other')),
 target_platform TEXT NOT NULL DEFAULT 'facebook', language TEXT NOT NULL DEFAULT 'en',
 audience_profile_id UUID,
 creative_direction JSONB NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(creative_direction)='object'),
 status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','ready','archived')),
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 FOREIGN KEY (audience_profile_id,workspace_id) REFERENCES app.audience_profiles(id,workspace_id),
 UNIQUE(id,workspace_id)
);
CREATE TABLE app.content_items (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 workspace_id UUID NOT NULL REFERENCES app.workspaces(id) ON DELETE RESTRICT,
 brief_id UUID, title TEXT NOT NULL, content_type TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('idea','draft','ready_for_review','approved','scheduled','published','archived')),
 current_version_id UUID,
 created_by UUID NOT NULL REFERENCES app.users(id) ON DELETE RESTRICT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 FOREIGN KEY (brief_id,workspace_id) REFERENCES app.content_briefs(id,workspace_id),
 UNIQUE(id,workspace_id)
);
CREATE TABLE app.content_versions (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), workspace_id UUID NOT NULL,
 content_item_id UUID NOT NULL, version_number INTEGER NOT NULL CHECK (version_number>0),
 title TEXT, language TEXT NOT NULL DEFAULT 'en', target_platform TEXT NOT NULL,
 hook TEXT, caption TEXT, body TEXT, call_to_action TEXT,
 hashtags JSONB NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(hashtags)='array'),
 script TEXT, metadata JSONB NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(metadata)='object'),
 created_by UUID NOT NULL REFERENCES app.users(id) ON DELETE RESTRICT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 FOREIGN KEY (content_item_id,workspace_id) REFERENCES app.content_items(id,workspace_id) ON DELETE RESTRICT,
 UNIQUE(content_item_id,version_number), UNIQUE(id,content_item_id,workspace_id)
);
ALTER TABLE app.content_items ADD CONSTRAINT content_items_current_version_fk
 FOREIGN KEY (current_version_id,id,workspace_id)
 REFERENCES app.content_versions(id,content_item_id,workspace_id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE app.content_briefs ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.content_briefs FORCE ROW LEVEL SECURITY;
CREATE POLICY content_briefs_select ON app.content_briefs FOR SELECT USING (app.can_access_workspace(workspace_id));
CREATE POLICY content_briefs_insert ON app.content_briefs FOR INSERT WITH CHECK (app.can_edit_workspace(workspace_id) AND created_by=app.current_user_id());
ALTER TABLE app.content_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.content_items FORCE ROW LEVEL SECURITY;
CREATE POLICY content_items_select ON app.content_items FOR SELECT USING (app.can_access_workspace(workspace_id));
CREATE POLICY content_items_insert ON app.content_items FOR INSERT WITH CHECK (app.can_edit_workspace(workspace_id) AND created_by=app.current_user_id());
CREATE POLICY content_items_update ON app.content_items FOR UPDATE USING (app.can_edit_workspace(workspace_id)) WITH CHECK (app.can_edit_workspace(workspace_id));
ALTER TABLE app.content_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.content_versions FORCE ROW LEVEL SECURITY;
CREATE POLICY content_versions_select ON app.content_versions FOR SELECT USING (app.can_access_workspace(workspace_id));
CREATE POLICY content_versions_insert ON app.content_versions FOR INSERT WITH CHECK (app.can_edit_workspace(workspace_id) AND created_by=app.current_user_id());
-- Runtime has no UPDATE or DELETE policy for immutable versions.
COMMIT;