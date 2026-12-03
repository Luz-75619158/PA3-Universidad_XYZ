"""Pruebas unitarias de esquemas Pydantic para estudiantes."""

import pytest
from pydantic import ValidationError

from estudiantes_api.schemas import EstudianteCreate, EstudianteUpdate


def test_estudiante_create_normaliza_campos():
    est = EstudianteCreate(
        codigo="  EST-2026-010  ",
        nombres="  Ana María  ",
        apellidos="  Gómez Ruiz  ",
        correo="ANA.GOMEZ@UTXYZ.EDU.PE",
        carrera="  Ingeniería de Sistemas  ",
    )
    assert est.codigo == "EST-2026-010"
    assert est.nombres == "Ana María"
    assert est.apellidos == "Gómez Ruiz"
    assert est.correo == "ana.gomez@utxyz.edu.pe"
    assert est.carrera == "Ingeniería de Sistemas"


def test_estudiante_create_rechaza_correo_invalido():
    with pytest.raises(ValidationError):
        EstudianteCreate(
            codigo="EST-2026-011",
            nombres="Carlos",
            apellidos="Pérez",
            correo="correo-sin-arroba",
            carrera="Sistemas",
        )


def test_estudiante_create_rechaza_cadena_en_blanco():
    with pytest.raises(ValidationError):
        EstudianteCreate(
            codigo="   ",
            nombres="Carlos",
            apellidos="Pérez",
            correo="carlos@utxyz.edu.pe",
            carrera="Ingeniería Civil",
        )


def test_estudiante_update_permite_campos_parciales():
    upd = EstudianteUpdate(carrera="  Ciencia de Datos  ")
    dumped = upd.model_dump(exclude_unset=True)
    assert dumped == {"carrera": "Ciencia de Datos"}
