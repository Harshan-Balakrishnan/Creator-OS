BEGIN;

-- Extend creator-facing language support to the same 22-language set used by research.
ALTER TABLE app.creator_ideas
  DROP CONSTRAINT creator_ideas_language_check;
ALTER TABLE app.creator_ideas
  ADD CONSTRAINT creator_ideas_language_check
  CHECK (language IN (
    'en','si','ta','es','fr','de','pt','ar','hi','zh','ja',
    'ko','ru','id','tr','sw','bn','ur','it','nl','vi','th'
  ));

-- Let creators explicitly state the markets their audience belongs to.
ALTER TABLE app.brand_profiles
  ADD COLUMN audience_regions JSONB NOT NULL DEFAULT '[]'::jsonb
    CHECK (
      jsonb_typeof(audience_regions) = 'array'
      AND jsonb_array_length(audience_regions) <= 8
    );

-- Preserve the multi-perspective reasoning as structured, reviewable idea fields.
ALTER TABLE app.creator_ideas
  ADD COLUMN opportunity_type TEXT NOT NULL DEFAULT 'evergreen'
    CHECK (opportunity_type IN (
      'timely','evergreen','seasonal','educational','industry_shift',
      'community_question','data_story'
    )),
  ADD COLUMN perspective_tags JSONB NOT NULL DEFAULT '[]'::jsonb
    CHECK (jsonb_typeof(perspective_tags) = 'array' AND jsonb_array_length(perspective_tags) <= 8),
  ADD COLUMN audience_problem TEXT NOT NULL DEFAULT ''
    CHECK (length(audience_problem) <= 1000),
  ADD COLUMN unique_angle TEXT NOT NULL DEFAULT ''
    CHECK (length(unique_angle) <= 1200),
  ADD COLUMN practical_takeaway TEXT NOT NULL DEFAULT ''
    CHECK (length(practical_takeaway) <= 1200),
  ADD COLUMN risks_and_caveats TEXT NOT NULL DEFAULT ''
    CHECK (length(risks_and_caveats) <= 1200),
  ADD COLUMN regional_relevance TEXT NOT NULL DEFAULT ''
    CHECK (length(regional_relevance) <= 500),
  ADD COLUMN content_effort TEXT NOT NULL DEFAULT 'medium'
    CHECK (content_effort IN ('low','medium','high')),
  ADD COLUMN evidence_status TEXT NOT NULL DEFAULT 'limited'
    CHECK (evidence_status IN (
      'evergreen','single_source','multi_source','social_signal',
      'preprint','official_data','mixed','limited'
    )),
  ADD COLUMN source_family_counts JSONB NOT NULL DEFAULT '{}'::jsonb
    CHECK (jsonb_typeof(source_family_counts) = 'object');

-- Editorial planning is separate from publishing. A planned date is not a publish approval.
ALTER TABLE app.content_briefs
  ADD COLUMN planned_date DATE,
  ADD COLUMN planning_status TEXT NOT NULL DEFAULT 'backlog'
    CHECK (planning_status IN (
      'backlog','planned','in_progress','ready','completed','cancelled'
    )),
  ADD COLUMN planning_notes TEXT NOT NULL DEFAULT ''
    CHECK (length(planning_notes) <= 1000);

CREATE INDEX content_briefs_calendar_idx
  ON app.content_briefs(workspace_id, planned_date, planning_status);

CREATE INDEX quality_assessments_version_history_idx
  ON app.quality_assessments(
    workspace_id, content_item_id, content_version_id, assessed_at DESC
  );

COMMIT;
