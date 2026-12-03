"""Endpoints RESTful para el microservicio de estudiantes."""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from estudiantes_api.repository import (
    EstudianteConflictError,
    EstudianteNotFoundError,
)
from estudiantes_api.schemas import (
    EstudianteCreate,
    EstudianteListResponse,
    EstudianteResponse,
    EstudianteUpdate,
)
from estudiantes_api.service import EstudianteService

router = APIRouter(prefix="/api/v1/estudiantes", tags=["Estudiantes"])


def get_service(request: Request) -> EstudianteService:
    """Inyecta el servicio almacenado en el estado de la aplicación."""
    return request.app.state.estudiante_service


@router.post(
    "",
    response_model=EstudianteResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar estudiante",
    description="Registra un nuevo estudiante validando código y correo únicos.",
)
def registrar_estudiante(
    payload: EstudianteCreate,
    service: EstudianteService = Depends(get_service),
) -> EstudianteResponse:
    try:
        return service.registrar_estudiante(payload)
    except EstudianteConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc


@router.get(
    "",
    response_model=EstudianteListResponse,
    status_code=status.HTTP_200_OK,
    summary="Listar estudiantes",
    description="Lista estudiantes registrados con paginación y filtros opcionales.",
)
def listar_estudiantes(
    carrera: Optional[str] = Query(None, description="Filtrar por carrera exacta"),
    search: Optional[str] = Query(
        None, description="Buscar por código, nombres, apellidos o correo"
    ),
    limit: int = Query(50, ge=1, le=100, description="Máximo de registros"),
    offset: int = Query(0, ge=0, description="Desplazamiento"),
    service: EstudianteService = Depends(get_service),
) -> EstudianteListResponse:
    return service.listar_estudiantes(
        carrera=carrera, search=search, limit=limit, offset=offset
    )


@router.get(
    "/{estudiante_id}",
    response_model=EstudianteResponse,
    status_code=status.HTTP_200_OK,
    summary="Consultar estudiante",
    description="Obtiene el detalle de un estudiante a partir de su ID.",
)
def consultar_estudiante(
    estudiante_id: int,
    service: EstudianteService = Depends(get_service),
) -> EstudianteResponse:
    try:
        return service.consultar_estudiante(estudiante_id)
    except EstudianteNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc


@router.put(
    "/{estudiante_id}",
    response_model=EstudianteResponse,
    status_code=status.HTTP_200_OK,
    summary="Actualizar estudiante",
    description="Actualiza los datos de un estudiante existente.",
)
def actualizar_estudiante(
    estudiante_id: int,
    payload: EstudianteUpdate,
    service: EstudianteService = Depends(get_service),
) -> EstudianteResponse:
    try:
        return service.actualizar_estudiante(estudiante_id, payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc
    except EstudianteNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    except EstudianteConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc


@router.delete(
    "/{estudiante_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar estudiante",
    description="Elimina un estudiante existente por su ID.",
)
def eliminar_estudiante(
    estudiante_id: int,
    service: EstudianteService = Depends(get_service),
) -> None:
    try:
        service.eliminar_estudiante(estudiante_id)
    except EstudianteNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
