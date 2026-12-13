import os
from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
from dotenv import load_dotenv

load_dotenv()

JWT_ALGORITHM = "HS256"
JWT_ISSUER = "autoresearch"
JWT_AUDIENCE = "autoresearch-api"


def get_jwt_secret() -> str:
    secret = os.getenv("JWT_SECRET_KEY")

    if not secret or len(secret) < 64:
        raise RuntimeError("JWT_SECRET_KEY must contain at least 64 characters")

    return secret


def create_access_token(user_id: UUID) -> str:
    now = datetime.now(UTC)

    expires = now + timedelta(minutes=int(os.getenv("JWT_ACCESS_TOKEN_MINUTES", "30")))

    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": expires,
        "iss": JWT_ISSUER,
        "aud": JWT_AUDIENCE,
    }

    return jwt.encode(
        payload,
        get_jwt_secret(),
        algorithm=JWT_ALGORITHM,
    )


def decode_access_token(token: str) -> UUID:
    payload = jwt.decode(
        token,
        get_jwt_secret(),
        algorithms=[JWT_ALGORITHM],
        issuer=JWT_ISSUER,
        audience=JWT_AUDIENCE,
        options={
            "require": [
                "sub",
                "iat",
                "exp",
                "iss",
                "aud",
            ],
        },
    )

    return UUID(payload["sub"])
