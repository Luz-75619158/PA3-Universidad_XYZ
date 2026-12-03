"""Pruebas de integración HTTP para el microservicio de curso"""

from fastapi.testclient import TestClient
import pytest

from cursos_api.config import Settings
from cursos_api.main import create_app
from cursos_api.repository import SQLiteCursoRepository


@pytest.fixture()
def client() -> TestClient:
    repo = SQLiteCursoRepository(":memory:")
    app = create_app(settings=Settings(db_engine="sqlite"), repository=repo)
    return TestClient(app)


def _payload(
    codigo: str = "SIS-301",
    nombre: str = "Arquitectura de Software",
    creditos: int = 4,
    docente: str = "Dr. Carlos Mendoza Villa",
) -> dict:
    return {
        "codigo": codigo,
        "nombre": nombre,
        "creditos": creditos,
        "docente": docente,
    }


def test_health_check(client: TestClient):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
    assert resp.json()["service"] == "cursos-service"


def test_crud_completo_curso(client: TestClient):
    # Registrar
    create_resp = client.post("/api/v1/cursos", json=_payload())
    assert create_resp.status_code == 201
    created = create_resp.json()
    curso_id = created["id"]
    assert created["codigo"] == "SIS-301"

    # Consultar por ID
    get_resp = client.get(f"/api/v1/cursos/{curso_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["creditos"] == 4

    # Listar
    list_resp = client.get("/api/v1/cursos")
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1

    # Actualizar
    put_resp = client.put(
        f"/api/v1/cursos/{curso_id}",
        json={"creditos": 5, "docente": "Mg. Ana María Torres"},
    )
    assert put_resp.status_code == 200
    assert put_resp.json()["creditos"] == 5
    assert put_resp.json()["docente"] == "Mg. Ana María Torres"

    # Eliminar
    del_resp = client.delete(f"/api/v1/cursos/{curso_id}")
    assert del_resp.status_code == 204

    #Verificar eliminación
    assert client.get(f"/api/v1/cursos/{curso_id}").status_code == 404


def test_registrar_curso_duplicado_retorna_409(client: TestClient):
    assert client.post("/api/v1/cursos", json=_payload()).status_code == 201
    dup = client.post("/api/v1/cursos", json=_payload(codigo="sis-301"))
    assert dup.status_code == 409


def test_filtros_y_paginacion_cursos(client: TestClient):
    client.post(
        "/api/v1/cursos",
        json=_payload("SIS-101", "Programación I", 4, "Ing. Salazar"),
    )
    client.post(
        "/api/v1/cursos",
        json=_payload("SIS-102", "Base de Datos", 3, "Mg. Torres"),
    )
    client.post(
        "/api/v1/cursos",
        json=_payload("SIS-103", "Microservicios", 4, "Mg. Torres"),
    )

    resp_docente = client.get("/api/v1/cursos", params={"docente": "Torres"})
    assert resp_docente.status_code == 200
    assert resp_docente.json()["total"] == 2

    resp_search = client.get("/api/v1/cursos", params={"search": "Micro"})
    assert resp_search.status_code == 200
    assert resp_search.json()["total"] == 1
    assert resp_search.json()["items"][0]["codigo"] == "SIS-103"


def test_actualizar_sin_campos_retorna_400(client: TestClient):
    created = client.post("/api/v1/cursos", json=_payload()).json()
    assert client.put(f"/api/v1/cursos/{created['id']}", json={}).status_code == 400



def test_operaciones_sobre_curso_inexistente_retornan_404(client: TestClient):
    assert client.get("/api/v1/cursos/999").status_code == 404
    assert client.put("/api/v1/cursos/999", json={"creditos": 3}).status_code == 404
    assert client.delete("/api/v1/cursos/999").status_code == 404
