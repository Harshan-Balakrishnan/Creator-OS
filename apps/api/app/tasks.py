import hashlib
import time

import psycopg

from app.celery_app import celery_app
from app.config import get_settings
from app.intelligence_provider import search_gdelt


@celery_app.task(name="creator_os.healthcheck")
def healthcheck_task() -> dict[str, str]:
    return {"status": "ok"}


def _database_url() -> str:
    return get_settings().database_url.replace("postgresql+psycopg://", "postgresql://", 1)


@celery_app.task(name="creator_os.intelligence.scan_workspace", bind=True, max_retries=2)
def scan_workspace_task(self, run_id: str, workspace_id: str, user_id: str) -> dict:
    database_url = _database_url()
    articles_seen = new_items = topics_checked = 0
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
            for region in regions[:3]:
                if remaining <= 0:
                    break
                for language in languages[:3]:
                    if remaining <= 0:
                        break
                    try:
                        articles = search_gdelt(topic, language, min(5, remaining), region)
                    except Exception:
                        continue
                    for article in articles:
                        if remaining <= 0:
                            break
                        articles_seen += 1
                        remaining -= 1
                        with psycopg.connect(database_url) as connection:
                            connection.execute("SELECT set_config('app.user_id', %s, true)", (user_id,))
                            item_id, inserted = connection.execute(
                                """INSERT INTO app.intelligence_items
                                (workspace_id,created_by,story_key,title,topic,source_provider,source_count,evidence_status,relevance_score)
                                VALUES (%s,%s,%s,%s,%s,'gdelt_doc',0,'single_source',50)
                                ON CONFLICT (workspace_id,story_key) DO UPDATE SET last_seen_at=now(),updated_at=now()
                                RETURNING id,(xmax=0) AS inserted""",
                                (workspace_id,user_id,article["story_key"],article["title"][:600],topic[:100]),
                            ).fetchone()
                            new_items += int(inserted)
                            url_hash = hashlib.sha256(article["url"].encode()).hexdigest()
                            connection.execute(
                                """INSERT INTO app.intelligence_evidence
                                (workspace_id,item_id,url_hash,title,article_url,source_domain,source_language,indexed_at)
                                VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
                                ON CONFLICT (workspace_id,item_id,url_hash) DO UPDATE SET last_seen_at=now()""",
                                (workspace_id,item_id,url_hash,article["title"][:600],article["url"],article["domain"],language,article["indexed_at"]),
                            )
                            evidence_count = connection.execute(
                                "SELECT count(DISTINCT source_domain) FROM app.intelligence_evidence WHERE workspace_id=%s AND item_id=%s",
                                (workspace_id,item_id),
                            ).fetchone()[0]
                            connection.execute(
                                """UPDATE app.intelligence_items SET source_count=%s,evidence_status=%s,last_seen_at=now()
                                WHERE id=%s AND workspace_id=%s""",
                                (evidence_count,"multi_source" if evidence_count >= 2 else "single_source",item_id,workspace_id),
                            )
                            connection.commit()
                    time.sleep(0.1)

        with psycopg.connect(database_url) as connection:
            connection.execute("SELECT set_config('app.user_id', %s, true)", (user_id,))
            connection.execute(
                """UPDATE app.intelligence_runs SET status='success',topics_checked=%s,articles_seen=%s,
                new_items=%s,completed_at=now() WHERE id=%s AND workspace_id=%s""",
                (topics_checked,articles_seen,new_items,run_id,workspace_id),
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
                connection.execute("UPDATE app.intelligence_runs SET status=%s,error_code=%s,completed_at=now() WHERE id=%s", (status,code,run_id))
                connection.execute("UPDATE app.intelligence_watch_settings SET last_status=%s,last_error_code=%s WHERE workspace_id=%s", (status,code,workspace_id))
                connection.commit()
        except Exception:
            pass
        if code == "source_unavailable" and self.request.retries < self.max_retries:
            raise self.retry(countdown=30 * (self.request.retries + 1)) from exc
    return {"status":status,"topics_checked":topics_checked,"articles_seen":articles_seen,"new_items":new_items,"error_code":error_code}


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
