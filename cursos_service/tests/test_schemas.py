"""Pruebas unitarias de esquemas Pydantic para cursos."""

import pytest
from pydantic import ValidationError

from cursos_api.schemas import CursoCreate, CursoUpdate


def test_curso_create_normaliza_campos():
    curso = CursoCreate(
        codigo="  sis-301 ",
        nombre="  Arquitectura de Software  ",
        creditos=4,
        docente="  Dr. Carlos Mendoza  ",
    )
    assert curso.codigo == "SIS-301"
    assert curso.nombre == "Arquitectura de Software"
    assert curso.creditos == 4
    assert curso.docente == "Dr. Carlos Mendoza"


@pytest.mark.parametrize("creditos_invalidos", [0, -1, 13])
def test_curso_create_rechaza_creditos_fuera_de_rango(creditos_invalidos: int):
    with pytest.raises(ValidationError):
        CursoCreate(
            codigo="SIS-101",
            nombre="Algoritmos",
            creditos=creditos_invalidos,
            docente="Prof. Pérez",
        )


def test_curso_create_rechaza_nombre_en_blanco():
    with pytest.raises(ValidationError):
        CursoCreate(
            codigo="SIS-102",
            nombre="   ",
            creditos=3,
            docente="Prof. Pérez",
        )


def test_curso_update_permite_campos_parciales():
    upd = CursoUpdate(creditos=5)
    assert upd.model_dump(exclude_unset=True) == {"creditos": 5}
