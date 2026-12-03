"""Configuración del microservicio de cursos."""

from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Parámetros de configuración cargados desde variables de entorno."""

    service_name: str = "Microservicio de Cursos - UT XYZ"
    service_version: str = "1.0.0"
    db_engine: Literal["postgres", "sqlite"] = "sqlite"

    # PostgreSQL
    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "db_cursos"
    db_user: str = "postgres"
    db_password: str = "postgres"

    # SQLite (modo local / pruebas rápidas)
    sqlite_path: str = "cursos.db"

    model_config = SettingsConfigDict(
        env_prefix="CURSOS_",
        env_file=".env",
        extra="ignore",
    )


def get_settings() -> Settings:
    """Retorna una instancia de configuración."""
    return Settings()
