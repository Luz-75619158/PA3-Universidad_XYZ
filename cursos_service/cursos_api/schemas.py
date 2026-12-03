"""Esquemas Pydantic para validación y serialización de cursos"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator


def _strip_and_validate(value: str, field_name: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"El campo '{field_name}' no puede estar vacío.")
    return cleaned


class CursoBase(BaseModel):
    """Campos base de un curso"""

    codigo: str = Field(
        ...,
        min_length=3,
        max_length=20,
        description="Código único del curso",
        examples=["SIS-301"],
    )
    nombre: str = Field(
        ...,
        min_length=3,
        max_length=150,
        description="Nombre del curso",
        examples=["Arquitectura de Software"],
    )
    creditos: int = Field(
        ...,
        ge=1,
        le=12,
        description="Número de créditos académicos (entre 1 y 12)",
        examples=[4],
    )
    docente: str = Field(
        ...,
        min_length=3,
        max_length=150,
        description="Docente responsable del curso",
        examples=["Dr. Carlos Mendoza Villa"],
    )

    @field_validator("codigo")
    @classmethod
    def normalize_codigo(cls, value: str) -> str:
        return _strip_and_validate(value, "codigo").upper()

    @field_validator("nombre", "docente")
    @classmethod
    def validate_non_empty_strings(cls, value: str, info) -> str:
        return _strip_and_validate(value, info.field_name)


class CursoCreate(CursoBase):
    """Esquema para registrar un nuevo curso."""


class CursoUpdate(BaseModel):
    """Esquema para actualizar un curso."""

    codigo: Optional[str] = Field(None, min_length=3, max_length=20)
    nombre: Optional[str] = Field(None, min_length=3, max_length=150)
    creditos: Optional[int] = Field(None, ge=1, le=12)
    docente: Optional[str] = Field(None, min_length=3, max_length=150)

    @field_validator("codigo")
    @classmethod
    def normalize_optional_codigo(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        return _strip_and_validate(value, "codigo").upper()

    @field_validator("nombre", "docente")
    @classmethod
    def validate_optional_strings(cls, value: Optional[str], info) -> Optional[str]:
        if value is None:
            return None
        return _strip_and_validate(value, info.field_name)


class CursoResponse(CursoBase):
    """Esquema de respuesta de un curso"""

    id: int = Field(..., description="Identificador único del curso")
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class CursoListResponse(BaseModel):
    """Respuesta paginada al listar cursos"""

    total: int = Field(..., description="Cantidad total de cursos que coinciden")
    limit: int = Field(..., description="Límite de registros por página")
    offset: int = Field(..., description="Desplazamiento aplicado")
    items: list[CursoResponse]
