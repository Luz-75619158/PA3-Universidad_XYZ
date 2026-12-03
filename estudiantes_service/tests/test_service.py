"""Pruebas unitarias de la capa de servicio de estudiantes."""

from unittest.mock import MagicMock
import pytest

from estudiantes_api.repository import EstudianteNotFoundError
from estudiantes_api.schemas import (
    EstudianteCreate,
    EstudianteResponse,
    EstudianteUpdate,
)
from estudiantes_api.service import EstudianteService


def _sample_response(est_id: int = 1) -> EstudianteResponse:
    return EstudianteResponse(
        id=est_id,
        codigo="EST-2026-001",
        nombres="Lucía",
        apellidos="Quispe",
        correo="lucia@utxyz.edu.pe",
        carrera="Ingeniería de Sistemas",
    )


def test_service_registrar_delega_en_repositorio():
    repo = MagicMock()
    expected = _sample_response()
    repo.create.return_value = expected
    service = EstudianteService(repo)

    payload = EstudianteCreate(
        codigo="EST-2026-001",
        nombres="Lucía",
        apellidos="Quispe",
        correo="lucia@utxyz.edu.pe",
        carrera="Ingeniería de Sistemas",
    )
    result = service.registrar_estudiante(payload)

    assert result == expected
    repo.create.assert_called_once_with(payload)


def test_service_consultar_lanza_not_found():
    repo = MagicMock()
    repo.get_by_id.return_value = None
    service = EstudianteService(repo)

    with pytest.raises(EstudianteNotFoundError):
        service.consultar_estudiante(999)


def test_service_actualizar_vacio_lanza_value_error():
    repo = MagicMock()
    service = EstudianteService(repo)

    with pytest.raises(ValueError, match="al menos un campo"):
        service.actualizar_estudiante(1, EstudianteUpdate())
    repo.update.assert_not_called()


def test_service_eliminar_inexistente_lanza_not_found():
    repo = MagicMock()
    repo.delete.return_value = False
    service = EstudianteService(repo)

    with pytest.raises(EstudianteNotFoundError):
        service.eliminar_estudiante(404)
