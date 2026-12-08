BEGIN;

INSERT INTO app.intelligence_source_providers
  (provider_key, display_name, endpoint_url, provider_type, attribution_text, terms_url, source_family, coverage_notes)
VALUES
  ('worldbank_api', 'World Bank Indicators API v2', 'https://api.worldbank.org/v2',
   'official_data',
   'World Bank Open Data Indicators API. Values are attributed to the World Bank and linked to the original indicator series.',
   'https://datahelpdesk.worldbank.org/knowledgebase/articles/889392',
   'official_data',
   'Official development indicators with annual or periodic release cycles. Latest available year may lag the current date; definitions, revisions and country coverage vary by indicator.');

ALTER TABLE app.intelligence_runs
  ADD COLUMN official_data_records INTEGER NOT NULL DEFAULT 0 CHECK (official_data_records >= 0);

COMMIT;
