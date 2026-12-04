"""Konfigurasi aplikasi yang dibaca dari file .env."""
import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_DIR / ".env")


def _locate_service_account() -> Path:
    """Cari file service account Firebase secara berurutan."""
    explicit = os.getenv("SERVICE_ACCOUNT_FILE", "").strip()
    if explicit:
        return Path(explicit)

    candidates = (
        PROJECT_DIR / "service-account.json",
        PROJECT_DIR.parent / "notification_sender" / "service-account.json",
    )
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return candidates[0]


class Settings:
    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv("DB_NAME", "kampus_notif")

    ADMIN_API_KEY = os.getenv("ADMIN_API_KEY", "")
    SERVICE_ACCOUNT_FILE = _locate_service_account()

    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", "5000"))

    @classmethod
    def db_options(cls) -> dict:
        return {
            "host": cls.DB_HOST,
            "port": cls.DB_PORT,
            "user": cls.DB_USER,
            "password": cls.DB_PASSWORD,
            "database": cls.DB_NAME,
            "charset": "utf8mb4",
            "autocommit": True,
        }
