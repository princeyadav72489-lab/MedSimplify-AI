from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.8-flash"
    # Tried in order when the primary model is overloaded or retired.
    gemini_fallback_models: str = "gemini-3.7-flash,gemini-3.6-flash,gemini-flash-latest"
    database_url: str = f"sqlite:///{(ROOT / 'medsimplify.db').as_posix()}"
    upload_dir: Path = ROOT / "uploads"
    max_upload_mb: int = 10
    tesseract_cmd: str = ""
    ocr_dpi: int = 250

    @property
    def gemini_models(self) -> list[str]:
        fallbacks = [m.strip() for m in self.gemini_fallback_models.split(",") if m.strip()]
        return [self.gemini_model, *(m for m in fallbacks if m != self.gemini_model)]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
