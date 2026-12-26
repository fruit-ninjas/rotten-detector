from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field

from rotten_detector.api import auth

router = APIRouter(prefix="/auth", tags=["auth"])


class TokenRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"examples": [{"login": "admin", "password": "secret"}]}
    )

    login: str = Field(examples=["admin"])
    password: str = Field(examples=["secret"])


class TokenResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"access_token": "jwt-token", "token_type": "bearer"}]
        }
    )

    access_token: str
    token_type: str = "bearer"


@router.post(
    "/token",
    response_model=TokenResponse,
    summary="Получить JWT токен по логину и паролю",
    description=(
        "Принимает login и password из переменных окружения и возвращает JWT. "
        "Токен администратора нужен для POST /forward и DELETE /history."
    ),
    responses={
        401: {"description": "Неверный логин или пароль"},
        422: {"description": "В теле запроса нет login или password"},
    },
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
