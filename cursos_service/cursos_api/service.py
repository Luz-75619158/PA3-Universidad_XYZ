"""Capa de lógica de negocio para el microservicio de cursos."""

from typing import Optional

from cursos_api.repository import CursoNotFoundError, CursoRepository
from cursos_api.schemas import (
    CursoCreate,
    CursoListResponse,
    CursoResponse,
    CursoUpdate,
)


class CursoService:
    """Operaciones CRUD y reglas de negocio de cursos"""

    def __init__(self, repository: CursoRepository) -> None:
        self._repository = repository

    def registrar_curso(self, data: CursoCreate) -> CursoResponse:
        """Registra un nuevo curso """
        return self._repository.create(data)

    def consultar_curso(self, curso_id: int) -> CursoResponse:
        """Obtiene un curso por Id o lanza CursoNotFoundError."""
        curso = self._repository.get_by_id(curso_id)
        if curso is None:
            raise CursoNotFoundError(f"Curso con id={curso_id} no encontrado.")
        return curso

    def listar_cursos(
        self,
        docente: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> CursoListResponse:
        """Lista cursos con filtros opcionales y paginación."""
        items, total = self._repository.list_all(
            docente=docente,
            search=search,
            limit=limit,
            offset=offset,
        )
        return CursoListResponse(
            total=total,
            limit=limit,
            offset=offset,
            items=items,
        )

    def actualizar_curso(self, curso_id: int, data: CursoUpdate) -> CursoResponse:
        """Actualiza los datos de un curso existente"""
        payload = data.model_dump(exclude_unset=True, exclude_none=True)
        if not payload:
            raise ValueError("Debe enviar al menos un campo para actualizar.")

        actualizado = self._repository.update(curso_id, data)
        if actualizado is None:
            raise CursoNotFoundError(f"Curso con id={curso_id} no encontrado.")
        return actualizado

    def eliminar_curso(self, curso_id: int) -> None:
        """Elimina un curso o lanza CursoNotFoundError."""
        eliminado = self._repository.delete(curso_id)
        if not eliminado:
            raise CursoNotFoundError(f"Curso con id={curso_id} no encontrado.")
