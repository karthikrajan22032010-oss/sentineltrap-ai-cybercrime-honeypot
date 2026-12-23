"""Environment configuration for SentinelTrap AI (100% Local / Sovereign)."""

from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Settings:
    """Centralized runtime settings loaded from environment variables."""

    APP_NAME: str = "SentinelTrap AI"
    APP_SUBTITLE: str = "TN Police Cyber Crime Wing — Agentic Interactive Honeypot Platform"
    APP_VERSION: str = "1.0.0"
    BASE_DIR: Path = BASE_DIR
    DATA_DIR: Path = BASE_DIR / "data"

    # Local Ollama Inference (no external cloud calls)
    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "llama3")
    OLLAMA_TIMEOUT: float = float(os.getenv("OLLAMA_TIMEOUT", "20"))
    ENABLE_LLM_EXTRACTION_FALLBACK: bool = (
        os.getenv("ENABLE_LLM_EXTRACTION_FALLBACK", "true").lower() == "true"
    )

    # Storage paths
    _raw_db_path: str = os.getenv("DB_PATH", "data/sentineltrap.db")
    DB_PATH: Path = (
        Path(_raw_db_path)
        if Path(_raw_db_path).is_absolute()
        else (BASE_DIR / _raw_db_path)
    )
    _raw_exports_dir: str = os.getenv("EXPORTS_DIR", "exports")
    EXPORTS_DIR: Path = (
        Path(_raw_exports_dir)
        if Path(_raw_exports_dir).is_absolute()
        else (BASE_DIR / _raw_exports_dir)
    )
    LEGAL_RULES_PATH: Path = BASE_DIR / "data" / "legal_rules.json"
    SAMPLE_SCAMS_PATH: Path = BASE_DIR / "data" / "sample_scams.json"

    # Server
    API_HOST: str = os.getenv("API_HOST", "127.0.0.1")
    API_PORT: int = int(os.getenv("API_PORT", "8000"))
    BACKEND_URL: str = os.getenv("BACKEND_URL", f"http://{API_HOST}:{API_PORT}").rstrip("/")

    # Optional Telegram Bot Adapter
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()

    # Demo Seeding
    AUTO_SEED_DEMO_DATA: bool = os.getenv("AUTO_SEED_DEMO_DATA", "false").lower() == "true"

    # Simulated RBAC defaults
    DEFAULT_OFFICER_NAME: str = os.getenv("DEFAULT_OFFICER_NAME", "Inspector K. Aravind")
    DEFAULT_OFFICER_ROLE: str = os.getenv(
        "DEFAULT_OFFICER_ROLE", "Investigation Officer (Cyber Crime Wing)"
    )


settings = Settings()
