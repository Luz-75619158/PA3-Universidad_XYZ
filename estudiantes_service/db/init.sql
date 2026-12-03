-- ============================================================================
-- Base de Datos: db_estudiantes (Microservicio de Estudiantes)
-- Universidad Tecnológica XYZ
-- Motor: PostgreSQL 16
-- ============================================================================

CREATE TABLE IF NOT EXISTS estudiantes (
    id SERIAL PRIMARY KEY,
    codigo VARCHAR(20) NOT NULL UNIQUE,
    nombres VARCHAR(100) NOT NULL,
    apellidos VARCHAR(100) NOT NULL,
    correo VARCHAR(150) NOT NULL UNIQUE,
    carrera VARCHAR(120) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Índices para optimización de consultas frecuentes
CREATE INDEX IF NOT EXISTS idx_estudiantes_codigo ON estudiantes (codigo);
CREATE INDEX IF NOT EXISTS idx_estudiantes_correo ON estudiantes (correo);
CREATE INDEX IF NOT EXISTS idx_estudiantes_carrera ON estudiantes (carrera);
CREATE INDEX IF NOT EXISTS idx_estudiantes_apellidos ON estudiantes (apellidos, nombres);

-- ============================================================================
-- Procedimientos Almacenados (CUD) y Funciones Almacenadas (Consultas)
-- ============================================================================

-- 1. Registrar estudiante
CREATE OR REPLACE PROCEDURE sp_registrar_estudiante(
    IN p_codigo VARCHAR(20),
    IN p_nombres VARCHAR(100),
    IN p_apellidos VARCHAR(100),
    IN p_correo VARCHAR(150),
    IN p_carrera VARCHAR(120),
    INOUT p_id INTEGER DEFAULT NULL
)
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO estudiantes (codigo, nombres, apellidos, correo, carrera)
    VALUES (TRIM(p_codigo), TRIM(p_nombres), TRIM(p_apellidos), LOWER(TRIM(p_correo)), TRIM(p_carrera))
    RETURNING id INTO p_id;
END;
$$;

-- 2. Consultar estudiante por ID
CREATE OR REPLACE FUNCTION fn_consultar_estudiante(p_id INTEGER)
RETURNS TABLE (
    id INTEGER,
    codigo VARCHAR(20),
    nombres VARCHAR(100),
    apellidos VARCHAR(100),
    correo VARCHAR(150),
    carrera VARCHAR(120),
    created_at TIMESTAMP WITH TIME ZONE,
    updated_at TIMESTAMP WITH TIME ZONE
)
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    SELECT e.id, e.codigo, e.nombres, e.apellidos, e.correo, e.carrera, e.created_at, e.updated_at
    FROM estudiantes e
    WHERE e.id = p_id;
END;
$$;

-- 3. Listar estudiantes con paginación y filtro opcional por carrera o búsqueda
CREATE OR REPLACE FUNCTION fn_listar_estudiantes(
    p_carrera VARCHAR(120) DEFAULT NULL,
    p_search VARCHAR(150) DEFAULT NULL,
    p_limit INTEGER DEFAULT 50,
    p_offset INTEGER DEFAULT 0
)
RETURNS TABLE (
    id INTEGER,
    codigo VARCHAR(20),
    nombres VARCHAR(100),
    apellidos VARCHAR(100),
    correo VARCHAR(150),
    carrera VARCHAR(120),
    created_at TIMESTAMP WITH TIME ZONE,
    updated_at TIMESTAMP WITH TIME ZONE
)
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    SELECT e.id, e.codigo, e.nombres, e.apellidos, e.correo, e.carrera, e.created_at, e.updated_at
    FROM estudiantes e
    WHERE (p_carrera IS NULL OR LOWER(e.carrera) = LOWER(TRIM(p_carrera)))
      AND (
          p_search IS NULL
          OR e.codigo ILIKE '%' || TRIM(p_search) || '%'
          OR e.nombres ILIKE '%' || TRIM(p_search) || '%'
          OR e.apellidos ILIKE '%' || TRIM(p_search) || '%'
          OR e.correo ILIKE '%' || TRIM(p_search) || '%'
      )
    ORDER BY e.id ASC
    LIMIT p_limit
    OFFSET p_offset;
END;
$$;

-- 4. Actualizar estudiante
CREATE OR REPLACE PROCEDURE sp_actualizar_estudiante(
    IN p_id INTEGER,
    IN p_codigo VARCHAR(20),
    IN p_nombres VARCHAR(100),
    IN p_apellidos VARCHAR(100),
    IN p_correo VARCHAR(150),
    IN p_carrera VARCHAR(120),
    INOUT p_actualizado BOOLEAN DEFAULT FALSE
)
LANGUAGE plpgsql
AS $$
BEGIN
    UPDATE estudiantes
    SET
        codigo = COALESCE(NULLIF(TRIM(p_codigo), ''), codigo),
        nombres = COALESCE(NULLIF(TRIM(p_nombres), ''), nombres),
        apellidos = COALESCE(NULLIF(TRIM(p_apellidos), ''), apellidos),
        correo = COALESCE(NULLIF(LOWER(TRIM(p_correo)), ''), correo),
        carrera = COALESCE(NULLIF(TRIM(p_carrera), ''), carrera),
        updated_at = CURRENT_TIMESTAMP
    WHERE id = p_id;

    p_actualizado := FOUND;
END;
$$;

-- 5. Eliminar estudiante
CREATE OR REPLACE PROCEDURE sp_eliminar_estudiante(
    IN p_id INTEGER,
    INOUT p_eliminado BOOLEAN DEFAULT FALSE
)
LANGUAGE plpgsql
AS $$
BEGIN
    DELETE FROM estudiantes WHERE id = p_id;
    p_eliminado := FOUND;
END;
$$;

-- Datos iniciales de prueba
INSERT INTO estudiantes (codigo, nombres, apellidos, correo, carrera)
VALUES
    ('EST-2026-001', 'Lucía Fernanda', 'Quispe Mendoza', 'lucia.quispe@utxyz.edu.pe', 'Ingeniería de Sistemas'),
    ('EST-2026-002', 'Mateo Alejandro', 'Rojas Paredes', 'mateo.rojas@utxyz.edu.pe', 'Ingeniería de Software'),
    ('EST-2026-003', 'Valeria Sofía', 'Castro Huamán', 'valeria.castro@utxyz.edu.pe', 'Ciencia de la Computación')
ON CONFLICT (codigo) DO NOTHING;
