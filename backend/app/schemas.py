"""Request and response shapes for the REST API."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_serializer, field_validator

from app import validation
from app.timeutil import to_iso


class RegisterIn(BaseModel):
    username: str
    password: str
    display_name: str | None = None

    _username = field_validator("username")(validation.validate_username)
    _password = field_validator("password")(validation.validate_password)

    @field_validator("display_name")
    @classmethod
    def _display_name(cls, value):
        return None if value is None else validation.validate_display_name(value)


class LoginIn(BaseModel):
    username: str
    password: str


class ProfileIn(BaseModel):
    display_name: str
    bio: str = ""

    _display_name = field_validator("display_name")(validation.validate_display_name)
    _bio = field_validator("bio")(validation.validate_bio)


class PasswordIn(BaseModel):
    current_password: str
    new_password: str

    _new_password = field_validator("new_password")(validation.validate_password)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    username: str
    display_name: str
    bio: str
    created_at: datetime

    @field_serializer("created_at")
    def _created_at(self, value: datetime) -> str:
        return to_iso(value)


class AuthOut(BaseModel):
    token: str
    user: UserOut
