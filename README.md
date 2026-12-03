# Plataforma Académica basada en Microservicios — Universidad Tecnológica XYZ

Solución backend con arquitectura de microservicios desarrollada en **Python + FastAPI**, con soporte para **PostgreSQL** (procedimientos y funciones almacenadas) y modo local rápido con **SQLite**, **API Gateway** centralizado y suite de pruebas automatizadas con **Pytest**.

## Arquitectura

* **API Gateway (`api_gateway`, puerto `8000`):** Punto de entrada único que enruta peticiones hacia los microservicios y expone `/health` agregado.
* **Microservicio de Estudiantes (`estudiantes_service`, puerto `8001`):** CRUD completo de estudiantes (`id`, `codigo`, `nombres`, `apellidos`, `correo`, `carrera`) con su propia base de datos (`db_estudiantes`).
* **Microservicio de Cursos (`cursos_service`, puerto `8002`):** CRUD completo de cursos (`id`, `codigo`, `nombre`, `creditos`, `docente`) con su propia base de datos (`db_cursos`).

## Requisitos previos

* Python 3.12+
* Docker Desktop (opcional, recomendado para levantar PostgreSQL y los 3 servicios con un comando)
* Visual Studio Code y Git

## Ejecución rápida local (sin Docker)

1. Activar el entorno virtual e instalar dependencias:
   ```powershell
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. Ejecutar las pruebas unitarias e integración:
   ```powershell
   pytest -v
   ```
3. Levantar los 3 servicios en terminales separadas (o usando el depurador de VS Code con **"Iniciar Todos los Microservicios"**):
   ```powershell
   # Terminal 1 - Estudiantes
   cd estudiantes_service
   uvicorn estudiantes_api.main:app --reload --port 8001

   # Terminal 2 - Cursos
   cd cursos_service
   uvicorn cursos_api.main:app --reload --port 8002

   # Terminal 3 - API Gateway
   cd api_gateway
   uvicorn gateway_api.main:app --reload --port 8000
   ```

## Ejecución completa con Docker + PostgreSQL (Procedimientos Almacenados)

```powershell
docker compose up --build
```

Al iniciar, PostgreSQL ejecuta automáticamente `estudiantes_service/db/init.sql` y `cursos_service/db/init.sql`, creando las tablas, índices optimizados, procedimientos almacenados (`CALL sp_*`) y funciones de consulta (`fn_*`).

## Documentación interactiva (Swagger / OpenAPI)

* Estudiantes: `http://localhost:8001/docs`
* Cursos: `http://localhost:8002/docs`
* API Gateway: `http://localhost:8000/docs`

## Documentación Técnica

Consulta el [Documento Técnico completo](docs/DOCUMENTO_TECNICO.md) con el detalle de:

* [Arquitectura de Software y Microservicios](docs/DOCUMENTO_TECNICO.md#1-arquitectura-de-software-y-microservicios)
* [Modelo de Datos y Programación SQL (Índices y Procedimientos Almacenados)](docs/DOCUMENTO_TECNICO.md#2-modelo-de-datos-y-programación-sql)
* [Especificación de APIs RESTful](docs/DOCUMENTO_TECNICO.md#3-especificación-de-apis-restful)
* [Estrategia de Pruebas Automatizadas](docs/DOCUMENTO_TECNICO.md#4-estrategia-de-pruebas-automatizadas-pytest)

## Colección de Pruebas (Insomnia)

Puedes importar la colección lista para probar todos los endpoints a través del API Gateway (`http://localhost:8000`) desde: [Insomnia_2026-12-02-23-05-23.yaml](Insomnia_2026-12-02-23-05-23.yaml).

### Métodos implementados en la colección

#### Microservicio de Estudiantes (`/api/v1/estudiantes`)
| Método | Endpoint / Parámetros | Descripción | Código esperado |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/estudiantes` | Registrar estudiante | `201 Created` |
| `GET` | `/api/v1/estudiantes` | Listar todos los estudiantes | `200 OK` |
| `GET` | `/api/v1/estudiantes?carrera=Ingeniería de Sistemas&limit=10&offset=0` | Listar filtrando por carrera y paginación | `200 OK` |
| `GET` | `/api/v1/estudiantes?search=Quispe` | Búsqueda general de estudiantes | `200 OK` |
| `GET` | `/api/v1/estudiantes/1` | Consultar estudiante por ID | `200 OK` |
| `PUT` | `/api/v1/estudiantes/1` | Actualizar estudiante | `200 OK` |
| `DELETE` | `/api/v1/estudiantes/1` | Eliminar estudiante | `204 No Content` |

#### Microservicio de Cursos (`/api/v1/cursos`)
| Método | Endpoint / Parámetros | Descripción | Código esperado |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/cursos` | Registrar curso | `201 Created` |
| `GET` | `/api/v1/cursos` | Listar todos los cursos | `200 OK` |
| `GET` | `/api/v1/cursos?docente=Mendoza` | Listar filtrando por docente | `200 OK` |
| `GET` | `/api/v1/cursos?search=Arquitectura&limit=10&offset=0` | Búsqueda general de cursos y paginación | `200 OK` |
| `GET` | `/api/v1/cursos/1` | Consultar curso por ID | `200 OK` |
| `PUT` | `/api/v1/cursos/1` | Actualizar curso | `200 OK` |
| `DELETE` | `/api/v1/cursos/1` | Eliminar curso | `204 No Content` |
