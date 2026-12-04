import hashlib
import os
from pathlib import Path

import psycopg

from app.config import get_settings

DEFAULT_MIGRATIONS_DIR = Path(__file__).resolve().parents[3] / "database" / "migrations"
MIGRATIONS_DIR = Path(os.getenv("MIGRATIONS_DIR", str(DEFAULT_MIGRATIONS_DIR)))


def run_migrations() -> None:
    settings = get_settings()
    with psycopg.connect(settings.migration_database_url, autocommit=True) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS public.schema_migrations (
              version TEXT PRIMARY KEY,
              checksum CHAR(64) NOT NULL,
              applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
            """
        )
        for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
            sql = path.read_text(encoding="utf-8")
            checksum = hashlib.sha256(sql.encode("utf-8")).hexdigest()
            existing = connection.execute(
                "SELECT checksum FROM public.schema_migrations WHERE version = %s",
                (path.name,),
            ).fetchone()
            if existing:
                if existing[0].strip() != checksum:
                    raise RuntimeError(
                        f"Applied migration {path.name} has changed. Create a new migration instead."
                    )
                continue

            print(f"Applying {path.name}", flush=True)
            connection.execute(sql, prepare=False)
            connection.execute(
                "INSERT INTO public.schema_migrations(version, checksum) VALUES (%s, %s)",
                (path.name, checksum),
            )
    print("Database migrations are up to date.", flush=True)


if __name__ == "__main__":
    run_migrations()
