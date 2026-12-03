"""Capa de acceso a datos para estudiantes (PostgreSQL con SP y tambien SQLite)"""

from abc import ABC, abstractmethod
from contextlib import contextmanager
import sqlite3
import threading
from typing import Iterator, Optional

from estudiantes_api.config import Settings
from estudiantes_api.schemas import (
    EstudianteCreate,
    EstudianteResponse,
    EstudianteUpdate,
)


class EstudianteNotFoundError(Exception):
    """Se lanza cuando no existe el estudiante solicitado."""


class EstudianteConflictError(Exception):
    """Se lanza cuando hay conflicto de unicidad (código o correo duplicado)."""


class EstudianteRepository(ABC):
    """clase abstracta para persistencia de estudiantes."""

    @abstractmethod
    def create(self, data: EstudianteCreate) -> EstudianteResponse:
        """Registra un estudiante y tambien devuelve el registro creado."""

    @abstractmethod
    def get_by_id(self, estudiante_id: int) -> Optional[EstudianteResponse]:
        """Obtiene un estudiante por su Id"""

    @abstractmethod
    def list_all(
        self,
        carrera: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[EstudianteResponse], int]:
        """Lista estudiantes paginados y filtrados junto al total"""

    @abstractmethod
    def update(
        self, estudiante_id: int, data: EstudianteUpdate
    ) -> Optional[EstudianteResponse]:
        """Actualiza un estudiante que existe y retorna el registro actualizado"""

    @abstractmethod
    def delete(self, estudiante_id: int) -> bool:
        """Elimina un estudiante por su Id. Retorna True si existía."""


class PostgresEstudianteRepository(EstudianteRepository):
    """Repositorio PostgreSQL que invoca procedimientos y funciones almacenadas"""

    def __init__(self, settings: Settings) -> None:
        self._dsn = (
            f"host={settings.db_host} port={settings.db_port} "
            f"dbname={settings.db_name} user={settings.db_user} "
            f"password={settings.db_password}"
        )

    @contextmanager
    def _connection(self):
        import psycopg2
        from psycopg2.extras import RealDictCursor

        conn = psycopg2.connect(self._dsn)
        try:
            yield conn, conn.cursor(cursor_factory=RealDictCursor)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    @staticmethod
    def _to_response(row: dict) -> EstudianteResponse:
        return EstudianteResponse(**row)

    def create(self, data: EstudianteCreate) -> EstudianteResponse:
        import psycopg2

        try:
            with self._connection() as (_, cur):
                cur.execute(
                    "CALL sp_registrar_estudiante(%s, %s, %s, %s, %s, NULL)",
                    (
                        data.codigo,
                        data.nombres,
                        data.apellidos,
                        data.correo,
                        data.carrera,
                    ),
                )
                result = cur.fetchone()
                new_id = result["p_id"]
                cur.execute("SELECT * FROM fn_consultar_estudiante(%s)", (new_id,))
                row = cur.fetchone()
                return self._to_response(row)
        except psycopg2.IntegrityError as exc:
            raise EstudianteConflictError(
                "Ya existe un estudiante con ese código o correo."
            ) from exc

    def get_by_id(self, estudiante_id: int) -> Optional[EstudianteResponse]:
        with self._connection() as (_, cur):
            cur.execute("SELECT * FROM fn_consultar_estudiante(%s)", (estudiante_id,))
            row = cur.fetchone()
            return self._to_response(row) if row else None

    def list_all(
        self,
        carrera: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[EstudianteResponse], int]:
        with self._connection() as (_, cur):
            cur.execute(
                "SELECT * FROM fn_listar_estudiantes(%s, %s, %s, %s)",
                (carrera, search, limit, offset),
            )
            rows = cur.fetchall()

            cur.execute(
                """
                SELECT COUNT(*) AS total
                FROM estudiantes
                WHERE (%s IS NULL OR LOWER(carrera) = LOWER(TRIM(%s)))
                  AND (
                      %s IS NULL
                      OR codigo ILIKE '%%' || TRIM(%s) || '%%'
                      OR nombres ILIKE '%%' || TRIM(%s) || '%%'
                      OR apellidos ILIKE '%%' || TRIM(%s) || '%%'
                      OR correo ILIKE '%%' || TRIM(%s) || '%%'
                  )
                """,
                (carrera, carrera, search, search, search, search, search),
            )
            total = cur.fetchone()["total"]
            return [self._to_response(r) for r in rows], total

    def update(
        self, estudiante_id: int, data: EstudianteUpdate
    ) -> Optional[EstudianteResponse]:
        import psycopg2

        try:
            with self._connection() as (_, cur):
                cur.execute(
                    "CALL sp_actualizar_estudiante(%s, %s, %s, %s, %s, %s, NULL)",
                    (
                        estudiante_id,
                        data.codigo,
                        data.nombres,
                        data.apellidos,
                        data.correo,
                        data.carrera,
                    ),
                )
                updated = cur.fetchone()["p_actualizado"]
                if not updated:
                    return None
                cur.execute(
                    "SELECT * FROM fn_consultar_estudiante(%s)", (estudiante_id,)
                )
                row = cur.fetchone()
                return self._to_response(row) if row else None
        except psycopg2.IntegrityError as exc:
            raise EstudianteConflictError(
                "Ya existe otro estudiante con ese código o correo."
            ) from exc

    def delete(self, estudiante_id: int) -> bool:
        with self._connection() as (_, cur):
            cur.execute("CALL sp_eliminar_estudiante(%s, NULL)", (estudiante_id,))
            return bool(cur.fetchone()["p_eliminado"])


class SQLiteEstudianteRepository(EstudianteRepository):
    """Repositorio SQLite para ejecución local rápida y pruebas de integración."""

    def __init__(self, db_path: str = "estudiantes.db") -> None:
        self._db_path = db_path
        self._lock = threading.Lock()
        self._shared_conn: Optional[sqlite3.Connection] = None
        if db_path == ":memory:":
            self._shared_conn = sqlite3.connect(":memory:", check_same_thread=False)
            self._shared_conn.row_factory = sqlite3.Row
        self._init_schema()

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            if self._shared_conn is not None:
                conn = self._shared_conn
                close_after = False
            else:
                conn = sqlite3.connect(self._db_path, check_same_thread=False)
                conn.row_factory = sqlite3.Row
                close_after = True
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                if close_after:
                    conn.close()

    def _init_schema(self) -> None:
        with self._connection() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS estudiantes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    codigo TEXT NOT NULL UNIQUE,
                    nombres TEXT NOT NULL,
                    apellidos TEXT NOT NULL,
                    correo TEXT NOT NULL UNIQUE,
                    carrera TEXT NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                );
                CREATE INDEX IF NOT EXISTS idx_estudiantes_codigo ON estudiantes (codigo);
                CREATE INDEX IF NOT EXISTS idx_estudiantes_correo ON estudiantes (correo);
                CREATE INDEX IF NOT EXISTS idx_estudiantes_carrera ON estudiantes (carrera);
                """
            )

    @staticmethod
    def _to_response(row: sqlite3.Row) -> EstudianteResponse:
        return EstudianteResponse(**dict(row))

    def create(self, data: EstudianteCreate) -> EstudianteResponse:
        try:
            with self._connection() as conn:
                cur = conn.execute(
                    """
                    INSERT INTO estudiantes (codigo, nombres, apellidos, correo, carrera)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        data.codigo,
                        data.nombres,
                        data.apellidos,
                        data.correo,
                        data.carrera,
                    ),
                )
                row = conn.execute(
                    "SELECT * FROM estudiantes WHERE id = ?", (cur.lastrowid,)
                ).fetchone()
                return self._to_response(row)
        except sqlite3.IntegrityError as exc:
            raise EstudianteConflictError(
                "Ya existe un estudiante con ese código o correo."
            ) from exc

    def get_by_id(self, estudiante_id: int) -> Optional[EstudianteResponse]:
        with self._connection() as conn:
            row = conn.execute(
                "SELECT * FROM estudiantes WHERE id = ?", (estudiante_id,)
            ).fetchone()
            return self._to_response(row) if row else None

    def list_all(
        self,
        carrera: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[EstudianteResponse], int]:
        clauses: list[str] = []
        params: list[object] = []
        if carrera:
            clauses.append("LOWER(carrera) = LOWER(?)")
            params.append(carrera.strip())
        if search:
            term = f"%{search.strip()}%"
            clauses.append(
                "(codigo LIKE ? OR nombres LIKE ? OR apellidos LIKE ? OR correo LIKE ?)"
            )
            params.extend([term, term, term, term])

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._connection() as conn:
            total = conn.execute(
                f"SELECT COUNT(*) FROM estudiantes {where_sql}", params
            ).fetchone()[0]
            rows = conn.execute(
                f"""
                SELECT * FROM estudiantes
                {where_sql}
                ORDER BY id ASC
                LIMIT ? OFFSET ?
                """,
                [*params, limit, offset],
            ).fetchall()
            return [self._to_response(r) for r in rows], total

    def update(
        self, estudiante_id: int, data: EstudianteUpdate
    ) -> Optional[EstudianteResponse]:
        updates = data.model_dump(exclude_unset=True, exclude_none=True)
        if not updates:
            return self.get_by_id(estudiante_id)

        set_parts = [f"{col} = ?" for col in updates]
        set_parts.append("updated_at = CURRENT_TIMESTAMP")
        params = [*updates.values(), estudiante_id]
        try:
            with self._connection() as conn:
                cur = conn.execute(
                    f"UPDATE estudiantes SET {', '.join(set_parts)} WHERE id = ?",
                    params,
                )
                if cur.rowcount == 0:
                    return None
                row = conn.execute(
                    "SELECT * FROM estudiantes WHERE id = ?", (estudiante_id,)
                ).fetchone()
                return self._to_response(row) if row else None
        except sqlite3.IntegrityError as exc:
            raise EstudianteConflictError(
                "Ya existe otro estudiante con ese código o correo."
            ) from exc

    def delete(self, estudiante_id: int) -> bool:
        with self._connection() as conn:
            cur = conn.execute(
                "DELETE FROM estudiantes WHERE id = ?", (estudiante_id,)
            )
            return cur.rowcount > 0


def create_repository(settings: Settings) -> EstudianteRepository:
    """Fábrica de repositorio según el motor configurado."""
    if settings.db_engine == "postgres":
        return PostgresEstudianteRepository(settings)
    return SQLiteEstudianteRepository(settings.sqlite_path)
