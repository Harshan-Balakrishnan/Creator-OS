BEGIN;

CREATE TABLE app.intelligence_source_providers (
  provider_key TEXT PRIMARY KEY,
  display_name TEXT NOT NULL,
  endpoint_url TEXT NOT NULL,
  provider_type TEXT NOT NULL CHECK (provider_type IN ('news_index','official_feed','licensed_feed')),
  attribution_text TEXT NOT NULL,
  terms_url TEXT,
  enabled BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

INSERT INTO app.intelligence_source_providers
  (provider_key, display_name, endpoint_url, provider_type, attribution_text, terms_url)
VALUES
  ('gdelt_doc', 'GDELT Project DOC 2.0', 'https://api.gdeltproject.org/api/v2/doc/doc',
   'news_index', 'News discovery index: GDELT Project. Individual articles remain the property of their publishers.',
   'https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/');

REVOKE INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER
  ON app.intelligence_source_providers FROM creator_os_app;
GRANT SELECT ON app.intelligence_source_providers TO creator_os_app;

CREATE TABLE app.intelligence_watch_settings (
  workspace_id UUID PRIMARY KEY REFERENCES app.workspaces(id) ON DELETE RESTRICT,
  created_by UUID NOT NULL REFERENCES app.users(id) ON DELETE RESTRICT,
  enabled BOOLEAN NOT NULL DEFAULT FALSE,
  topics JSONB NOT NULL DEFAULT '[]'::jsonb CHECK (
    jsonb_typeof(topics) = 'array' AND jsonb_array_length(topics) <= 5
  ),
  regions JSONB NOT NULL DEFAULT '["global"]'::jsonb CHECK (
    jsonb_typeof(regions) = 'array' AND jsonb_array_length(regions) <= 10
  ),
  languages JSONB NOT NULL DEFAULT '["en"]'::jsonb CHECK (
    jsonb_typeof(languages) = 'array' AND jsonb_array_length(languages) BETWEEN 1 AND 3
  ),
  cadence_minutes INTEGER NOT NULL DEFAULT 360 CHECK (cadence_minutes IN (60, 360, 720, 1440)),
  autonomy_mode TEXT NOT NULL DEFAULT 'manual' CHECK (autonomy_mode IN ('manual','research')),
  max_items_per_day INTEGER NOT NULL DEFAULT 30 CHECK (max_items_per_day BETWEEN 10 AND 100),
  next_check_at TIMESTAMPTZ,
  last_checked_at TIMESTAMPTZ,
  last_status TEXT NOT NULL DEFAULT 'idle' CHECK (
    last_status IN ('idle','queued','running','success','rate_limited','error','paused')
  ),
  last_error_code TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (workspace_id, created_by)
);

CREATE INDEX intelligence_watch_due_idx
  ON app.intelligence_watch_settings(next_check_at)
  WHERE enabled = TRUE;

CREATE TABLE app.intelligence_items (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  workspace_id UUID NOT NULL REFERENCES app.workspaces(id) ON DELETE RESTRICT,
  created_by UUID NOT NULL REFERENCES app.users(id) ON DELETE RESTRICT,
  story_key CHAR(64) NOT NULL,
  title TEXT NOT NULL CHECK (length(trim(title)) BETWEEN 3 AND 600),
  topic TEXT NOT NULL CHECK (length(trim(topic)) BETWEEN 3 AND 100),
  source_provider TEXT NOT NULL REFERENCES app.intelligence_source_providers(provider_key),
  source_count INTEGER NOT NULL DEFAULT 0 CHECK (source_count >= 0),
  evidence_status TEXT NOT NULL DEFAULT 'single_source'
    CHECK (evidence_status IN ('single_source','multi_source')),
  relevance_score SMALLINT NOT NULL DEFAULT 50 CHECK (relevance_score BETWEEN 0 AND 100),
  workflow_state TEXT NOT NULL DEFAULT 'new'
    CHECK (workflow_state IN ('new','saved','dismissed')),
  first_seen_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  last_seen_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (id, workspace_id),
  UNIQUE (workspace_id, story_key)
);

CREATE INDEX intelligence_items_workspace_recent_idx
  ON app.intelligence_items(workspace_id, last_seen_at DESC);

CREATE TABLE app.intelligence_evidence (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  workspace_id UUID NOT NULL,
  item_id UUID NOT NULL,
  url_hash CHAR(64) NOT NULL,
  title TEXT NOT NULL CHECK (length(trim(title)) BETWEEN 3 AND 600),
  article_url TEXT NOT NULL CHECK (article_url ~ '^https?://'),
  source_domain TEXT NOT NULL CHECK (length(source_domain) <= 255),
  source_country TEXT,
  source_language TEXT,
  indexed_at TIMESTAMPTZ,
  first_seen_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  last_seen_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  FOREIGN KEY (item_id, workspace_id)
    REFERENCES app.intelligence_items(id, workspace_id) ON DELETE RESTRICT,
  UNIQUE (workspace_id, item_id, url_hash)
);

CREATE INDEX intelligence_evidence_item_idx
  ON app.intelligence_evidence(workspace_id, item_id);

CREATE TABLE app.intelligence_runs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  workspace_id UUID NOT NULL REFERENCES app.workspaces(id) ON DELETE RESTRICT,
  created_by UUID NOT NULL REFERENCES app.users(id) ON DELETE RESTRICT,
  trigger_type TEXT NOT NULL CHECK (trigger_type IN ('manual','scheduled')),
  status TEXT NOT NULL DEFAULT 'queued'
    CHECK (status IN ('queued','running','success','rate_limited','error')),
  topics_checked INTEGER NOT NULL DEFAULT 0 CHECK (topics_checked >= 0),
  articles_seen INTEGER NOT NULL DEFAULT 0 CHECK (articles_seen >= 0),
  new_items INTEGER NOT NULL DEFAULT 0 CHECK (new_items >= 0),
  error_code TEXT,
  started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  completed_at TIMESTAMPTZ
);

CREATE INDEX intelligence_runs_workspace_recent_idx
  ON app.intelligence_runs(workspace_id, started_at DESC);

ALTER TABLE app.intelligence_watch_settings ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.intelligence_watch_settings FORCE ROW LEVEL SECURITY;
CREATE POLICY intelligence_watch_select ON app.intelligence_watch_settings
  FOR SELECT USING (app.can_access_workspace(workspace_id));
CREATE POLICY intelligence_watch_insert ON app.intelligence_watch_settings
  FOR INSERT WITH CHECK (
    app.can_edit_workspace(workspace_id) AND created_by = app.current_user_id()
  );
CREATE POLICY intelligence_watch_update ON app.intelligence_watch_settings
  FOR UPDATE USING (app.can_edit_workspace(workspace_id))
  WITH CHECK (app.can_edit_workspace(workspace_id));

ALTER TABLE app.intelligence_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.intelligence_items FORCE ROW LEVEL SECURITY;
CREATE POLICY intelligence_items_select ON app.intelligence_items
  FOR SELECT USING (app.can_access_workspace(workspace_id));
CREATE POLICY intelligence_items_insert ON app.intelligence_items
  FOR INSERT WITH CHECK (
    app.can_edit_workspace(workspace_id) AND created_by = app.current_user_id()
  );
CREATE POLICY intelligence_items_update ON app.intelligence_items
  FOR UPDATE USING (app.can_edit_workspace(workspace_id))
  WITH CHECK (app.can_edit_workspace(workspace_id));

ALTER TABLE app.intelligence_evidence ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.intelligence_evidence FORCE ROW LEVEL SECURITY;
CREATE POLICY intelligence_evidence_select ON app.intelligence_evidence
  FOR SELECT USING (app.can_access_workspace(workspace_id));
CREATE POLICY intelligence_evidence_insert ON app.intelligence_evidence
  FOR INSERT WITH CHECK (app.can_edit_workspace(workspace_id));

ALTER TABLE app.intelligence_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.intelligence_runs FORCE ROW LEVEL SECURITY;
CREATE POLICY intelligence_runs_select ON app.intelligence_runs
  FOR SELECT USING (app.can_access_workspace(workspace_id));
CREATE POLICY intelligence_runs_insert ON app.intelligence_runs
  FOR INSERT WITH CHECK (
    app.can_edit_workspace(workspace_id) AND created_by = app.current_user_id()
  );
CREATE POLICY intelligence_runs_update ON app.intelligence_runs
  FOR UPDATE USING (app.can_edit_workspace(workspace_id))
  WITH CHECK (app.can_edit_workspace(workspace_id));

CREATE OR REPLACE FUNCTION app.claim_due_intelligence_workspaces(batch_limit INTEGER DEFAULT 10)
RETURNS TABLE (
  workspace_id UUID,
  owner_user_id UUID,
  topics JSONB,
  regions JSONB,
  languages JSONB,
  cadence_minutes INTEGER,
  max_items_per_day INTEGER
)
LANGUAGE sql
SECURITY DEFINER
SET search_path = pg_catalog, app
AS $$
  WITH due AS (
    SELECT s.workspace_id
    FROM app.intelligence_watch_settings s
    JOIN app.workspaces w ON w.id = s.workspace_id
    WHERE s.enabled = TRUE
      AND s.autonomy_mode = 'research'
      AND s.next_check_at <= now()
      AND w.status = 'active'
    ORDER BY s.next_check_at
    FOR UPDATE OF s SKIP LOCKED
    LIMIT LEAST(GREATEST(COALESCE(batch_limit, 10), 1), 50)
  ),
  claimed AS (
    UPDATE app.intelligence_watch_settings s
    SET next_check_at = now() + make_interval(mins => s.cadence_minutes),
        last_status = 'queued',
        last_error_code = NULL,
        updated_at = now()
    FROM due d
    WHERE s.workspace_id = d.workspace_id
    RETURNING s.workspace_id, s.topics, s.regions, s.languages,
              s.cadence_minutes, s.max_items_per_day
  )
  SELECT c.workspace_id, owner_membership.user_id, c.topics, c.regions,
         c.languages, c.cadence_minutes, c.max_items_per_day
  FROM claimed c
  JOIN LATERAL (
    SELECT m.user_id
    FROM app.workspace_memberships m
    WHERE m.workspace_id = c.workspace_id
      AND m.role = 'owner'
      AND m.status = 'active'
    ORDER BY m.joined_at NULLS LAST
    LIMIT 1
  ) AS owner_membership ON TRUE
$$;

REVOKE ALL ON FUNCTION app.claim_due_intelligence_workspaces(INTEGER) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app.claim_due_intelligence_workspaces(INTEGER) TO creator_os_app;

COMMIT;
