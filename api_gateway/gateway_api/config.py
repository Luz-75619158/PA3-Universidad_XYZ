"""Configuración del API Gateway."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """URLs de los microservicios"""

    service_name: str = "API Gateway Académico - UT XYZ"
    service_version: str = "1.0.0"
    estudiantes_service_url: str = "http://localhost:8001"
    cursos_service_url: str = "http://localhost:8002"
    request_timeout_seconds: float = 10.0

    model_config = SettingsConfigDict(
        env_prefix="GATEWAY_",
        env_file=".env",
        extra="ignore",
    )


def get_settings() -> Settings:
    """Retorna la configuración del gateway."""
    return Settings()
