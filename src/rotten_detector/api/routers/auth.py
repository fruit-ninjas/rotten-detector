from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from rotten_detector.api import auth

router = APIRouter(prefix="/auth", tags=["auth"])


class TokenRequest(BaseModel):
    login: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


@router.post(
    "/token",
    response_model=TokenResponse,
    summary="Получить JWT токен по логину и паролю",
    responses={401: {"description": "Неверный логин или пароль"}},
)
def issue_token(payload: TokenRequest) -> TokenResponse:
    user = auth.authenticate(payload.login, payload.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return TokenResponse(access_token=auth.create_access_token(user))
