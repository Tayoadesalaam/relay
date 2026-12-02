"""User accounts: create, look up, sign in, edit profile."""
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import User
from app.security import hash_password, verify_password


class UsernameTaken(Exception):
    pass


class InvalidCredentials(Exception):
    pass


def get_by_username(db: Session, username: str) -> User | None:
    """Case-insensitive lookup."""
    return db.scalar(select(User).where(func.lower(User.username) == username.lower()))


def create_user(db: Session, username: str, password: str, display_name: str | None = None) -> User:
    if get_by_username(db, username):
        raise UsernameTaken()
    user = User(
        username=username,
        password_hash=hash_password(password),
        display_name=display_name or username,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # someone registered the same name a moment ago
        db.rollback()
        raise UsernameTaken()
    return user


def authenticate(db: Session, username: str, password: str) -> User:
    user = get_by_username(db, username)
    if not user or not verify_password(password, user.password_hash):
        raise InvalidCredentials()
    return user


def update_profile(db: Session, user: User, display_name: str, bio: str) -> User:
    user.display_name = display_name
    user.bio = bio
    db.add(user)
    db.commit()
    return user


def change_password(db: Session, user: User, current: str, new: str) -> None:
    if not verify_password(current, user.password_hash):
        raise InvalidCredentials()
    user.password_hash = hash_password(new)
    db.add(user)
    db.commit()


def is_registered(db: Session, username: str) -> bool:
    return get_by_username(db, username) is not None
