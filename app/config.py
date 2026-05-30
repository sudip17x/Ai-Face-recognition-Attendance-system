"""
AI Face Recognition Attendance System
Configuration Management
"""

from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Optional


class Settings(BaseSettings):
    # Application
    app_name: str = "AI Face Recognition Attendance System"
    app_version: str = "1.0.0"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    app_reload: bool = True
    debug: bool = False

    # ── Database ─────────────────────────────────────────────
    # Individual components (used by health checks / logs)
    mysql_host: str = "localhost"
    mysql_port: int = 3306
    mysql_database: str = "attendance_system"
    mysql_user: str = "root"
    mysql_root_password: str  # Required — no default

    # Full DSN — override in .env if needed; otherwise built from components
    database_url: Optional[str] = None

    def get_database_url(self) -> str:
        """Return DATABASE_URL from .env or build it from individual components."""
        if self.database_url:
            return self.database_url
        return (
            f"mysql+mysqlconnector://{self.mysql_user}:{self.mysql_root_password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_database}"
        )

    # ── JWT — no insecure defaults ────────────────────────
    secret_key: str  # Required — no default
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 480

    # ── Default Admin — no insecure defaults ────────────────
    admin_username: str = "admin"
    admin_password: str  # Required — no default
    admin_email: str = "admin@company.com"

    # ── Storage ──────────────────────────────────
    images_dir: str = "images"
    static_dir: str = "static"

    # ── Face Recognition ─────────────────────────────
    face_tolerance: float = 0.5
    min_face_confidence: float = 0.6

    # ── Attendance Rules ────────────────────────────
    work_start_time: str = "09:00"
    late_threshold_minutes: int = 15

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
