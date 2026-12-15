from pathlib import Path

MIGRATIONS_DIR = Path(__file__).resolve().parents[3] / "database" / "migrations"


def test_migration_sequence_is_contiguous_and_transactional() -> None:
    files = sorted(MIGRATIONS_DIR.glob("*.sql"))
    assert files
    assert [path.name[:4] for path in files] == [
        f"{number:04d}" for number in range(1, len(files) + 1)
    ]

    for path in files:
        sql = path.read_text(encoding="utf-8").strip().upper()
        assert sql.startswith("BEGIN;"), path.name
        assert sql.endswith("COMMIT;"), path.name


def test_auth_migration_uses_hashed_sessions_and_workspace_creator() -> None:
    sql = (MIGRATIONS_DIR / "0008_auth_sessions_and_workspace_onboarding.sql").read_text(encoding="utf-8")
    assert "token_hash CHAR(64)" in sql
    assert "csrf_token_hash CHAR(64)" in sql
    assert "app.is_workspace_creator" in sql
    assert "ALTER TABLE app.users ENABLE ROW LEVEL SECURITY" in sql


def test_agency_workspace_type_is_supported() -> None:
    sql = (MIGRATIONS_DIR / "0009_agency_workspace_type.sql").read_text(encoding="utf-8")
    assert "'agency'" in sql



def test_migration_runner_extracts_transaction_body_atomically() -> None:
    from app.migrate import _migration_body

    assert _migration_body("BEGIN; SELECT 1; COMMIT;", "test.sql") == "SELECT 1;"

    try:
        _migration_body("SELECT 1;", "broken.sql")
    except RuntimeError as exc:
        assert "BEGIN" in str(exc) and "COMMIT" in str(exc)
    else:
        raise AssertionError("Unwrapped migration files must be rejected.")



def test_brand_memory_profile_is_unique_per_workspace() -> None:
    sql = (MIGRATIONS_DIR / "0010_brand_memory_profile.sql").read_text(encoding="utf-8")
    assert "brand_profiles_one_per_workspace" in sql
    assert "ON app.brand_profiles(workspace_id)" in sql


def test_global_intelligence_migration_has_workspace_isolation_and_provider_registry() -> None:
    sql = (MIGRATIONS_DIR / "0011_global_intelligence_watchtower.sql").read_text(encoding="utf-8")
    assert "ENABLE ROW LEVEL SECURITY" in sql
    assert "FORCE ROW LEVEL SECURITY" in sql
    assert "claim_due_intelligence_workspaces" in sql
    assert "gdelt_doc" in sql
    assert "max_items_per_day" in sql



def test_ai_generation_usage_migration_enforces_workspace_isolation() -> None:
    sql = (MIGRATIONS_DIR / "0012_ai_generation_usage.sql").read_text(encoding="utf-8")
    assert "ai_generation_usage_daily" in sql
    assert "ENABLE ROW LEVEL SECURITY" in sql
    assert "FORCE ROW LEVEL SECURITY" in sql
    assert "app.can_access_workspace(workspace_id)" in sql
    assert "app.can_edit_workspace(workspace_id)" in sql


def test_proactive_creator_ideas_migration_adds_profile_preferences_and_rls() -> None:
    sql = (MIGRATIONS_DIR / "0013_proactive_creator_ideas.sql").read_text(encoding="utf-8")
    for field in (
        "niche", "target_audience", "creator_goals", "preferred_platforms",
        "content_pillars", "preferred_formats", "avoid_topics",
    ):
        assert field in sql
    assert "CREATE TABLE app.creator_ideas" in sql
    assert "ENABLE ROW LEVEL SECURITY" in sql
    assert "FORCE ROW LEVEL SECURITY" in sql
    assert "app.can_access_workspace(workspace_id)" in sql
    assert "app.can_edit_workspace(workspace_id)" in sql
    assert "'suggested','saved','dismissed','converted'" in sql


def test_multi_source_intelligence_migration_tracks_provenance_and_coverage() -> None:
    sql = (MIGRATIONS_DIR / "0014_global_intelligence_sources.sql").read_text(encoding="utf-8")
    assert "bluesky_public" in sql
    assert "arxiv_api" in sql
    assert "source_family" in sql
    assert "provider_key" in sql
    assert "evidence_kind" in sql
    assert "social_samples" in sql
    assert "source_failures" in sql
    assert "post text, handles and author identifiers are not stored" in sql
    assert "not necessarily peer reviewed" in sql


def test_global_research_language_migration_expands_watchtower_coverage() -> None:
    sql = (MIGRATIONS_DIR / "0015_global_research_language_coverage.sql").read_text(encoding="utf-8")
    assert "DROP CONSTRAINT intelligence_watch_settings_languages_check" in sql
    assert "jsonb_array_length(languages) BETWEEN 1 AND 12" in sql


def test_world_bank_official_data_source_is_registered() -> None:
    sql = (MIGRATIONS_DIR / "0016_world_bank_official_data.sql").read_text(encoding="utf-8")
    assert "worldbank_api" in sql
    assert "'official_data'" in sql
    assert "official_data_records" in sql
    assert "Latest available year may lag" in sql


def test_global_creator_workflow_migration_adds_regional_idea_fields_and_calendar() -> None:
    sql = (MIGRATIONS_DIR / "0017_global_creator_workflow.sql").read_text(encoding="utf-8")
    for field in (
        "audience_regions", "opportunity_type", "perspective_tags", "audience_problem",
        "unique_angle", "practical_takeaway", "risks_and_caveats", "regional_relevance",
        "content_effort", "evidence_status", "source_family_counts", "planned_date",
        "planning_status", "planning_notes",
    ):
        assert field in sql
    assert "pre_publish" not in sql  # assessments are linked to immutable content versions at runtime
    assert "content_briefs_calendar_idx" in sql


def test_editorial_calendar_permission_migration_adds_workspace_editor_update_policy() -> None:
    sql = (MIGRATIONS_DIR / "0018_editorial_calendar_permissions.sql").read_text(encoding="utf-8")
    assert "CREATE POLICY content_briefs_update" in sql
    assert "app.can_edit_workspace(workspace_id)" in sql
    assert "FOR UPDATE" in sql
