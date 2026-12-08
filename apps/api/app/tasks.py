import hashlib
import json
import time

import psycopg
import redis

from app.celery_app import celery_app
from app.config import get_settings
from app.intelligence_provider import search_arxiv, search_bluesky, search_gdelt, search_worldbank


@celery_app.task(name="creator_os.healthcheck")
def healthcheck_task() -> dict[str, str]:
    return {"status": "ok"}


def _database_url() -> str:
    return get_settings().database_url.replace("postgresql+psycopg://", "postgresql://", 1)


def _respect_arxiv_global_rate_limit() -> None:
    settings = get_settings()
    client = redis.Redis.from_url(settings.redis_url, decode_responses=True)
    script = """
    local next_allowed = tonumber(redis.call('GET', KEYS[1]) or '0')
    local now_ms = tonumber(ARGV[1])
    if next_allowed > now_ms then
      return next_allowed - now_ms
    end
    redis.call('SET', KEYS[1], now_ms + 3000, 'PX', 10000)
    return 0
    """
    try:
        while True:
            wait_ms = int(
                client.eval(
                    script,
                    1,
                    "creator_os:global:intelligence:arxiv:next_allowed_ms",
                    int(time.time() * 1000),
                )
            )
            if wait_ms <= 0:
                return
            time.sleep(min(wait_ms / 1000, 3.0))
    finally:
        client.close()


def _persist_discovery(
    *,
    database_url: str,
    workspace_id: str,
    user_id: str,
    topic: str,
    record: dict,
) -> tuple[bool, int]:
    with psycopg.connect(database_url) as connection:
        connection.execute("SELECT set_config('app.user_id', %s, true)", (user_id,))
        item_id, inserted = connection.execute(
            """INSERT INTO app.intelligence_items
            (workspace_id,created_by,story_key,title,topic,source_provider,source_count,evidence_status,relevance_score)
            VALUES (%s,%s,%s,%s,%s,%s,0,'single_source',50)
            ON CONFLICT (workspace_id,story_key) DO UPDATE SET
              last_seen_at=now(),updated_at=now()
            RETURNING id,(xmax=0) AS inserted""",
            (
                workspace_id,
                user_id,
                record["story_key"],
                record["title"][:600],
                topic[:100],
                record["provider_key"],
            ),
        ).fetchone()

        url_hash = hashlib.sha256(record["url"].encode("utf-8")).hexdigest()
        connection.execute(
            """INSERT INTO app.intelligence_evidence
            (workspace_id,item_id,url_hash,provider_key,evidence_kind,title,article_url,
             source_domain,source_country,source_language,indexed_at,metadata)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb)
            ON CONFLICT (workspace_id,item_id,url_hash) DO UPDATE SET
              last_seen_at=now(),indexed_at=EXCLUDED.indexed_at,provider_key=EXCLUDED.provider_key,
              evidence_kind=EXCLUDED.evidence_kind,metadata=EXCLUDED.metadata""",
            (
                workspace_id,
                item_id,
                url_hash,
                record["provider_key"],
                record["evidence_kind"],
                record["title"][:600],
                record["url"][:2048],
                record["domain"][:255],
                record.get("source_country"),
                record.get("source_language"),
                record.get("indexed_at"),
                json.dumps(record.get("metadata") or {}, ensure_ascii=False),
            ),
        )
        news_domains = connection.execute(
            """SELECT count(DISTINCT source_domain)
            FROM app.intelligence_evidence
            WHERE workspace_id=%s AND item_id=%s AND evidence_kind='news_article'""",
            (workspace_id, item_id),
        ).fetchone()[0]
        connection.execute(
            """UPDATE app.intelligence_items
            SET source_count=%s,
                evidence_status=CASE WHEN %s >= 2 THEN 'multi_source' ELSE 'single_source' END,
                last_seen_at=now(),updated_at=now()
            WHERE id=%s AND workspace_id=%s""",
            (news_domains, news_domains, item_id, workspace_id),
        )
        connection.commit()
    sample_size = int((record.get("metadata") or {}).get("sample_size") or 0)
    return bool(inserted), sample_size


@celery_app.task(name="creator_os.intelligence.scan_workspace", bind=True, max_retries=2)
def scan_workspace_task(self, run_id: str, workspace_id: str, user_id: str) -> dict:
    database_url = _database_url()
    articles_seen = new_items = topics_checked = 0
    source_failures = social_samples = academic_records = official_data_records = 0
    providers_succeeded: set[str] = set()
    status = "success"
    error_code = None
    try:
        with psycopg.connect(database_url) as connection:
            connection.execute("SELECT set_config('app.user_id', %s, true)", (user_id,))
            watch = connection.execute(
                "SELECT topics,regions,languages,max_items_per_day,enabled FROM app.intelligence_watch_settings WHERE workspace_id=%s",
                (workspace_id,),
            ).fetchone()
            if not watch or not watch[4] or not watch[0]:
                raise RuntimeError("watch_paused")
            topics, regions, languages, daily_limit, _ = watch
            count = connection.execute(
                "SELECT count(*) FROM app.intelligence_items WHERE workspace_id=%s AND first_seen_at >= date_trunc('day',now())",
                (workspace_id,),
            ).fetchone()[0]
            remaining = max(0, daily_limit - count)
            if not remaining:
                raise RuntimeError("daily_limit_reached")
            connection.execute("UPDATE app.intelligence_runs SET status='running' WHERE id=%s", (run_id,))
            connection.commit()

        for topic in topics[:5]:
            if remaining <= 0:
                break
            topics_checked += 1

            # News coverage is queried by selected region and language.
            for region in regions[:10]:
                if remaining <= 0:
                    break
                for language in languages[:3]:
                    if remaining <= 0:
                        break
                    try:
                        records = search_gdelt(topic, language, min(5, remaining), region)
                        providers_succeeded.add("gdelt_doc")
                    except Exception:
                        source_failures += 1
                        continue
                    for record in records:
                        if remaining <= 0:
                            break
                        articles_seen += 1
                        inserted, _ = _persist_discovery(
                            database_url=database_url,
                            workspace_id=workspace_id,
                            user_id=user_id,
                            topic=topic,
                            record=record,
                        )
                        new_items += int(inserted)
                        remaining -= 1
                        time.sleep(0.05)

            # Social listening is a bounded public sample. The API does not provide
            # dependable geographic attribution, so never label it as regional sentiment.
            for language in languages[:3]:
                if remaining <= 0:
                    break
                try:
                    records = search_bluesky(topic, language, min(100, remaining))
                    providers_succeeded.add("bluesky_public")
                except Exception:
                    source_failures += 1
                    continue
                for record in records:
                    if remaining <= 0:
                        break
                    articles_seen += 1
                    inserted, sample_size = _persist_discovery(
                        database_url=database_url,
                        workspace_id=workspace_id,
                        user_id=user_id,
                        topic=topic,
                        record=record,
                    )
                    new_items += int(inserted)
                    social_samples += sample_size
                    remaining -= 1

            # Official development indicators add a slower-moving economic,
            # education, health, digital-access and environmental perspective.
            if remaining > 0:
                try:
                    records = search_worldbank(topic, regions, min(12, remaining))
                    providers_succeeded.add("worldbank_api")
                except Exception:
                    source_failures += 1
                    records = []
                for record in records:
                    if remaining <= 0:
                        break
                    articles_seen += 1
                    inserted, _ = _persist_discovery(
                        database_url=database_url,
                        workspace_id=workspace_id,
                        user_id=user_id,
                        topic=topic,
                        record=record,
                    )
                    new_items += int(inserted)
                    official_data_records += 1
                    remaining -= 1

            # Academic search is global and English-language. Respect arXiv's
            # conservative request cadence; preprints are not treated as peer reviewed.
            if "en" in languages and remaining > 0:
                try:
                    _respect_arxiv_global_rate_limit()
                    records = search_arxiv(topic, min(5, remaining))
                    providers_succeeded.add("arxiv_api")
                except Exception:
                    source_failures += 1
                    records = []
                for record in records:
                    if remaining <= 0:
                        break
                    articles_seen += 1
                    inserted, _ = _persist_discovery(
                        database_url=database_url,
                        workspace_id=workspace_id,
                        user_id=user_id,
                        topic=topic,
                        record=record,
                    )
                    new_items += int(inserted)
                    academic_records += 1
                    remaining -= 1

        if not providers_succeeded:
            raise RuntimeError("source_unavailable")

        with psycopg.connect(database_url) as connection:
            connection.execute("SELECT set_config('app.user_id', %s, true)", (user_id,))
            connection.execute(
                """UPDATE app.intelligence_runs SET status='success',topics_checked=%s,articles_seen=%s,
                new_items=%s,providers_checked=%s,source_failures=%s,social_samples=%s,
                academic_records=%s,official_data_records=%s,completed_at=now() WHERE id=%s AND workspace_id=%s""",
                (
                    topics_checked,
                    articles_seen,
                    new_items,
                    len(providers_succeeded),
                    source_failures,
                    social_samples,
                    academic_records,
                    official_data_records,
                    run_id,
                    workspace_id,
                ),
            )
            connection.execute(
                """UPDATE app.intelligence_watch_settings SET last_checked_at=now(),last_status='success',
                last_error_code=NULL,next_check_at=CASE WHEN enabled AND autonomy_mode='research'
                THEN now()+make_interval(mins=>cadence_minutes) ELSE NULL END,updated_at=now()
                WHERE workspace_id=%s""",
                (workspace_id,),
            )
            connection.commit()
    except Exception as exc:
        code = str(exc) if str(exc) in {"watch_paused","daily_limit_reached"} else "source_unavailable"
        status = "rate_limited" if code == "daily_limit_reached" else "error"
        error_code = code
        try:
            with psycopg.connect(database_url) as connection:
                connection.execute("SELECT set_config('app.user_id', %s, true)", (user_id,))
                connection.execute(
                    """UPDATE app.intelligence_runs SET status=%s,error_code=%s,
                    providers_checked=%s,source_failures=%s,social_samples=%s,
                    academic_records=%s,official_data_records=%s,completed_at=now() WHERE id=%s""",
                    (
                        status,
                        code,
                        len(providers_succeeded),
                        source_failures,
                        social_samples,
                        academic_records,
                        official_data_records,
                        run_id,
                    ),
                )
                connection.execute(
                    "UPDATE app.intelligence_watch_settings SET last_status=%s,last_error_code=%s WHERE workspace_id=%s",
                    (status,code,workspace_id),
                )
                connection.commit()
        except Exception:
            pass
        if code == "source_unavailable" and self.request.retries < self.max_retries:
            raise self.retry(countdown=30 * (self.request.retries + 1)) from exc
    return {
        "status":status,
        "topics_checked":topics_checked,
        "articles_seen":articles_seen,
        "new_items":new_items,
        "providers_checked":len(providers_succeeded),
        "source_failures":source_failures,
        "social_samples":social_samples,
        "academic_records":academic_records,
        "official_data_records":official_data_records,
        "error_code":error_code,
    }


@celery_app.task(name="creator_os.intelligence.dispatch_due")
def dispatch_due_intelligence() -> dict:
    database_url = _database_url()
    with psycopg.connect(database_url) as connection:
        claims = connection.execute("SELECT * FROM app.claim_due_intelligence_workspaces(10)").fetchall()
        connection.commit()
    dispatched = 0
    for claim in claims:
        workspace_id, user_id = claim[0], claim[1]
        try:
            with psycopg.connect(database_url) as connection:
                connection.execute("SELECT set_config('app.user_id', %s, true)", (str(user_id),))
                run_id = connection.execute(
                    "INSERT INTO app.intelligence_runs(workspace_id,created_by,trigger_type,status) VALUES (%s,%s,'scheduled','queued') RETURNING id",
                    (workspace_id,user_id),
                ).fetchone()[0]
                connection.commit()
            scan_workspace_task.delay(str(run_id),str(workspace_id),str(user_id))
            dispatched += 1
        except Exception:
            with psycopg.connect(database_url) as connection:
                connection.execute(
                    "UPDATE app.intelligence_watch_settings SET last_status='error',last_error_code='dispatch_failed' WHERE workspace_id=%s",
                    (workspace_id,),
                )
                connection.commit()
    return {"dispatched":dispatched}


celery_app.conf.beat_schedule = {
    "dispatch-due-global-intelligence": {
        "task": "creator_os.intelligence.dispatch_due",
        "schedule": 60.0,
    }
}
