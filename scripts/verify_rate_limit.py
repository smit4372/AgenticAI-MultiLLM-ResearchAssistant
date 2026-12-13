from uuid import uuid4

from fastapi import HTTPException

from app.security.rate_limit import (
    check_rate_limit,
    get_redis_client,
)


def main():
    identifier = str(uuid4())
    scope = "verification"
    key = f"autoresearch:rate:{scope}:{identifier}"

    redis = get_redis_client()

    try:
        for attempt in range(1, 4):
            check_rate_limit(
                scope=scope,
                identifier=identifier,
                limit=3,
                window_seconds=60,
            )

            print(f"Attempt {attempt}: ALLOWED")

        try:
            check_rate_limit(
                scope=scope,
                identifier=identifier,
                limit=3,
                window_seconds=60,
            )

        except HTTPException as exc:
            assert exc.status_code == 429
            assert int(exc.headers["Retry-After"]) > 0

            print("Attempt 4: BLOCKED (HTTP 429)")

        else:
            raise AssertionError("Rate limit was not enforced")

        assert int(redis.get(key)) == 4
        assert 0 < redis.ttl(key) <= 60

        print("Redis counter: VERIFIED")
        print("Redis expiration: VERIFIED")
        print("Rate limiting verification: PASSED")

    finally:
        redis.delete(key)


if __name__ == "__main__":
    main()
