from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    model_name: str | None = None
    hf_repo_id: str = "robotomize/resnet18_rot_v1"


@lru_cache
def initialize_settings() -> Settings:
    return Settings()
