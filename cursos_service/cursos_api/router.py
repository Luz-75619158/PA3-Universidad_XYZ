"""Endpoints RESTful para el microservicio de cursos."""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from cursos_api.repository import CursoConflictError, CursoNotFoundError
from cursos_api.schemas import (
    CursoCreate,
    CursoListResponse,
    CursoResponse,
    CursoUpdate,
)
from cursos_api.service import CursoService

router = APIRouter(prefix="/api/v1/cursos", tags=["Cursos"])


def get_service(request: Request) -> CursoService:
    """Inyecta el servicio almacenado en el estado de la aplicación."""
    return request.app.state.curso_service


@router.post(
    "",
    response_model=CursoResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar curso",
    description="Registra un nuevo curso académico validando código único.",
)
def registrar_curso(
    payload: CursoCreate,
    service: CursoService = Depends(get_service),
) -> CursoResponse:
    try:
        return service.registrar_curso(payload)
    except CursoConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc


@router.get(
    "",
    response_model=CursoListResponse,
    status_code=status.HTTP_200_OK,
    summary="Listar cursos",
    description="Lista cursos registrados con paginación y filtros opcionales.",
)
def listar_cursos(
    docente: Optional[str] = Query(None, description="Filtrar por nombre de docente"),
    search: Optional[str] = Query(
        None, description="Buscar por código, nombre o docente"
    ),
    limit: int = Query(50, ge=1, le=100, description="Máximo de registros"),
    offset: int = Query(0, ge=0, description="Desplazamiento"),
    service: CursoService = Depends(get_service),
) -> CursoListResponse:
    return service.listar_cursos(
        docente=docente, search=search, limit=limit, offset=offset
    )


@router.get(
    "/{curso_id}",
    response_model=CursoResponse,
    status_code=status.HTTP_200_OK,
    summary="Consultar curso",
    description="Obtiene el detalle de un curso a partir de su ID.",
)
def consultar_curso(
    curso_id: int,
    service: CursoService = Depends(get_service),
) -> CursoResponse:
    try:
        return service.consultar_curso(curso_id)
    except CursoNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc


@router.put(
    "/{curso_id}",
    response_model=CursoResponse,
    status_code=status.HTTP_200_OK,
    summary="Actualizar curso",
    description="Actualiza los datos de un curso existente.",
)
def actualizar_curso(
    curso_id: int,
    payload: CursoUpdate,
    service: CursoService = Depends(get_service),
) -> CursoResponse:
    try:
        return service.actualizar_curso(curso_id, payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc
    except CursoNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    except CursoConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc


@router.delete(
    "/{curso_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar curso",
    description="Elimina un curso existente por su ID.",
)
def eliminar_curso(
    curso_id: int,
    service: CursoService = Depends(get_service),
) -> None:
    try:
        service.eliminar_curso(curso_id)
    except CursoNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
