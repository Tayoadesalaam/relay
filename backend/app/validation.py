"""Input rules for usernames, passwords and messages. Used by the REST API and the chat server."""
import re

from app.errors import ChatError

USERNAME_PATTERN = re.compile(r"[A-Za-z0-9_]{3,20}")
MAX_TEXT_LENGTH = 1000
MAX_DISPLAY_NAME_LENGTH = 40
MAX_BIO_LENGTH = 160


def validate_username(value) -> str:
    if not isinstance(value, str) or not USERNAME_PATTERN.fullmatch(value):
        raise ChatError(
            "invalid_username",
            "Username must be 3 to 20 characters: letters, numbers or underscores.",
        )
    return value


def validate_text(value) -> str:
    if not isinstance(value, str):
        raise ChatError("invalid_text", "Message text must be a string.")
    value = value.strip()
    if not value:
        raise ChatError("invalid_text", "Message cannot be empty.")
    if len(value) > MAX_TEXT_LENGTH:
        raise ChatError("invalid_text", f"Message is longer than {MAX_TEXT_LENGTH} characters.")
    return value


def validate_password(value) -> str:
    # bcrypt only reads the first 72 bytes, so longer passwords are rejected instead of silently cut.
    if not isinstance(value, str) or len(value) < 8 or len(value.encode()) > 72:
        raise ChatError("invalid_password", "Password must be 8 to 72 characters.")
    return value


def validate_display_name(value) -> str:
    if not isinstance(value, str):
        raise ChatError("invalid_name", "Name must be text.")
    value = value.strip()
    if not value or len(value) > MAX_DISPLAY_NAME_LENGTH:
        raise ChatError("invalid_name", f"Name must be 1 to {MAX_DISPLAY_NAME_LENGTH} characters.")
    return value


def validate_bio(value) -> str:
    if not isinstance(value, str):
        raise ChatError("invalid_bio", "Bio must be text.")
    value = value.strip()
    if len(value) > MAX_BIO_LENGTH:
        raise ChatError("invalid_bio", f"Bio must be at most {MAX_BIO_LENGTH} characters.")
    return value
