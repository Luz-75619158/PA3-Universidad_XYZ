"""Pruebas de integración extremo a extremo a través del API Gateway."""

from fastapi.testclient import TestClient
import httpx
import pytest

from cursos_api.config import Settings as CursosSettings
from cursos_api.main import create_app as create_cursos_app
from cursos_api.repository import SQLiteCursoRepository
from estudiantes_api.config import Settings as EstudiantesSettings
from estudiantes_api.main import create_app as create_estudiantes_app
from estudiantes_api.repository import SQLiteEstudianteRepository
from gateway_api.config import Settings as GatewaySettings
from gateway_api.main import create_app as create_gateway_app


class MultiServiceASGITransport(httpx.AsyncBaseTransport):
    """Enruta peticiones de prueba a los microservicios reales."""

    def __init__(self, estudiantes_app, cursos_app) -> None:
        self._estudiantes = httpx.ASGITransport(app=estudiantes_app)
        self._cursos = httpx.ASGITransport(app=cursos_app)

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        if request.url.port == 8001:
            return await self._estudiantes.handle_async_request(request)
        if request.url.port == 8002:
            return await self._cursos.handle_async_request(request)
        raise httpx.ConnectError("Servicio no configurado", request=request)


@pytest.fixture()
def gateway_client():
    est_app = create_estudiantes_app(
        settings=EstudiantesSettings(db_engine="sqlite"),
        repository=SQLiteEstudianteRepository(":memory:"),
    )
    cur_app = create_cursos_app(
        settings=CursosSettings(db_engine="sqlite"),
        repository=SQLiteCursoRepository(":memory:"),
    )
    transport = MultiServiceASGITransport(est_app, cur_app)
    async_client = httpx.AsyncClient(transport=transport)

    gw_app = create_gateway_app(
        settings=GatewaySettings(
            estudiantes_service_url="http://estudiantes-test:8001",
            cursos_service_url="http://cursos-test:8002",
        ),
        http_client=async_client,
    )
    with TestClient(gw_app) as client:
        yield client


def test_gateway_health_agregado(gateway_client: TestClient):
    resp = gateway_client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["downstream"] == {"estudiantes": "ok", "cursos": "ok"}


def test_gateway_enruta_crud_estudiantes(gateway_client: TestClient):
    create_resp = gateway_client.post(
        "/api/v1/estudiantes",
        json={
            "codigo": "EST-2026-100",
            "nombres": "Mateo",
            "apellidos": "Rojas",
            "correo": "mateo.rojas@utxyz.edu.pe",
            "carrera": "Ingeniería de Software",
        },
    )
    assert create_resp.status_code == 201
    est_id = create_resp.json()["id"]

    list_resp = gateway_client.get("/api/v1/estudiantes")
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1

    get_resp = gateway_client.get(f"/api/v1/estudiantes/{est_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["codigo"] == "EST-2026-100"

    del_resp = gateway_client.delete(f"/api/v1/estudiantes/{est_id}")
    assert del_resp.status_code == 204


def test_gateway_enruta_crud_cursos(gateway_client: TestClient):
    create_resp = gateway_client.post(
        "/api/v1/cursos",
        json={
            "codigo": "SIS-500",
            "nombre": "Sistemas Distribuidos",
            "creditos": 4,
            "docente": "Dr. Alberto Vega",
        },
    )
    assert create_resp.status_code == 201
    curso_id = create_resp.json()["id"]

    put_resp = gateway_client.put(
        f"/api/v1/cursos/{curso_id}",
        json={"creditos": 5},
    )
    assert put_resp.status_code == 200
    assert put_resp.json()["creditos"] == 5

    list_resp = gateway_client.get("/api/v1/cursos")
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1


def test_gateway_retorna_503_si_microservicio_no_responde():
    async def failing_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("Conexión rechazada", request=request)

    async_client = httpx.AsyncClient(transport=httpx.MockTransport(failing_handler))
    gw_app = create_gateway_app(
        settings=GatewaySettings(
            estudiantes_service_url="http://localhost:8001",
            cursos_service_url="http://localhost:8002",
        ),
        http_client=async_client,
    )
    with TestClient(gw_app) as client:
        health_resp = client.get("/health")
        assert health_resp.status_code == 200
        assert health_resp.json()["status"] == "degraded"

        proxy_resp = client.get("/api/v1/estudiantes")
        assert proxy_resp.status_code == 503
