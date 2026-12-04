import hashlib
import os
from pathlib import Path

import psycopg

from app.config import get_settings


def _resolve_migrations_dir() -> Path:
    configured = os.getenv("MIGRATIONS_DIR")
    if configured:
        return Path(configured)

    for parent in Path(__file__).resolve().parents:
        candidate = parent / "database" / "migrations"
        if candidate.is_dir():
            return candidate

    return Path("/database/migrations")


MIGRATIONS_DIR = _resolve_migrations_dir()
MIGRATION_LOCK_KEY = 8675309001


def _migration_body(sql: str, filename: str) -> str:
    wrapped = sql.strip()
    if not wrapped.upper().startswith("BEGIN;") or not wrapped.upper().endswith("COMMIT;"):
        raise RuntimeError(f"Migration {filename} must be wrapped in BEGIN; and COMMIT;.")
    body = wrapped[len("BEGIN;") : -len("COMMIT;")].strip()
    if not body:
        raise RuntimeError(f"Migration {filename} is empty.")
    return body


def run_migrations() -> None:
    if not MIGRATIONS_DIR.is_dir():
        raise FileNotFoundError(f"Database migrations directory does not exist: {MIGRATIONS_DIR}")
    migration_paths = sorted(MIGRATIONS_DIR.glob("*.sql"))
    if not migration_paths:
        raise RuntimeError(f"No SQL migrations found in {MIGRATIONS_DIR}")

    settings = get_settings()
    with psycopg.connect(settings.migration_database_url) as connection:
        # Session-level lock prevents two deploy processes applying the same migration.
        connection.execute("SELECT pg_advisory_lock(%s)", (MIGRATION_LOCK_KEY,))
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS public.schema_migrations (
              version TEXT PRIMARY KEY,
              checksum CHAR(64) NOT NULL,
              applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
            """
        )
        connection.commit()

        for path in migration_paths:
            sql = path.read_text(encoding="utf-8")
            body = _migration_body(sql, path.name)
            checksum = hashlib.sha256(sql.encode("utf-8")).hexdigest()
            existing = connection.execute(
                "SELECT checksum FROM public.schema_migrations WHERE version = %s",
                (path.name,),
            ).fetchone()
            connection.commit()

            if existing:
                if existing[0].strip() != checksum:
                    raise RuntimeError(
                        f"Applied migration {path.name} has changed. Create a new migration instead."
                    )
                continue

            print(f"Applying {path.name}", flush=True)
            # The migration and its checksum record commit atomically.
            with connection.transaction():
                connection.execute(body, prepare=False)
                connection.execute(
                    "INSERT INTO public.schema_migrations(version, checksum) VALUES (%s, %s)",
                    (path.name, checksum),
                )

    print("Database migrations are up to date.", flush=True)


if __name__ == "__main__":
    run_migrations()
