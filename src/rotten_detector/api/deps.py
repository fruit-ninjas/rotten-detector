from typing import Annotated, cast

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from rotten_detector.api import auth
from rotten_detector.api.db.repository import PredictionRepository
from rotten_detector.api.db.session import get_session
from rotten_detector.api.ml import LoadedModel

bearer_scheme = HTTPBearer(auto_error=False)


def get_prediction_repository(
    session: Annotated[Session, Depends(get_session, scope="function")],
) -> PredictionRepository:
    return PredictionRepository(session)


def get_loaded_model(request: Request) -> LoadedModel:
    return cast(LoadedModel, request.app.state.model)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> auth.User:
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Bearer token required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = auth.decode_token(credentials.credentials)
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=401,
            detail="token expired",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=401,
            detail="invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    login = payload.get("sub")
    role = payload.get("role")
    user = auth.users().get(login) if isinstance(login, str) else None
    if user is None or user.role != role:
        raise HTTPException(
            status_code=401,
            detail="unknown user",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def require_admin(
    user: Annotated[auth.User, Depends(get_current_user)],
) -> auth.User:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="admin role required")
    return user
