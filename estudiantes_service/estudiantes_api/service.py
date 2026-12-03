"""Capa de lógica de negocio para el microservicio de estudiantes."""

from typing import Optional

from estudiantes_api.repository import (
    EstudianteNotFoundError,
    EstudianteRepository,
)
from estudiantes_api.schemas import (
    EstudianteCreate,
    EstudianteListResponse,
    EstudianteResponse,
    EstudianteUpdate,
)


class EstudianteService:
    """Operaciones CRUD y las reglas de negocio de estudiantes"""

    def __init__(self, repository: EstudianteRepository) -> None:
        self._repository = repository

    def registrar_estudiante(self, data: EstudianteCreate) -> EstudianteResponse:
        """Registra un nuevo estudiante."""
        return self._repository.create(data)

    def consultar_estudiante(self, estudiante_id: int) -> EstudianteResponse:
        """Obtiene un estudiante por Id o lanza EstudianteNotFoundError."""
        estudiante = self._repository.get_by_id(estudiante_id)
        if estudiante is None:
            raise EstudianteNotFoundError(
                f"Estudiante con id={estudiante_id} no encontrado."
            )
        return estudiante

    def listar_estudiantes(
        self,
        carrera: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> EstudianteListResponse:
        """Lista estudiantes con filtros opcionales y paginación."""
        items, total = self._repository.list_all(
            carrera=carrera,
            search=search,
            limit=limit,
            offset=offset,
        )
        return EstudianteListResponse(
            total=total,
            limit=limit,
            offset=offset,
            items=items,
        )

    def actualizar_estudiante(
        self, estudiante_id: int, data: EstudianteUpdate
    ) -> EstudianteResponse:
        """Actualiza los datos de un estudiante existente."""
        payload = data.model_dump(exclude_unset=True, exclude_none=True)
        if not payload:
            raise ValueError("Debe enviar al menos un campo para actualizar.")
        actualizado = self._repository.update(estudiante_id, data)
        if actualizado is None:
            raise EstudianteNotFoundError(
                f"Estudiante con id={estudiante_id} no encontrado."
            )
        return actualizado

    def eliminar_estudiante(self, estudiante_id: int) -> None:
        """Elimina un estudiante existente o lanza EstudianteNotFoundError."""
        eliminado = self._repository.delete(estudiante_id)
        if not eliminado:
            raise EstudianteNotFoundError(
                f"Estudiante con id={estudiante_id} no encontrado."
            )
