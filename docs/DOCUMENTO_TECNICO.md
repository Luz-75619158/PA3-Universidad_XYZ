# Documento Técnico — Proyecto PA3 (Universidad Tecnológica XYZ)


## 1. Arquitectura de Software y Microservicios

La plataforma web de la **Universidad Tecnológica XYZ** adopta una arquitectura de **microservicios desacoplados** (una base de datos independiente por cada microservicio) y un **API Gateway** centralizado como punto único de entrada.

```mermaid
flowchart LR
    Cliente["Cliente Web / Postman / Swagger"] --> GW["API Gateway (FastAPI :8000)"]
    GW -->|/api/v1/estudiantes| MS1["Microservicio Estudiantes (FastAPI :8001)"]
    GW -->|/api/v1/cursos| MS2["Microservicio Cursos (FastAPI :8002)"]
    MS1 --> DB1[("PostgreSQL db_estudiantes :5433")]
    MS2 --> DB2[("PostgreSQL db_cursos :5434")]
```

### Principios aplicados
* **Desacoplamiento:** Cada microservicio posee su propio código fuente, contenedor (`Dockerfile`), dependencias (`requirements.txt`), pruebas y base de datos.
* **Arquitectura en capas dentro de cada servicio:**
  1. `router.py` (Capa de Presentación / Controladores REST)
  2. `service.py` (Capa de Lógica de Negocio)
  3. `repository.py` (Capa de Acceso a Datos — patrón Repository con abstracción `ABC`)
  4. `schemas.py` (Validación de contratos y serialización con Pydantic)
* **Despliegue independiente:** Definido en `docker-compose.yml` con *healthchecks* por base de datos.

---

## 2. Modelo de Datos y Programación SQL

Cada microservicio administra su propia base de datos en **PostgreSQL 16**.

### 2.1 Base de datos `db_estudiantes`
* **Tabla:** `estudiantes`
  * `id` (`SERIAL PRIMARY KEY`)
  * `codigo` (`VARCHAR(20) NOT NULL UNIQUE`)
  * `nombres` (`VARCHAR(100) NOT NULL`)
  * `apellidos` (`VARCHAR(100) NOT NULL`)
  * `correo` (`VARCHAR(150) NOT NULL UNIQUE`)
  * `carrera` (`VARCHAR(120) NOT NULL`)
  * `created_at`, `updated_at` (`TIMESTAMP WITH TIME ZONE`)
* **Índices optimizados:** `idx_estudiantes_codigo`, `idx_estudiantes_correo`, `idx_estudiantes_carrera`, `idx_estudiantes_apellidos`.
* **Procedimientos y funciones almacenadas (`estudiantes_service/db/init.sql`):**
  * `sp_registrar_estudiante` (`PROCEDURE` con `INOUT p_id`)
  * `fn_consultar_estudiante` (`FUNCTION` retorna tabla por ID)
  * `fn_listar_estudiantes` (`FUNCTION` con paginación y filtros por carrera/búsqueda)
  * `sp_actualizar_estudiante` (`PROCEDURE` actualización parcial segura con `COALESCE` e `INOUT p_actualizado`)
  * `sp_eliminar_estudiante` (`PROCEDURE` con `INOUT p_eliminado`)

### 2.2 Base de datos `db_cursos`
* **Tabla:** `cursos`
  * `id` (`SERIAL PRIMARY KEY`)
  * `codigo` (`VARCHAR(20) NOT NULL UNIQUE`)
  * `nombre` (`VARCHAR(150) NOT NULL`)
  * `creditos` (`INTEGER NOT NULL CHECK (creditos >= 1 AND creditos <= 12)`)
  * `docente` (`VARCHAR(150) NOT NULL`)
  * `created_at`, `updated_at` (`TIMESTAMP WITH TIME ZONE`)
* **Índices optimizados:** `idx_cursos_codigo`, `idx_cursos_nombre`, `idx_cursos_docente`.
* **Procedimientos y funciones almacenadas (`cursos_service/db/init.sql`):**
  * `sp_registrar_curso`, `fn_consultar_curso`, `fn_listar_cursos`, `sp_actualizar_curso`, `sp_eliminar_curso`.

---

## 3. Especificación de APIs RESTful

Todas las rutas son accesibles directamente en cada microservicio o centralizadas a través del **API Gateway (`http://localhost:8000`)**.

### 3.1 Microservicio de Estudiantes (`/api/v1/estudiantes`)
| Método | Ruta | Descripción | Códigos HTTP |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/estudiantes` | Registrar estudiante | `201`, `409`, `422` |
| `GET` | `/api/v1/estudiantes` | Listar estudiantes (`carrera`, `search`, `limit`, `offset`) | `200` |
| `GET` | `/api/v1/estudiantes/{id}` | Consultar estudiante por ID | `200`, `404` |
| `PUT` | `/api/v1/estudiantes/{id}` | Actualizar estudiante | `200`, `400`, `404`, `409` |
| `DELETE` | `/api/v1/estudiantes/{id}` | Eliminar estudiante | `204`, `404` |

### 3.2 Microservicio de Cursos (`/api/v1/cursos`)
| Método | Ruta | Descripción | Códigos HTTP |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/cursos` | Registrar curso | `201`, `409`, `422` |
| `GET` | `/api/v1/cursos` | Listar cursos (`docente`, `search`, `limit`, `offset`) | `200` |
| `GET` | `/api/v1/cursos/{id}` | Consultar curso por ID | `200`, `404` |
| `PUT` | `/api/v1/cursos/{id}` | Actualizar curso | `200`, `400`, `404`, `409` |
| `DELETE` | `/api/v1/cursos/{id}` | Eliminar curso | `204`, `404` |

### 3.3 Monitoreo (`/health`)
* Cada servicio expone `GET /health`.
* El API Gateway agrega el estado de ambos microservicios devolviendo `"status": "ok"` o `"degraded"`.

---

## 4. Estrategia de Pruebas Automatizadas (`Pytest`)

1. **Pruebas Unitarias (`test_schemas.py`, `test_service.py`):**
   * Validación de formatos (correo electrónico, rango de créditos 1–12, rechazo de cadenas vacías, normalización de mayúsculas/minúsculas).
   * Reglas de negocio de la capa `Service` aislando el repositorio mediante `MagicMock`.
2. **Pruebas de Integración de Endpoints (`test_router.py`):**
   * Ciclo CRUD completo con `FastAPI TestClient` contra base de datos SQLite en memoria.
   * Verificación de filtros, paginación y códigos de error (`400`, `404`, `409`, `422`).
3. **Pruebas de Integración del API Gateway (`test_gateway.py`):**
   * Enrutamiento extremo a extremo desde el API Gateway hacia los aplicativos ASGI reales de Estudiantes y Cursos.
   * Manejo de fallas (`503 Service Unavailable` y estado `degraded` en `/health`).
