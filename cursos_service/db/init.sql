-- ============================================================================
-- Base de Datos: db_cursos (Microservicio de Cursos)
-- Universidad Tecnológica XYZ
-- Motor: PostgreSQL 16
-- ============================================================================

CREATE TABLE IF NOT EXISTS cursos (
    id SERIAL PRIMARY KEY,
    codigo VARCHAR(20) NOT NULL UNIQUE,
    nombre VARCHAR(150) NOT NULL,
    creditos INTEGER NOT NULL CHECK (creditos >= 1 AND creditos <= 12),
    docente VARCHAR(150) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Índices para optimización de consultas frecuentes
CREATE INDEX IF NOT EXISTS idx_cursos_codigo ON cursos (codigo);
CREATE INDEX IF NOT EXISTS idx_cursos_nombre ON cursos (nombre);
CREATE INDEX IF NOT EXISTS idx_cursos_docente ON cursos (docente);

-- ============================================================================
-- Procedimientos Almacenados (CUD) y Funciones Almacenadas (Consultas)
-- ============================================================================

-- 1. Registrar curso
CREATE OR REPLACE PROCEDURE sp_registrar_curso(
    IN p_codigo VARCHAR(20),
    IN p_nombre VARCHAR(150),
    IN p_creditos INTEGER,
    IN p_docente VARCHAR(150),
    INOUT p_id INTEGER DEFAULT NULL
)
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO cursos (codigo, nombre, creditos, docente)
    VALUES (UPPER(TRIM(p_codigo)), TRIM(p_nombre), p_creditos, TRIM(p_docente))
    RETURNING id INTO p_id;
END;
$$;

-- 2. Consultar curso por ID
CREATE OR REPLACE FUNCTION fn_consultar_curso(p_id INTEGER)
RETURNS TABLE (
    id INTEGER,
    codigo VARCHAR(20),
    nombre VARCHAR(150),
    creditos INTEGER,
    docente VARCHAR(150),
    created_at TIMESTAMP WITH TIME ZONE,
    updated_at TIMESTAMP WITH TIME ZONE
)
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    SELECT c.id, c.codigo, c.nombre, c.creditos, c.docente, c.created_at, c.updated_at
    FROM cursos c
    WHERE c.id = p_id;
END;
$$;

-- 3. Listar cursos con paginación y filtros opcionales
CREATE OR REPLACE FUNCTION fn_listar_cursos(
    p_docente VARCHAR(150) DEFAULT NULL,
    p_search VARCHAR(150) DEFAULT NULL,
    p_limit INTEGER DEFAULT 50,
    p_offset INTEGER DEFAULT 0
)
RETURNS TABLE (
    id INTEGER,
    codigo VARCHAR(20),
    nombre VARCHAR(150),
    creditos INTEGER,
    docente VARCHAR(150),
    created_at TIMESTAMP WITH TIME ZONE,
    updated_at TIMESTAMP WITH TIME ZONE
)
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    SELECT c.id, c.codigo, c.nombre, c.creditos, c.docente, c.created_at, c.updated_at
    FROM cursos c
    WHERE (p_docente IS NULL OR c.docente ILIKE '%' || TRIM(p_docente) || '%')
      AND (
          p_search IS NULL
          OR c.codigo ILIKE '%' || TRIM(p_search) || '%'
          OR c.nombre ILIKE '%' || TRIM(p_search) || '%'
          OR c.docente ILIKE '%' || TRIM(p_search) || '%'
      )
    ORDER BY c.id ASC
    LIMIT p_limit
    OFFSET p_offset;
END;
$$;

-- 4. Actualizar curso
CREATE OR REPLACE PROCEDURE sp_actualizar_curso(
    IN p_id INTEGER,
    IN p_codigo VARCHAR(20),
    IN p_nombre VARCHAR(150),
    IN p_creditos INTEGER,
    IN p_docente VARCHAR(150),
    INOUT p_actualizado BOOLEAN DEFAULT FALSE
)
LANGUAGE plpgsql
AS $$
BEGIN
    UPDATE cursos
    SET
        codigo = COALESCE(NULLIF(UPPER(TRIM(p_codigo)), ''), codigo),
        nombre = COALESCE(NULLIF(TRIM(p_nombre), ''), nombre),
        creditos = COALESCE(p_creditos, creditos),
        docente = COALESCE(NULLIF(TRIM(p_docente), ''), docente),
        updated_at = CURRENT_TIMESTAMP
    WHERE id = p_id;

    p_actualizado := FOUND;
END;
$$;

-- 5. Eliminar curso
CREATE OR REPLACE PROCEDURE sp_eliminar_curso(
    IN p_id INTEGER,
    INOUT p_eliminado BOOLEAN DEFAULT FALSE
)
LANGUAGE plpgsql
AS $$
BEGIN
    DELETE FROM cursos WHERE id = p_id;
    p_eliminado := FOUND;
END;
$$;

-- Datos iniciales de prueba
INSERT INTO cursos (codigo, nombre, creditos, docente)
VALUES
    ('SIS-301', 'Arquitectura de Software', 4, 'Dr. Carlos Mendoza Villa'),
    ('SIS-302', 'Desarrollo Backend con Microservicios', 4, 'Mg. Ana María Torres'),
    ('BD-204', 'Base de Datos Avanzadas', 3, 'Ing. Jorge Luis Salazar')
ON CONFLICT (codigo) DO NOTHING;
