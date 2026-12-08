BEGIN;

ALTER TABLE app.intelligence_source_providers
  DROP CONSTRAINT intelligence_source_providers_provider_type_check;

ALTER TABLE app.intelligence_source_providers
  ADD CONSTRAINT intelligence_source_providers_provider_type_check
  CHECK (provider_type IN (
    'news_index','official_feed','licensed_feed','social_public_api','academic_index','official_data'
  ));

ALTER TABLE app.intelligence_source_providers
  ADD COLUMN source_family TEXT NOT NULL DEFAULT 'news'
    CHECK (source_family IN ('news','social','academic','official_data')),
  ADD COLUMN coverage_notes TEXT NOT NULL DEFAULT ''
    CHECK (length(coverage_notes) <= 1200);

UPDATE app.intelligence_source_providers
SET source_family='news',
    coverage_notes='Broad multilingual news discovery index. Automated indexing has uneven geographic and publisher coverage and is not fact verification.'
WHERE provider_key='gdelt_doc';

INSERT INTO app.intelligence_source_providers
  (provider_key, display_name, endpoint_url, provider_type, attribution_text, terms_url, source_family, coverage_notes)
VALUES
  ('bluesky_public', 'Bluesky Public AppView', 'https://public.api.bsky.app/xrpc/app.bsky.feed.searchPosts',
   'social_public_api',
   'Public Bluesky discussion signal. Only aggregate sample metadata is retained; post text, handles and author identifiers are not stored.',
   'https://bsky.network/docs/category/http-reference/',
   'social',
   'Public search sample is not a representative poll, does not expose reliable geographic coverage, and cannot establish factual accuracy.'),
  ('arxiv_api', 'arXiv API', 'https://export.arxiv.org/api/query',
   'academic_index',
   'arXiv scholarly preprint metadata. Individual papers remain the property of their authors and publishers.',
   'https://info.arxiv.org/help/api/index.html',
   'academic',
   'Preprints are not necessarily peer reviewed. Metadata discovery is not independent scientific validation.');

ALTER TABLE app.intelligence_evidence
  ADD COLUMN provider_key TEXT NOT NULL DEFAULT 'gdelt_doc'
    REFERENCES app.intelligence_source_providers(provider_key),
  ADD COLUMN evidence_kind TEXT NOT NULL DEFAULT 'news_article'
    CHECK (evidence_kind IN ('news_article','social_aggregate','research_preprint','official_data')),
  ADD COLUMN metadata JSONB NOT NULL DEFAULT '{}'::jsonb
    CHECK (jsonb_typeof(metadata) = 'object');

CREATE INDEX intelligence_evidence_provider_idx
  ON app.intelligence_evidence(workspace_id, provider_key, evidence_kind, indexed_at DESC);

ALTER TABLE app.intelligence_runs
  ADD COLUMN providers_checked SMALLINT NOT NULL DEFAULT 0 CHECK (providers_checked >= 0),
  ADD COLUMN source_failures SMALLINT NOT NULL DEFAULT 0 CHECK (source_failures >= 0),
  ADD COLUMN social_samples INTEGER NOT NULL DEFAULT 0 CHECK (social_samples >= 0),
  ADD COLUMN academic_records INTEGER NOT NULL DEFAULT 0 CHECK (academic_records >= 0);

COMMIT;
