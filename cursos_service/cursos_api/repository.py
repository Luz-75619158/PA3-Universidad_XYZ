"""Capa de acceso a datos para cursos PostgreSQL con SP y SQLite"""

from abc import ABC, abstractmethod
from contextlib import contextmanager
import sqlite3
import threading
from typing import Iterator, Optional

from cursos_api.config import Settings
from cursos_api.schemas import CursoCreate, CursoResponse, CursoUpdate


class CursoNotFoundError(Exception):
    """S lanza cuando no existe el curso solicitado."""


class CursoConflictError(Exception):
    """Se lanza cuando hay conflicto de unicidad (código de curso duplicado)"""


class CursoRepository(ABC):
    """Contrato abstracto para persistencia de cursos."""

    @abstractmethod
    def create(self, data: CursoCreate) -> CursoResponse:
        """Registra un curso y devuelve el registro creado."""

    @abstractmethod
    def get_by_id(self, curso_id: int) -> Optional[CursoResponse]:
        """Obtiene un curso por su ID."""

    @abstractmethod
    def list_all(
        self,
        docente: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[CursoResponse], int]:
        """Lista cursos paginados y filtrados junto al total."""

    @abstractmethod
    def update(self, curso_id: int, data: CursoUpdate) -> Optional[CursoResponse]:
        """Actualiza un curso existente y retorna el registro actualizado"""

    @abstractmethod
    def delete(self, curso_id: int) -> bool:
        """Elimina un curso por su ID. Retorna True si existía"""


class PostgresCursoRepository(CursoRepository):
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
    def _to_response(row: dict) -> CursoResponse:
        return CursoResponse(**row)

    def create(self, data: CursoCreate) -> CursoResponse:
        import psycopg2

        try:
            with self._connection() as (_, cur):
                cur.execute(
                    "CALL sp_registrar_curso(%s, %s, %s, %s, NULL)",
                    (data.codigo, data.nombre, data.creditos, data.docente),
                )
                new_id = cur.fetchone()["p_id"]
                cur.execute("SELECT * FROM fn_consultar_curso(%s)", (new_id,))
                row = cur.fetchone()
                return self._to_response(row)
        except psycopg2.IntegrityError as exc:
            raise CursoConflictError(
                "Ya existe un curso registrado con ese código."
            ) from exc

    def get_by_id(self, curso_id: int) -> Optional[CursoResponse]:
        with self._connection() as (_, cur):
            cur.execute("SELECT * FROM fn_consultar_curso(%s)", (curso_id,))
            row = cur.fetchone()
            return self._to_response(row) if row else None

    def list_all(
        self,
        docente: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[CursoResponse], int]:
        with self._connection() as (_, cur):
            cur.execute(
                "SELECT * FROM fn_listar_cursos(%s, %s, %s, %s)",
                (docente, search, limit, offset),
            )
            rows = cur.fetchall()

            cur.execute(
                """
                SELECT COUNT(*) AS total
                FROM cursos
                WHERE (%s IS NULL OR docente ILIKE '%%' || TRIM(%s) || '%%')
                  AND (
                      %s IS NULL
                      OR codigo ILIKE '%%' || TRIM(%s) || '%%'
                      OR nombre ILIKE '%%' || TRIM(%s) || '%%'
                      OR docente ILIKE '%%' || TRIM(%s) || '%%'
                  )
                """,
                (docente, docente, search, search, search, search),
            )
            total = cur.fetchone()["total"]
            return [self._to_response(r) for r in rows], total

    def update(self, curso_id: int, data: CursoUpdate) -> Optional[CursoResponse]:
        import psycopg2

        try:
            with self._connection() as (_, cur):
                cur.execute(
                    "CALL sp_actualizar_curso(%s, %s, %s, %s, %s, NULL)",
                    (
                        curso_id,
                        data.codigo,
                        data.nombre,
                        data.creditos,
                        data.docente,
                    ),
                )
                updated = cur.fetchone()["p_actualizado"]
                if not updated:
                    return None
                cur.execute("SELECT * FROM fn_consultar_curso(%s)", (curso_id,))
                row = cur.fetchone()
                return self._to_response(row) if row else None
        except psycopg2.IntegrityError as exc:
            raise CursoConflictError(
                "Ya existe otro curso registrado con ese código."
            ) from exc

    def delete(self, curso_id: int) -> bool:
        with self._connection() as (_, cur):
            cur.execute("CALL sp_eliminar_curso(%s, NULL)", (curso_id,))
            return bool(cur.fetchone()["p_eliminado"])


class SQLiteCursoRepository(CursoRepository):
    """Repositorio SQLite para ejecución local rápida y pruebas de integración"""

    def __init__(self, db_path: str = "cursos.db") -> None:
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
                CREATE TABLE IF NOT EXISTS cursos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    codigo TEXT NOT NULL UNIQUE,
                    nombre TEXT NOT NULL,
                    creditos INTEGER NOT NULL CHECK (creditos >= 1 AND creditos <= 12),
                    docente TEXT NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                );
                CREATE INDEX IF NOT EXISTS idx_cursos_codigo ON cursos (codigo);
                CREATE INDEX IF NOT EXISTS idx_cursos_nombre ON cursos (nombre);
                CREATE INDEX IF NOT EXISTS idx_cursos_docente ON cursos (docente);
                """
            )

    @staticmethod
    def _to_response(row: sqlite3.Row) -> CursoResponse:
        return CursoResponse(**dict(row))

    def create(self, data: CursoCreate) -> CursoResponse:
        try:
            with self._connection() as conn:
                cur = conn.execute(
                    """
                    INSERT INTO cursos (codigo, nombre, creditos, docente)
                    VALUES (?, ?, ?, ?)
                    """,
                    (data.codigo, data.nombre, data.creditos, data.docente),
                )
                row = conn.execute(
                    "SELECT * FROM cursos WHERE id = ?", (cur.lastrowid,)
                ).fetchone()
                return self._to_response(row)
        except sqlite3.IntegrityError as exc:
            raise CursoConflictError(
                "Ya existe un curso registrado con ese código."
            ) from exc

    def get_by_id(self, curso_id: int) -> Optional[CursoResponse]:
        with self._connection() as conn:
            row = conn.execute(
                "SELECT * FROM cursos WHERE id = ?", (curso_id,)
            ).fetchone()
            return self._to_response(row) if row else None

    def list_all(
        self,
        docente: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[CursoResponse], int]:
        clauses: list[str] = []
        params: list[object] = []
        if docente:
            clauses.append("docente LIKE ?")
            params.append(f"%{docente.strip()}%")
        if search:
            term = f"%{search.strip()}%"
            clauses.append("(codigo LIKE ? OR nombre LIKE ? OR docente LIKE ?)")
            params.extend([term, term, term])

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._connection() as conn:
            total = conn.execute(
                f"SELECT COUNT(*) FROM cursos {where_sql}", params
            ).fetchone()[0]
            rows = conn.execute(
                f"""
                SELECT * FROM cursos
                {where_sql}
                ORDER BY id ASC
                LIMIT ? OFFSET ?
                """,
                [*params, limit, offset],
            ).fetchall()
            return [self._to_response(r) for r in rows], total

    def update(self, curso_id: int, data: CursoUpdate) -> Optional[CursoResponse]:
        updates = data.model_dump(exclude_unset=True, exclude_none=True)
        if not updates:
            return self.get_by_id(curso_id)

        set_parts = [f"{col} = ?" for col in updates]
        set_parts.append("updated_at = CURRENT_TIMESTAMP")
        params = [*updates.values(), curso_id]
        try:
            with self._connection() as conn:
                cur = conn.execute(
                    f"UPDATE cursos SET {', '.join(set_parts)} WHERE id = ?",
                    params,
                )
                if cur.rowcount == 0:
                    return None
                row = conn.execute(
                    "SELECT * FROM cursos WHERE id = ?", (curso_id,)
                ).fetchone()
                return self._to_response(row) if row else None
        except sqlite3.IntegrityError as exc:
            raise CursoConflictError(
                "Ya existe otro curso registrado con ese código."
            ) from exc

    def delete(self, curso_id: int) -> bool:
        with self._connection() as conn:
            cur = conn.execute("DELETE FROM cursos WHERE id = ?", (curso_id,))
            return cur.rowcount > 0


def create_repository(settings: Settings) -> CursoRepository:
    if settings.db_engine == "postgres":
        return PostgresCursoRepository(settings)
    return SQLiteCursoRepository(settings.sqlite_path)
