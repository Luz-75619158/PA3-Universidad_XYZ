"""Pruebas unitarias de la capa de servicio de cursos"""

from unittest.mock import MagicMock
import pytest

from cursos_api.repository import CursoNotFoundError
from cursos_api.schemas import CursoCreate, CursoResponse, CursoUpdate
from cursos_api.service import CursoService


def _sample_curso(curso_id: int = 1) -> CursoResponse:
    return CursoResponse(
        id=curso_id,
        codigo="SIS-301",
        nombre="Arquitectura de Software",
        creditos=4,
        docente="Dr. Carlos Mendoza",
    )


def test_service_registrar_curso():
    repo = MagicMock()
    expected = _sample_curso()
    repo.create.return_value = expected
    service = CursoService(repo)

    payload = CursoCreate(
        codigo="SIS-301",
        nombre="Arquitectura de Software",
        creditos=4,
        docente="Dr. Carlos Mendoza",
    )
    result = service.registrar_curso(payload)

    assert result == expected
    repo.create.assert_called_once_with(payload)


def test_service_consultar_curso_inexistente():
    repo = MagicMock()
    repo.get_by_id.return_value = None
    service = CursoService(repo)

    with pytest.raises(CursoNotFoundError):
        service.consultar_curso(999)


def test_service_actualizar_sin_datos_falla():
    repo = MagicMock()
    service = CursoService(repo)

    with pytest.raises(ValueError, match="al menos un campo"):
        service.actualizar_curso(1, CursoUpdate())
    repo.update.assert_not_called()


def test_service_eliminar_curso_inexistente():
    repo = MagicMock()
    repo.delete.return_value = False
    service = CursoService(repo)

    with pytest.raises(CursoNotFoundError):
        service.eliminar_curso(123)
