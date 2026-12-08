BEGIN;

ALTER TABLE app.brand_profiles
  ADD COLUMN niche TEXT NOT NULL DEFAULT '',
  ADD COLUMN target_audience TEXT NOT NULL DEFAULT '',
  ADD COLUMN creator_goals JSONB NOT NULL DEFAULT '[]'::jsonb
    CHECK (jsonb_typeof(creator_goals) = 'array' AND jsonb_array_length(creator_goals) <= 8),
  ADD COLUMN preferred_platforms JSONB NOT NULL DEFAULT '["facebook"]'::jsonb
    CHECK (jsonb_typeof(preferred_platforms) = 'array' AND jsonb_array_length(preferred_platforms) BETWEEN 1 AND 6),
  ADD COLUMN content_pillars JSONB NOT NULL DEFAULT '[]'::jsonb
    CHECK (jsonb_typeof(content_pillars) = 'array' AND jsonb_array_length(content_pillars) <= 8),
  ADD COLUMN preferred_formats JSONB NOT NULL DEFAULT '["carousel","reel","text_post"]'::jsonb
    CHECK (jsonb_typeof(preferred_formats) = 'array' AND jsonb_array_length(preferred_formats) BETWEEN 1 AND 8),
  ADD COLUMN avoid_topics JSONB NOT NULL DEFAULT '[]'::jsonb
    CHECK (jsonb_typeof(avoid_topics) = 'array' AND jsonb_array_length(avoid_topics) <= 20);

ALTER TABLE app.brand_profiles
  ADD CONSTRAINT brand_profiles_niche_length CHECK (length(niche) <= 300),
  ADD CONSTRAINT brand_profiles_audience_length CHECK (length(target_audience) <= 1200);

CREATE TABLE app.creator_ideas (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  workspace_id UUID NOT NULL REFERENCES app.workspaces(id) ON DELETE RESTRICT,
  created_by UUID NOT NULL REFERENCES app.users(id) ON DELETE RESTRICT,
  generation_batch_id UUID NOT NULL,
  batch_rank SMALLINT NOT NULL CHECK (batch_rank BETWEEN 1 AND 8),
  title TEXT NOT NULL CHECK (length(trim(title)) BETWEEN 3 AND 180),
  concept TEXT NOT NULL CHECK (length(trim(concept)) BETWEEN 10 AND 1600),
  why_it_fits TEXT NOT NULL CHECK (length(trim(why_it_fits)) BETWEEN 10 AND 1200),
  audience_value TEXT NOT NULL CHECK (length(trim(audience_value)) BETWEEN 10 AND 1200),
  content_format TEXT NOT NULL CHECK (content_format IN (
    'text_post','image_post','carousel','video','reel','story','article','other'
  )),
  target_platform TEXT NOT NULL CHECK (target_platform IN (
    'facebook','instagram','youtube','tiktok','linkedin','x'
  )),
  language TEXT NOT NULL CHECK (language IN ('en','si','ta')),
  hook TEXT NOT NULL CHECK (length(trim(hook)) BETWEEN 3 AND 500),
  timing_reason TEXT NOT NULL DEFAULT '' CHECK (length(timing_reason) <= 1000),
  source_refs JSONB NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(source_refs) = 'array'),
  relevance_score SMALLINT NOT NULL CHECK (relevance_score BETWEEN 0 AND 100),
  freshness_score SMALLINT NOT NULL CHECK (freshness_score BETWEEN 0 AND 100),
  confidence_score SMALLINT NOT NULL CHECK (confidence_score BETWEEN 0 AND 100),
  priority_score SMALLINT NOT NULL CHECK (priority_score BETWEEN 0 AND 100),
  workflow_state TEXT NOT NULL DEFAULT 'suggested' CHECK (
    workflow_state IN ('suggested','saved','dismissed','converted')
  ),
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(metadata) = 'object'),
  generated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  expires_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (id, workspace_id)
);

CREATE INDEX creator_ideas_workspace_recent_idx
  ON app.creator_ideas(workspace_id, generated_at DESC, priority_score DESC);

CREATE INDEX creator_ideas_workspace_state_idx
  ON app.creator_ideas(workspace_id, workflow_state, generated_at DESC);

ALTER TABLE app.creator_ideas ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.creator_ideas FORCE ROW LEVEL SECURITY;

CREATE POLICY creator_ideas_select
  ON app.creator_ideas
  FOR SELECT USING (app.can_access_workspace(workspace_id));

CREATE POLICY creator_ideas_insert
  ON app.creator_ideas
  FOR INSERT WITH CHECK (
    app.can_edit_workspace(workspace_id) AND created_by = app.current_user_id()
  );

CREATE POLICY creator_ideas_update
  ON app.creator_ideas
  FOR UPDATE USING (app.can_edit_workspace(workspace_id))
  WITH CHECK (app.can_edit_workspace(workspace_id));

COMMIT;
