"""Configuration loading for Quant Digest application."""
from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseSettings, Field
from dotenv import load_dotenv


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env."""

    report_to_email: str = Field("your_email@example.com", env="REPORT_TO_EMAIL")
    smtp_host: str = Field("smtp.gmail.com", env="SMTP_HOST")
    smtp_port: int = Field(587, env="SMTP_PORT")
    smtp_username: str = Field("", env="SMTP_USERNAME")
    smtp_password: str = Field("", env="SMTP_PASSWORD")
    news_api_key: str = Field("", env="NEWS_API_KEY")
    max_tickers: int = Field(50, env="MAX_TICKERS")
    universe: Literal["S&P500", "NASDAQ100"] = Field("S&P500", env="UNIVERSE")
    database_path: Path = Field(Path("quant_digest.db"), env="DATABASE_PATH")
    output_dir: Path = Field(Path("output"), env="OUTPUT_DIR")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Ensure .env is loaded before instantiating Settings
load_dotenv()

settings = Settings()
