"""Pruebas de integración HTTP para el microservicio de estudiantes."""

from fastapi.testclient import TestClient
import pytest

from estudiantes_api.config import Settings
from estudiantes_api.main import create_app
from estudiantes_api.repository import SQLiteEstudianteRepository


@pytest.fixture()
def client() -> TestClient:
    repo = SQLiteEstudianteRepository(":memory:")
    app = create_app(settings=Settings(db_engine="sqlite"), repository=repo)
    return TestClient(app)


def _payload(
    codigo: str = "EST-2026-001",
    correo: str = "lucia.quispe@utxyz.edu.pe",
    carrera: str = "Ingeniería de Sistemas",
) -> dict:
    return {
        "codigo": codigo,
        "nombres": "Lucía Fernanda",
        "apellidos": "Quispe Mendoza",
        "correo": correo,
        "carrera": carrera,
    }


def test_health_check(client: TestClient):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
    assert resp.json()["service"] == "estudiantes-service"


def test_crud_completo_estudiante(client: TestClient):
    # 1. Registrar
    create_resp = client.post("/api/v1/estudiantes", json=_payload())
    assert create_resp.status_code == 201
    created = create_resp.json()
    est_id = created["id"]
    assert created["codigo"] == "EST-2026-001"

    # 2. Consultar por ID
    get_resp = client.get(f"/api/v1/estudiantes/{est_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["correo"] == "lucia.quispe@utxyz.edu.pe"

    # 3. Listar
    list_resp = client.get("/api/v1/estudiantes")
    assert list_resp.status_code == 200
    body = list_resp.json()
    assert body["total"] == 1
    assert len(body["items"]) == 1

    # 4. Actualizar
    put_resp = client.put(
        f"/api/v1/estudiantes/{est_id}",
        json={"carrera": "Ingeniería de Software"},
    )
    assert put_resp.status_code == 200
    assert put_resp.json()["carrera"] == "Ingeniería de Software"

    # 5. Eliminar
    del_resp = client.delete(f"/api/v1/estudiantes/{est_id}")
    assert del_resp.status_code == 204

    # 6. Verificar que ya no existe
    missing_resp = client.get(f"/api/v1/estudiantes/{est_id}")
    assert missing_resp.status_code == 404


def test_registrar_estudiante_duplicado_retorna_409(client: TestClient):
    assert client.post("/api/v1/estudiantes", json=_payload()).status_code == 201

    dup_codigo = client.post(
        "/api/v1/estudiantes",
        json=_payload(codigo="EST-2026-001", correo="otro@utxyz.edu.pe"),
    )
    assert dup_codigo.status_code == 409

    dup_correo = client.post(
        "/api/v1/estudiantes",
        json=_payload(codigo="EST-2026-002", correo="lucia.quispe@utxyz.edu.pe"),
    )
    assert dup_correo.status_code == 409


def test_filtros_y_paginacion_estudiantes(client: TestClient):
    client.post(
        "/api/v1/estudiantes",
        json=_payload("EST-01", "a@utxyz.edu.pe", "Ingeniería de Sistemas"),
    )
    client.post(
        "/api/v1/estudiantes",
        json=_payload("EST-02", "b@utxyz.edu.pe", "Ingeniería Industrial"),
    )
    client.post(
        "/api/v1/estudiantes",
        json=_payload("EST-03", "c@utxyz.edu.pe", "Ingeniería de Sistemas"),
    )

    resp_carrera = client.get(
        "/api/v1/estudiantes", params={"carrera": "Ingeniería de Sistemas"}
    )
    assert resp_carrera.status_code == 200
    assert resp_carrera.json()["total"] == 2

    resp_page = client.get("/api/v1/estudiantes", params={"limit": 1, "offset": 1})
    assert resp_page.status_code == 200
    assert resp_page.json()["total"] == 3
    assert len(resp_page.json()["items"]) == 1
    assert resp_page.json()["items"][0]["codigo"] == "EST-02"


def test_actualizar_sin_campos_retorna_400(client: TestClient):
    created = client.post("/api/v1/estudiantes", json=_payload()).json()
    resp = client.put(f"/api/v1/estudiantes/{created['id']}", json={})
    assert resp.status_code == 400


def test_consultar_y_eliminar_inexistente_retorna_404(client: TestClient):
    assert client.get("/api/v1/estudiantes/999").status_code == 404
    assert client.delete("/api/v1/estudiantes/999").status_code == 404
