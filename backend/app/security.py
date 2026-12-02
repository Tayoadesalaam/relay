"""Password hashing and login tokens."""
from datetime import timedelta

import bcrypt
import jwt

from app.config import settings
from app.timeutil import utc_now

ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode(), password_hash.encode())


def create_token(username: str) -> str:
    expires = utc_now() + timedelta(minutes=settings.token_expire_minutes)
    return jwt.encode({"sub": username, "exp": expires}, settings.secret_key, algorithm=ALGORITHM)


def decode_token(token: str) -> str | None:
    """Return the username inside a valid token, or None."""
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        return None
    return payload.get("sub")
