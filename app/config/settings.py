"""
Настройки приложения через Pydantic Settings.
Все конфигурации загружаются из переменных окружения.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator
from typing import Optional
import os


class DatabaseSettings(BaseSettings):
    """Настройки базы данных"""
    database_url: str = Field(default="sqlite:///data/cars.db")
    
    @property
    def sync_database_url(self) -> str:
        return self.database_url.replace("sqlite+aiosqlite://", "sqlite:///")
    
    model_config = SettingsConfigDict(env_prefix="DATABASE_")


class LogSettings(BaseSettings):
    """Настройки логирования"""
    log_level: str = Field(default="INFO")
    log_file: str = Field(default="logs/app.log")
    log_rotation: str = Field(default="10 MB")
    log_retention: str = Field(default="7 days")
    
    @field_validator('log_level')
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in valid_levels:
            raise ValueError(f"Invalid log level: {v}. Must be one of {valid_levels}")
        return v.upper()
    
    model_config = SettingsConfigDict(env_prefix="LOG_")


class AvitoSettings(BaseSettings):
    """Настройки парсера Avito"""
    base_url: str = Field(default="https://www.avito.ru")
    max_pages: int = Field(default=3)
    request_delay: float = Field(default=1.0)
    user_agent: str = Field(default="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
    
    @field_validator('max_pages')
    @classmethod
    def validate_max_pages(cls, v: int) -> int:
        if v < 1 or v > 10:
            raise ValueError("max_pages must be between 1 and 10")
        return v
    
    @field_validator('request_delay')
    @classmethod
    def validate_request_delay(cls, v: float) -> float:
        if v < 0.5:
            raise ValueError("request_delay must be at least 0.5 seconds")
        return v
    
    model_config = SettingsConfigDict(env_prefix="AVITO_")


class AutoRuSettings(BaseSettings):
    """Настройки парсера Auto.ru"""
    base_url: str = Field(default="https://auto.ru")
    use_playwright: bool = Field(default=True)
    request_delay: float = Field(default=2.0)
    
    @field_validator('request_delay')
    @classmethod
    def validate_request_delay(cls, v: float) -> float:
        if v < 1.0:
            raise ValueError("request_delay must be at least 1.0 seconds for Auto.ru")
        return v
    
    model_config = SettingsConfigDict(env_prefix="AUTORU_")


class DromSettings(BaseSettings):
    """Настройки парсера Drom.ru"""
    base_url: str = Field(default="https://drom.ru")
    request_delay: float = Field(default=2.0)
    
    @field_validator('request_delay')
    @classmethod
    def validate_request_delay(cls, v: float) -> float:
        if v < 1.0:
            raise ValueError("request_delay must be at least 1.0 seconds for Drom")
        return v
    
    model_config = SettingsConfigDict(env_prefix="DROM_")


class ScoringSettings(BaseSettings):
    """Настройки скоринга"""
    enabled: bool = Field(default=True)
    min_score_threshold: int = Field(default=50)
    
    @field_validator('min_score_threshold')
    @classmethod
    def validate_min_score_threshold(cls, v: int) -> int:
        if v < 0 or v > 100:
            raise ValueError("min_score_threshold must be between 0 and 100")
        return v
    
    model_config = SettingsConfigDict(env_prefix="SCORING_")


class APISettings(BaseSettings):
    """API настройки"""
    api_key: Optional[str] = Field(default=None)
    
    model_config = SettingsConfigDict(env_prefix="API_")


class Settings(BaseSettings):
    """Основные настройки приложения"""
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    logging: LogSettings = Field(default_factory=LogSettings)
    avito: AvitoSettings = Field(default_factory=AvitoSettings)
    autoru: AutoRuSettings = Field(default_factory=AutoRuSettings)
    drom: DromSettings = Field(default_factory=DromSettings)
    scoring: ScoringSettings = Field(default_factory=ScoringSettings)
    api: APISettings = Field(default_factory=APISettings)
    
    # Project root directory
    project_root: str = Field(default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )


# Глобальный экземпляр настроек
settings = Settings()
