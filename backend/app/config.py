from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "data"
CORPUS_DIR = DATA_DIR / "corpus"
UPLOADS_DIR = DATA_DIR / "uploads"
DB_PATH = ROOT_DIR / "backend" / "grao_discovery.db"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / "backend" / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "GRAO-Discovery"
    app_version: str = "1.0.0"

    # Free LLM providers
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"

    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1:8b"

    grao_llm_mode: str = "auto"  # auto | gemini | groq | ollama | replay

    # Solver defaults
    horizon_start_hour: int = 8
    horizon_slots: int = 10  # 08:00 to 17:00 inclusive (10 one-hour slots)
    default_site_power_kw: float = 110.0
    solver_timeout_seconds: float = 3.0


settings = Settings()
