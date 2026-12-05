from app.celery_app import celery_app


@celery_app.task(name="creator_os.healthcheck")
def healthcheck_task() -> dict[str, str]:
    return {"status": "ok"}
