import pytest
from fastapi import FastAPI, HTTPException
from starlette.requests import Request

from app.rate_limit import enforce_rate_limit


class FakeRedis:
    def __init__(self):
        self.counts = {}
        self.expiries = {}

    async def incr(self, key: str) -> int:
        self.counts[key] = self.counts.get(key, 0) + 1
        return self.counts[key]

    async def expire(self, key: str, seconds: int) -> None:
        self.expiries[key] = seconds

    async def ttl(self, key: str) -> int:
        return self.expiries.get(key, 1)


def _request(redis: FakeRedis, host: str) -> Request:
    app = FastAPI()
    app.state.redis = redis
    return Request(
        {
            "type": "http",
            "app": app,
            "client": (host, 12345),
            "method": "POST",
            "path": "/test",
            "headers": [],
            "query_string": b"",
            "server": ("localhost", 8000),
            "scheme": "http",
        }
    )


@pytest.mark.asyncio
async def test_account_scoped_limit_follows_user_across_ip_addresses() -> None:
    redis = FakeRedis()
    first_device = _request(redis, "192.0.2.10")
    second_device = _request(redis, "198.51.100.20")
    another_user = _request(redis, "198.51.100.20")

    await enforce_rate_limit(
        first_device,
        "draft-generation",
        limit=1,
        window_seconds=86400,
        identity="user-a",
    )

    with pytest.raises(HTTPException) as limited:
        await enforce_rate_limit(
            second_device,
            "draft-generation",
            limit=1,
            window_seconds=86400,
            identity="user-a",
        )
    assert limited.value.status_code == 429

    await enforce_rate_limit(
        another_user,
        "draft-generation",
        limit=1,
        window_seconds=86400,
        identity="user-b",
    )

    assert len(redis.counts) == 2
    assert set(redis.expiries.values()) == {86400}
