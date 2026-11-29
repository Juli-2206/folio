"""Pruebas de la API REST de Folio con una base SQLite temporal."""
import os
import tempfile

os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(tempfile.mkdtemp(), "test.db")
os.environ["SECRET_KEY"] = "clave-solo-para-pruebas-0123456789"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app import seed  # noqa: E402

CLAVE = "Folio2026*"


@pytest.fixture(scope="module")
def client():
    seed.main()
    with TestClient(app) as c:
        yield c


def token(client, email):
    r = client.post("/api/auth/login", data={"username": email, "password": CLAVE})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


HALLAZGO = {
    "titulo": "Accesos sin revisión periódica",
    "antecedente": "La política exige revisar los accesos cada trimestre.",
    "descripcion": "No hubo revisión de accesos en el segundo trimestre.",
    "causas": "Falta de un responsable asignado.",
    "efectos": "Usuarios retirados podrían conservar acceso.",
    "nivel_riesgo": "medio",
    "planes": [{"accion": "Definir revisión trimestral de accesos", "responsable": "Jefe de TI",
                "fecha_compromiso": "2027-04-30"}],
}


def test_swagger_disponible(client):
    assert client.get("/docs").status_code == 200
    spec = client.get("/openapi.json").json()
    assert "/api/auditorias" in spec["paths"]


def test_requiere_autenticacion(client):
    assert client.get("/api/auditorias").status_code == 401


def test_login_incorrecto(client):
    r = client.post("/api/auth/login", data={"username": "auditor@folio.demo", "password": "mala"})
    assert r.status_code == 401


def test_flujo_completo(client):
    aud, sen, gen = (token(client, e) for e in ("auditor@folio.demo", "senior@folio.demo", "general@folio.demo"))

    r = client.post("/api/auditorias", headers=aud, json={
        "codigo": "AI_TEST_1_2027", "nombre": "Auditoría de prueba",
        "objetivo": "Probar el flujo completo de Folio.", "periodo_desde": "2026-01-01", "periodo_hasta": "2026-06-30"})
    assert r.status_code == 201
    aid = r.json()["id"]

    r = client.post(f"/api/auditorias/{aid}/alcances", headers=aud,
                    json={"referencia": "AP.PT.A1", "nombre": "Gestión de accesos"})
    assert r.status_code == 201
    alcance_id = r.json()["id"]

    # Validación: un hallazgo sin planes de acción se rechaza
    sin_planes = {**HALLAZGO, "planes": []}
    assert client.post(f"/api/auditorias/alcances/{alcance_id}/hallazgos", headers=aud, json=sin_planes).status_code == 422

    r = client.post(f"/api/auditorias/alcances/{alcance_id}/hallazgos", headers=aud, json=HALLAZGO)
    assert r.status_code == 201
    hid = r.json()["id"]

    assert client.post(f"/api/auditorias/{aid}/enviar-revision", headers=aud).json()["estado"] == "en_revision"

    # El auditor no puede aprobar; el senior comenta
    assert client.post(f"/api/auditorias/{aid}/aprobar", headers=aud).status_code == 403
    r = client.post(f"/api/auditorias/hallazgos/{hid}/comentarios", headers=sen,
                    json={"campo": "causas", "texto": "Precisar por qué no hay responsable."})
    assert r.status_code == 201
    cid = r.json()["id"]

    # Con comentarios abiertos no se puede aprobar
    assert client.post(f"/api/auditorias/{aid}/aprobar", headers=gen).status_code == 409

    # Nueva ronda: devolver, corregir, resolver, reenviar y aprobar
    assert client.post(f"/api/auditorias/{aid}/devolver", headers=sen).status_code == 200
    corregido = {k: v for k, v in HALLAZGO.items() if k != "planes"}
    corregido["causas"] = "El procedimiento no asigna un responsable de la revisión."
    assert client.put(f"/api/auditorias/hallazgos/{hid}", headers=aud, json=corregido).status_code == 200
    assert client.patch(f"/api/auditorias/comentarios/{cid}/resolver", headers=sen).status_code == 200
    client.post(f"/api/auditorias/{aid}/enviar-revision", headers=aud)
    r = client.post(f"/api/auditorias/{aid}/aprobar", headers=gen)
    assert r.status_code == 200 and r.json()["estado"] == "aprobada"

    # Aprobada: ya no se puede modificar
    assert client.put(f"/api/auditorias/hallazgos/{hid}", headers=aud, json=corregido).status_code == 409

    r = client.get(f"/api/auditorias/{aid}/informe.docx", headers=aud)
    assert r.status_code == 200 and r.content[:2] == b"PK"


def test_bitacora_solo_seguridad(client):
    assert client.get("/api/bitacora", headers=token(client, "auditor@folio.demo")).status_code == 403
    r = client.get("/api/bitacora", headers=token(client, "seguridad@folio.demo"))
    assert r.status_code == 200 and any(e["accion"] == "aprobar" for e in r.json())


def test_bloqueo_por_intentos(client):
    for _ in range(3):
        client.post("/api/auth/login", data={"username": "senior@folio.demo", "password": "mala"})
    r = client.post("/api/auth/login", data={"username": "senior@folio.demo", "password": CLAVE})
    assert r.status_code == 423
