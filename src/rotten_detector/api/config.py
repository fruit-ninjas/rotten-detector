from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    model_name: str | None = None
    hf_repo_id: str = "robotomize/resnet18_rot_v1"

    admin_username: str
    admin_password: str
    viewer_username: str
    viewer_password: str

    jwt_secret: str
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60


@lru_cache
def initialize_settings() -> Settings:
    return Settings()
