BEGIN;
CREATE TABLE app.assets (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 workspace_id UUID NOT NULL REFERENCES app.workspaces(id) ON DELETE RESTRICT,
 uploaded_by UUID NOT NULL REFERENCES app.users(id) ON DELETE RESTRICT,
 asset_type TEXT NOT NULL CHECK (asset_type IN ('image','video','audio','document','other')),
 storage_provider TEXT NOT NULL, storage_bucket TEXT NOT NULL, storage_key TEXT NOT NULL,
 mime_type TEXT NOT NULL, file_size BIGINT NOT NULL CHECK (file_size>0),
 checksum_sha256 CHAR(64) NOT NULL,
 scan_status TEXT NOT NULL DEFAULT 'pending' CHECK (scan_status IN ('pending','scanning','clean','rejected','failed')),
 provenance_type TEXT NOT NULL CHECK (provenance_type IN ('user_upload','ai_generated','licensed_stock','public_domain','external_reference','unknown')),
 rights_status TEXT NOT NULL DEFAULT 'not_assessed' CHECK (rights_status IN ('not_assessed','user_asserted','documented_license','documented_public_domain','ai_generated','restricted')),
 provenance_metadata JSONB NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(provenance_metadata)='object'),
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 UNIQUE(storage_provider,storage_bucket,storage_key), UNIQUE(id,workspace_id)
);
CREATE TABLE app.content_version_assets (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), workspace_id UUID NOT NULL,
 content_item_id UUID NOT NULL, content_version_id UUID NOT NULL, asset_id UUID NOT NULL,
 asset_role TEXT NOT NULL CHECK (asset_role IN ('cover','slide','thumbnail','video','audio','reference','other')),
 display_order INTEGER NOT NULL DEFAULT 0 CHECK (display_order>=0), alt_text TEXT,
 FOREIGN KEY (content_version_id,content_item_id,workspace_id) REFERENCES app.content_versions(id,content_item_id,workspace_id),
 FOREIGN KEY (asset_id,workspace_id) REFERENCES app.assets(id,workspace_id),
 UNIQUE(content_version_id,display_order), UNIQUE(content_version_id,asset_id,asset_role)
);
CREATE TABLE app.quality_assessments (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), workspace_id UUID NOT NULL,
 content_item_id UUID NOT NULL, content_version_id UUID NOT NULL,
 assessment_type TEXT NOT NULL,
 result TEXT NOT NULL CHECK (result IN ('pass','needs_review','fail','not_assessed')),
 findings JSONB NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(findings)='object'),
 summary TEXT, assessment_source TEXT NOT NULL CHECK (assessment_source IN ('automated','human','combined')),
 assessed_by UUID REFERENCES app.users(id), assessed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 FOREIGN KEY (content_version_id,content_item_id,workspace_id) REFERENCES app.content_versions(id,content_item_id,workspace_id),
 CHECK (assessment_source='automated' OR assessed_by IS NOT NULL)
);
ALTER TABLE app.assets ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.assets FORCE ROW LEVEL SECURITY;
CREATE POLICY assets_select ON app.assets FOR SELECT USING (app.can_access_workspace(workspace_id));
CREATE POLICY assets_insert ON app.assets FOR INSERT WITH CHECK (app.can_edit_workspace(workspace_id) AND uploaded_by=app.current_user_id());
ALTER TABLE app.content_version_assets ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.content_version_assets FORCE ROW LEVEL SECURITY;
CREATE POLICY content_version_assets_select ON app.content_version_assets FOR SELECT USING (app.can_access_workspace(workspace_id));
CREATE POLICY content_version_assets_insert ON app.content_version_assets FOR INSERT WITH CHECK (app.can_edit_workspace(workspace_id));
ALTER TABLE app.quality_assessments ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.quality_assessments FORCE ROW LEVEL SECURITY;
CREATE POLICY quality_assessments_select ON app.quality_assessments FOR SELECT USING (app.can_access_workspace(workspace_id));
CREATE POLICY quality_assessments_insert ON app.quality_assessments FOR INSERT WITH CHECK (app.can_edit_workspace(workspace_id));
COMMIT;