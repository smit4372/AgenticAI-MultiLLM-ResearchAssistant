from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import User
from app.schemas import UserCreate
from app.security.passwords import (
    hash_password,
    verify_password,
)

# Used to reduce timing differences when an email
# does not correspond to an existing account.
DUMMY_PASSWORD_HASH = hash_password("unused-dummy-password-for-verification")


class DuplicateUserError(Exception):
    pass


class AuthService:
    def __init__(self, db: Session):
        self.db = db

    def get_user_by_email(
        self,
        email: str,
    ) -> User | None:
        statement = select(User).where(User.email == email.strip().lower())

        return self.db.scalar(statement)

    def register(self, data: UserCreate) -> User:
        email = str(data.email).strip().lower()

        user = User(
            email=email,
            password_hash=hash_password(data.password.get_secret_value()),
        )

        self.db.add(user)

        try:
            self.db.commit()

        except IntegrityError as exc:
            self.db.rollback()

            if self.get_user_by_email(email) is not None:
                raise DuplicateUserError("An account with this email already exists") from exc

            raise

        self.db.refresh(user)

        return user

    def authenticate(
        self,
        email: str,
        password: str,
    ) -> User | None:
        user = self.get_user_by_email(email)

        if user is None:
            verify_password(
                password,
                DUMMY_PASSWORD_HASH,
            )
            return None

        if not verify_password(
            password,
            user.password_hash,
        ):
            return None

        return user
