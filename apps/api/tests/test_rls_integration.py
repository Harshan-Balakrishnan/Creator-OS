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

        connection.execute(
            "INSERT INTO app.ai_generation_usage_daily(workspace_id, usage_date, request_count) "
            "VALUES (%s, (timezone('UTC', now()))::date, 1)",
            (workspace_a,),
        )
        own_usage = connection.execute(
            "SELECT workspace_id FROM app.ai_generation_usage_daily"
        ).fetchall()
        assert [str(row[0]) for row in own_usage] == [workspace_a]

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
        assert connection.execute(
            "SELECT count(*) FROM app.ai_generation_usage_daily"
        ).fetchone()[0] == 0

        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with connection.transaction():
                connection.execute(
                    "INSERT INTO app.ai_generation_usage_daily(workspace_id, usage_date, request_count) "
                    "VALUES (%s, (timezone('UTC', now()))::date, 1)",
                    (workspace_a,),
                )
