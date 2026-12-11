"""配置：项目根目录、数据库、LLM。"""
from __future__ import annotations

import pathlib

from dotenv import load_dotenv

ROOT = pathlib.Path(__file__).resolve().parents[3]
load_dotenv(ROOT / ".env")

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(ROOT / ".env"), extra="ignore")

    APP_NAME: str = "鲲鹏创新人才培养平台"
    DATABASE_URL: str = f"sqlite:///{(ROOT / 'db' / 'kunpeng.db').as_posix()}"
    SECRET_KEY: str = "dev-secret-change-me"
    TOKEN_TTL_MINUTES: int = 10080
    LLM_API_KEY: str = ""
    LLM_BASE_URL: str = "https://api.deepseek.com"
    LLM_MODEL: str = "deepseek-chat"


settings = Settings()
