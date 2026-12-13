import os
from functools import lru_cache

from fastapi import HTTPException, Request
from redis import Redis
from redis.exceptions import RedisError

REGISTER_LIMIT = 5
LOGIN_LIMIT = 10
JOB_CREATE_LIMIT = 20

RATE_LIMIT_SCRIPT = """
local count = redis.call("INCR", KEYS[1])

if count == 1 then
    redis.call("EXPIRE", KEYS[1], ARGV[1])
end

return {count, redis.call("TTL", KEYS[1])}
"""


@lru_cache
def get_redis_client() -> Redis:
    return Redis.from_url(
        os.getenv(
            "REDIS_URL",
            "redis://127.0.0.1:6379/0",
        ),
        socket_connect_timeout=2,
        socket_timeout=2,
        decode_responses=True,
    )


def check_rate_limit(
    scope: str,
    identifier: str,
    limit: int,
    window_seconds: int,
) -> None:
    key = f"autoresearch:rate:{scope}:{identifier}"

    try:
        count, ttl = get_redis_client().eval(
            RATE_LIMIT_SCRIPT,
            1,
            key,
            window_seconds,
        )

    except RedisError as exc:
        raise HTTPException(
            status_code=503,
            detail="Rate limiting temporarily unavailable",
        ) from exc

    if int(count) > limit:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded",
            headers={
                "Retry-After": str(max(1, int(ttl))),
            },
        )


def get_client_ip(request: Request) -> str:
    if request.client is None:
        return "unknown"

    return request.client.host


def limit_registration(request: Request) -> None:
    check_rate_limit(
        scope="register",
        identifier=get_client_ip(request),
        limit=REGISTER_LIMIT,
        window_seconds=3600,
    )


def limit_login(request: Request) -> None:
    check_rate_limit(
        scope="login",
        identifier=get_client_ip(request),
        limit=LOGIN_LIMIT,
        window_seconds=60,
    )


def limit_job_creation(user_id: str) -> None:
    check_rate_limit(
        scope="job-create",
        identifier=user_id,
        limit=JOB_CREATE_LIMIT,
        window_seconds=3600,
    )
