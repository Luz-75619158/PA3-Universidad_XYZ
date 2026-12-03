"""Esquemas Pydantic para validación y serialización de estudiantes."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


def _strip_and_validate(value: str, field_name: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"El campo '{field_name}' no puede estar vacío.")
    return cleaned


class EstudianteBase(BaseModel):
    """Campos base de un estudiante."""

    codigo: str = Field(
        ...,
        min_length=3,
        max_length=20,
        description="Código único del estudiante",
        examples=["EST-2026-001"],
    )
    nombres: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Nombres del estudiante",
        examples=["Lucía Fernanda"],
    )
    apellidos: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Apellidos del estudiante",
        examples=["Quispe Mendoza"],
    )
    correo: EmailStr = Field(
        ...,
        description="Correo institucional o personal del estudiante",
        examples=["lucia.quispe@utxyz.edu.pe"],
    )
    carrera: str = Field(
        ...,
        min_length=3,
        max_length=120,
        description="Carrera profesional del estudiante",
        examples=["Ingeniería de Sistemas"],
    )

    @field_validator("codigo", "nombres", "apellidos", "carrera")
    @classmethod
    def validate_non_empty_strings(cls, value: str, info) -> str:
        return _strip_and_validate(value, info.field_name)

    @field_validator("correo")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class EstudianteCreate(EstudianteBase):
    """Esquema para que se registre un nuevo estudiante."""


class EstudianteUpdate(BaseModel):
    """Esquema para la actualizacion parcial o total de un estudiante."""

    codigo: Optional[str] = Field(None, min_length=3, max_length=20)
    nombres: Optional[str] = Field(None, min_length=2, max_length=100)
    apellidos: Optional[str] = Field(None, min_length=2, max_length=100)
    correo: Optional[EmailStr] = None
    carrera: Optional[str] = Field(None, min_length=3, max_length=120)

    @field_validator("codigo", "nombres", "apellidos", "carrera")
    @classmethod
    def validate_optional_strings(cls, value: Optional[str], info) -> Optional[str]:
        if value is None:
            return None
        return _strip_and_validate(value, info.field_name)

    @field_validator("correo")
    @classmethod
    def normalize_optional_email(cls, value: Optional[EmailStr]) -> Optional[str]:
        if value is None:
            return None
        return str(value).strip().lower()


class EstudianteResponse(EstudianteBase):
    """Esquema de respuesta de un estudiante."""

    id: int = Field(..., description="Identificador único del estudiante")
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class EstudianteListResponse(BaseModel):
    """Respuesta paginada al listar estudiantes."""

    total: int = Field(..., description="Cantidad total de estudiantes que coinciden")
    limit: int = Field(..., description="Límite de registros por página")
    offset: int = Field(..., description="Desplazamiento aplicado")
    items: list[EstudianteResponse]
