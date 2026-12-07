BEGIN;

CREATE TABLE app.ai_generation_usage_daily (
  workspace_id UUID NOT NULL REFERENCES app.workspaces(id) ON DELETE RESTRICT,
  usage_date DATE NOT NULL,
  request_count INTEGER NOT NULL DEFAULT 0 CHECK (request_count >= 0),
  successful_requests INTEGER NOT NULL DEFAULT 0 CHECK (successful_requests >= 0),
  failed_requests INTEGER NOT NULL DEFAULT 0 CHECK (failed_requests >= 0),
  input_tokens BIGINT NOT NULL DEFAULT 0 CHECK (input_tokens >= 0),
  output_tokens BIGINT NOT NULL DEFAULT 0 CHECK (output_tokens >= 0),
  last_request_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (workspace_id, usage_date),
  CHECK (successful_requests + failed_requests <= request_count)
);

ALTER TABLE app.ai_generation_usage_daily ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.ai_generation_usage_daily FORCE ROW LEVEL SECURITY;

CREATE POLICY ai_generation_usage_select
  ON app.ai_generation_usage_daily
  FOR SELECT
  USING (app.can_access_workspace(workspace_id));

CREATE POLICY ai_generation_usage_insert
  ON app.ai_generation_usage_daily
  FOR INSERT
  WITH CHECK (app.can_edit_workspace(workspace_id));

CREATE POLICY ai_generation_usage_update
  ON app.ai_generation_usage_daily
  FOR UPDATE
  USING (app.can_edit_workspace(workspace_id))
  WITH CHECK (app.can_edit_workspace(workspace_id));

CREATE INDEX ai_generation_usage_date_idx
  ON app.ai_generation_usage_daily (usage_date DESC);

COMMIT;
