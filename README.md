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

## Flujo sugerido en GitHub (grupo de 3 integrantes)

1. Crear ramas por integrante desde `develop`:
   * Integrante 1: `feature/estudiantes-service`
   * Integrante 2: `feature/cursos-service`
   * Integrante 3: `feature/api-gateway-y-docs`
2. Realizar commits descriptivos (ej. `feat(estudiantes): agrega endpoint POST y validación de correo`).
3. Abrir **Pull Requests** hacia `develop` y luego hacia `main` con revisión cruzada entre compañeros.
