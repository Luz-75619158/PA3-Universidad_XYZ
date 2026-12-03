"""Punto de entrada FastAPI para el microservicio de cursos."""

from typing import Optional
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from cursos_api.config import Settings, get_settings
from cursos_api.repository import CursoRepository, create_repository
from cursos_api.router import router as cursos_router
from cursos_api.service import CursoService


def create_app(
    settings: Optional[Settings] = None,
    repository: Optional[CursoRepository] = None,
) -> FastAPI:
    """Crea y configura la aplicación FastAPI del microservicio."""
    cfg = settings or get_settings()
    repo = repository or create_repository(cfg)

    application = FastAPI(
        title=cfg.service_name,
        version=cfg.service_version,
        description=(
            "API RESTful independiente para la gestión académica de cursos "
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

    application.state.curso_service = CursoService(repo)
    application.include_router(cursos_router)

    @application.get("/health", tags=["Salud"])
    def health_check() -> dict[str, str]:
        """Verifica que el microservicio esté activo."""
        return {
            "status": "ok",
            "service": "cursos-service",
            "db_engine": cfg.db_engine,
        }

    return application


app = create_app()
