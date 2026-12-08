BEGIN;

ALTER TABLE app.intelligence_watch_settings
  DROP CONSTRAINT intelligence_watch_settings_languages_check;

ALTER TABLE app.intelligence_watch_settings
  ADD CONSTRAINT intelligence_watch_settings_languages_check
  CHECK (
    jsonb_typeof(languages) = 'array'
    AND jsonb_array_length(languages) BETWEEN 1 AND 12
  );

COMMIT;
