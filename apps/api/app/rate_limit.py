import hashlib

from fastapi import HTTPException, Request, status


async def enforce_rate_limit(
    request: Request,
    scope: str,
    limit: int,
    window_seconds: int,
    identity: str | None = None,
) -> None:
    redis_client = getattr(request.app.state, "redis", None)
    if redis_client is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The security rate limiter is temporarily unavailable.",
        )

    client_host = request.client.host if request.client else "unknown"
    rate_identity = identity or client_host
    identity_hash = hashlib.sha256(f"{scope}:{rate_identity}".encode()).hexdigest()
    key = f"creator-os:rate:{identity_hash}"

    try:
        count = await redis_client.incr(key)
        if count == 1:
            await redis_client.expire(key, window_seconds)
        if count > limit:
            ttl = await redis_client.ttl(key)
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many attempts. Please wait before trying again.",
                headers={"Retry-After": str(max(ttl, 1))},
            )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The security rate limiter is temporarily unavailable.",
        ) from exc
