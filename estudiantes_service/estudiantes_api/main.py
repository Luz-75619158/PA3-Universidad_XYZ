"""Punto de entrada FastAPI para el microservicio de estudiantes."""

from typing import Optional
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from estudiantes_api.config import Settings, get_settings
from estudiantes_api.repository import EstudianteRepository, create_repository
from estudiantes_api.router import router as estudiantes_router
from estudiantes_api.service import EstudianteService


def create_app(
    settings: Optional[Settings] = None,
    repository: Optional[EstudianteRepository] = None,
) -> FastAPI:
    """Crea y configura la aplicación FastAPI del microservicio."""
    cfg = settings or get_settings()
    repo = repository or create_repository(cfg)

    application = FastAPI(
        title=cfg.service_name,
        version=cfg.service_version,
        description=(
            "API RESTful independiente para la gestión académica de estudiantes "
            "de la Universidad Tecnológica XYZ."
        ),
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.state.estudiante_service = EstudianteService(repo)
    application.include_router(estudiantes_router)

    @application.get("/health", tags=["Salud"])
    def health_check() -> dict[str, str]:
        """Verifica que el microservicio esté activo."""
        return {
            "status": "ok",
            "service": "estudiantes-service",
            "db_engine": cfg.db_engine,
        }

    return application


app = create_app()
