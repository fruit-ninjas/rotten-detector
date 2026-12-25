import time
from dataclasses import dataclass
from typing import Literal

import jwt

from rotten_detector.api.config import Settings, initialize_settings

Role = Literal["viewer", "admin"]


@dataclass(frozen=True)
class User:
    login: str
    password: str
    role: Role


def users(settings: Settings | None = None) -> dict[str, User]:
    settings = settings or initialize_settings()
    known = {
        settings.admin_username: User(
            login=settings.admin_username,
            password=settings.admin_password,
            role="admin",
        ),
        settings.viewer_username: User(
            login=settings.viewer_username,
            password=settings.viewer_password,
            role="viewer",
        ),
    }
    if settings.viewer_username == settings.admin_username:
        del known[settings.viewer_username]
    return known


def authenticate(
    login: str, password: str, settings: Settings | None = None
) -> User | None:
    user = users(settings).get(login)
    if user is None or user.password != password:
        return None
    return user


def create_access_token(user: User, settings: Settings | None = None) -> str:
    settings = settings or initialize_settings()
    now = int(time.time())
    payload = {
        "sub": user.login,
        "role": user.role,
        "iat": now,
        "exp": now + settings.jwt_expire_minutes * 60,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_token(token: str, settings: Settings | None = None) -> dict[str, object]:
    settings = settings or initialize_settings()
    return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
