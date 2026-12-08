import os
from uuid import uuid4

import psycopg
import pytest

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(
    not TEST_DATABASE_URL,
    reason="Set TEST_DATABASE_URL to run PostgreSQL RLS integration tests.",
)


def _create_user(connection: psycopg.Connection, label: str) -> str:
    email = f"{label}-{uuid4().hex}@example.test"
    row = connection.execute(
        "SELECT user_id FROM app.auth_register_user(%s, %s, %s)",
        (email, label, "test-only-argon2-placeholder"),
    ).fetchone()
    return str(row[0])


def _create_workspace(connection: psycopg.Connection, user_id: str, name: str) -> str:
    connection.execute("SELECT set_config('app.user_id', %s, true)", (user_id,))
    organisation_id = uuid4()
    workspace_id = uuid4()

    connection.execute(
        """
        INSERT INTO app.organisations(id, name, organisation_type, created_by)
        VALUES (%s, %s, 'individual', %s)
        """,
        (organisation_id, name, user_id),
    )
    connection.execute(
        """
        INSERT INTO app.workspaces(
          id, organisation_id, name, workspace_type, default_language, timezone, created_by
        )
        VALUES (%s, %s, %s, 'creator', 'en', 'UTC', %s)
        """,
        (workspace_id, organisation_id, name, user_id),
    )
    connection.execute(
        """
        INSERT INTO app.workspace_memberships(workspace_id, user_id, role, status, joined_at)
        VALUES (%s, %s, 'owner', 'active', now())
        """,
        (workspace_id, user_id),
    )
    return str(workspace_id)


def test_workspace_rls_isolates_two_users_and_rejects_cross_tenant_writes() -> None:
    assert TEST_DATABASE_URL is not None
    with psycopg.connect(TEST_DATABASE_URL) as connection:
        user_a = _create_user(connection, "tenant-a")
        user_b = _create_user(connection, "tenant-b")
        workspace_a = _create_workspace(connection, user_a, "Workspace A")
        workspace_b = _create_workspace(connection, user_b, "Workspace B")

        connection.execute("SELECT set_config('app.user_id', %s, true)", (user_a,))
        visible_to_a = {
            str(row[0])
            for row in connection.execute("SELECT id FROM app.workspaces").fetchall()
        }
        assert workspace_a in visible_to_a
        assert workspace_b not in visible_to_a

        own_workspace = connection.execute(
            "SELECT id FROM app.workspaces WHERE id = %s",
            (workspace_a,),
        ).fetchone()
        foreign_workspace = connection.execute(
            "SELECT id FROM app.workspaces WHERE id = %s",
            (workspace_b,),
        ).fetchone()
        assert own_workspace is not None
        assert foreign_workspace is None

        own_idea_id = uuid4()
        connection.execute(
            """
            INSERT INTO app.creator_ideas(
              id, workspace_id, created_by, generation_batch_id, batch_rank,
              title, concept, why_it_fits, audience_value, content_format,
              target_platform, language, hook, relevance_score, freshness_score,
              confidence_score, priority_score
            )
            VALUES (
              %s, %s, %s, %s, 1,
              'A useful local business checklist',
              'A practical checklist for first-time local business owners.',
              'This matches the creator niche and target audience.',
              'The audience can save and apply the steps.',
              'carousel', 'facebook', 'en',
              'Starting a business? Save this checklist.',
              90, 60, 90, 82
            )
            """,
            (own_idea_id, workspace_a, user_a, uuid4()),
        )
        assert connection.execute(
            "SELECT count(*) FROM app.creator_ideas WHERE workspace_id=%s",
            (workspace_a,),
        ).fetchone()[0] == 1
        assert connection.execute(
            "SELECT count(*) FROM app.creator_ideas WHERE workspace_id=%s",
            (workspace_b,),
        ).fetchone()[0] == 0

        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with connection.transaction():
                connection.execute(
                    """
                    INSERT INTO app.creator_ideas(
                      workspace_id, created_by, generation_batch_id, batch_rank,
                      title, concept, why_it_fits, audience_value, content_format,
                      target_platform, language, hook, relevance_score, freshness_score,
                      confidence_score, priority_score
                    )
                    VALUES (
                      %s, %s, %s, 1,
                      'Cross-tenant idea', 'This idea must not enter another workspace.',
                      'It is a privacy boundary test.', 'No audience value is exposed.',
                      'carousel', 'facebook', 'en', 'A forbidden test hook.',
                      80, 50, 80, 72
                    )
                    """,
                    (workspace_b, user_a, uuid4()),
                )

        # Auth tables have no direct row policy for the API role.
        assert connection.execute("SELECT count(*) FROM app.users").fetchone()[0] == 0
        assert connection.execute("SELECT count(*) FROM app.auth_sessions").fetchone()[0] == 0

        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with connection.transaction():
                connection.execute(
                    """
                    INSERT INTO app.content_briefs(
                      id, workspace_id, created_by, objective, topic, content_format,
                      target_platform, language
                    )
                    VALUES (%s, %s, %s, 'test', 'cross-tenant attempt', 'text_post', 'facebook', 'en')
                    """,
                    (uuid4(), workspace_b, user_a),
                )

        connection.execute("SELECT set_config('app.user_id', %s, true)", (user_b,))
        visible_to_b = {
            str(row[0])
            for row in connection.execute("SELECT id FROM app.workspaces").fetchall()
        }
        assert workspace_b in visible_to_b
        assert workspace_a not in visible_to_b
