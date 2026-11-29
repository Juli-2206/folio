"""Pruebas de la API REST de Folio con una base SQLite temporal."""
import os
import tempfile

os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(tempfile.mkdtemp(), "test.db")
os.environ["SECRET_KEY"] = "clave-solo-para-pruebas-0123456789"
os.environ["FOTOS_DIR"] = os.path.join(tempfile.mkdtemp(), "fotos")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import seed  # noqa: E402
from app.main import app  # noqa: E402

CLAVE = "Folio2026*Demo"


@pytest.fixture(scope="module")
def client():
    seed.main()
    with TestClient(app) as c:
        yield c


def token(client, email, clave=CLAVE):
    r = client.post("/api/auth/login", data={"username": email, "password": clave})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def perfil_id(client, nombre):
    perfiles = client.get("/api/admin/perfiles/activos", headers=token(client, "junior@folio.demo")).json()
    return next(p["id"] for p in perfiles if p["nombre"] == nombre)


FASES = [{"tipo": "planeacion", "inicio": "2026-07-06", "fin": "2026-07-17"},
         {"tipo": "ejecucion", "inicio": "2026-07-21", "fin": "2026-08-07"},
         {"tipo": "reporte", "inicio": "2026-08-12", "fin": "2026-08-21"}]


def usuario_id(client, email):
    usuarios = client.get("/api/admin/usuarios", headers=token(client, "general@folio.demo")).json()
    return next(u["id"] for u in usuarios if u["email"] == email)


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
    assert "/api/admin/roles" in spec["paths"]


def test_requiere_autenticacion(client):
    assert client.get("/api/auditorias").status_code == 401


def test_aislamiento_por_perfil(client):
    junior = token(client, "junior@folio.demo")       # solo TI & SI
    procesos = token(client, "procesos@folio.demo")   # solo Procesos
    general = token(client, "general@folio.demo")     # todos los perfiles

    def codigos(h):
        return {a["codigo"] for a in client.get("/api/auditorias", headers=h).json()}

    assert codigos(junior) == {"AI_TI_1_2027", "AI_TI_2_2027"}
    assert codigos(procesos) == {"AI_PRO_1_2027"}
    assert codigos(general) == {"AI_TI_1_2027", "AI_TI_2_2027", "AI_PRO_1_2027"}

    id_procesos = next(a["id"] for a in client.get("/api/auditorias", headers=procesos).json())
    assert client.get(f"/api/auditorias/{id_procesos}", headers=junior).status_code == 404
    # el junior no puede crear auditorías en un perfil que no tiene
    r = client.post("/api/auditorias", headers=junior, json={
        "codigo": "AI_X", "nombre": "No permitida", "objetivo": "Intento en otro perfil.",
        "periodo_desde": "2026-01-01", "periodo_hasta": "2026-02-01", "perfil_id": perfil_id(client, "Procesos"),
        "fases": FASES, "equipo": [{"usuario_id": 1, "cargo": "Auditor Junior"}]})
    assert r.status_code == 403


def test_flujo_completo(client):
    jun, sen, gen = (token(client, e) for e in ("junior@folio.demo", "senior@folio.demo", "general@folio.demo"))

    r = client.post("/api/auditorias", headers=jun, json={
        "codigo": "AI_TEST_1_2027", "nombre": "Auditoría de prueba", "objetivo": "Probar el flujo completo de Folio.",
        "periodo_desde": "2026-01-01", "periodo_hasta": "2026-06-30", "perfil_id": perfil_id(client, "TI & SI"),
        "fases": FASES, "equipo": [{"usuario_id": usuario_id(client, "junior@folio.demo"), "cargo": "Auditor Junior"}]})
    assert r.status_code == 201, r.text
    aid = r.json()["id"]

    alcance_id = client.post(f"/api/auditorias/{aid}/alcances", headers=jun,
                             json={"referencia": "AP.PT.A1", "nombre": "Gestión de accesos"}).json()["id"]
    assert client.post(f"/api/auditorias/alcances/{alcance_id}/hallazgos", headers=jun,
                       json={**HALLAZGO, "planes": []}).status_code == 422
    hid = client.post(f"/api/auditorias/alcances/{alcance_id}/hallazgos", headers=jun, json=HALLAZGO).json()["id"]
    assert client.post(f"/api/auditorias/{aid}/enviar-revision", headers=jun).json()["estado"] == "en_revision"

    # El junior no comenta ni aprueba; el senior comenta
    assert client.post(f"/api/auditorias/hallazgos/{hid}/comentarios", headers=jun,
                       json={"campo": "causas", "texto": "x" * 5}).status_code == 403
    assert client.post(f"/api/auditorias/{aid}/aprobar", headers=sen).status_code == 403
    cid = client.post(f"/api/auditorias/hallazgos/{hid}/comentarios", headers=sen,
                      json={"campo": "causas", "texto": "Precisar por qué no hay responsable."}).json()["id"]
    assert client.post(f"/api/auditorias/{aid}/aprobar", headers=gen).status_code == 409

    assert client.post(f"/api/auditorias/{aid}/devolver", headers=sen).status_code == 200
    corregido = {k: v for k, v in HALLAZGO.items() if k != "planes"}
    corregido["causas"] = "El procedimiento no asigna un responsable de la revisión."
    assert client.put(f"/api/auditorias/hallazgos/{hid}", headers=jun, json=corregido).status_code == 200
    assert client.patch(f"/api/auditorias/comentarios/{cid}/resolver", headers=sen).status_code == 200
    client.post(f"/api/auditorias/{aid}/enviar-revision", headers=jun)
    r = client.post(f"/api/auditorias/{aid}/aprobar", headers=gen)
    assert r.status_code == 200 and r.json()["estado"] == "aprobada"
    assert client.put(f"/api/auditorias/hallazgos/{hid}", headers=jun, json=corregido).status_code == 409
    r = client.get(f"/api/auditorias/{aid}/informe.docx", headers=jun)
    assert r.status_code == 200 and r.content[:2] == b"PK"


def test_administracion_de_usuarios_roles_y_perfiles(client):
    gen = token(client, "general@folio.demo")
    jun = token(client, "junior@folio.demo")
    assert client.get("/api/admin/usuarios", headers=jun).status_code == 403

    # Perfil nuevo y rol nuevo con permisos del catálogo
    nuevo_perfil = client.post("/api/admin/perfiles", headers=gen,
                               json={"nombre": "Financiero", "descripcion": "Auditorías financieras"}).json()
    assert client.post("/api/admin/roles", headers=gen,
                       json={"nombre": "Consulta", "permisos": ["permiso.inventado"]}).status_code == 422
    rol = client.post("/api/admin/roles", headers=gen,
                      json={"nombre": "Consulta", "permisos": ["auditorias.ver", "informe.descargar"]}).json()

    # Contraseña débil rechazada; usuario creado debe cambiar su contraseña
    datos = {"nombre": "Camila Consulta", "cargo": "Analista", "email": "camila@folio.demo",
             "rol_id": rol["id"], "perfiles": [{"perfil_id": nuevo_perfil["id"], "nivel": "ver"}],
             "password_inicial": "corta"}
    assert client.post("/api/admin/usuarios", headers=gen, json=datos).status_code == 422
    datos["password_inicial"] = "Temporal2026#"
    assert client.post("/api/admin/usuarios", headers=gen, json=datos).status_code == 422  # cargo "Analista" no existe
    datos["cargo"] = "Auditor Junior"
    usuario = client.post("/api/admin/usuarios", headers=gen, json=datos).json()
    assert usuario["debe_cambiar_password"] is True

    cam = token(client, "camila@folio.demo", "Temporal2026#")
    assert client.get("/api/auditorias", headers=cam).status_code == 403  # primero debe cambiarla
    assert client.post("/api/auth/cambiar-password", headers=cam,
                       json={"actual": "Temporal2026#", "nueva": "MiClave2026$Segura"}).status_code == 204
    assert client.get("/api/auditorias", headers=cam).json() == []      # su perfil no tiene auditorías
    assert client.post("/api/auditorias", headers=cam, json={}).status_code in (403, 422)

    # No se puede eliminar un rol o un perfil en uso
    assert client.delete(f"/api/admin/roles/{rol['id']}", headers=gen).status_code == 409
    assert client.delete(f"/api/admin/perfiles/{nuevo_perfil['id']}", headers=gen).status_code == 409

    # Protección: no se puede dejar la aplicación sin administradores
    roles = client.get("/api/admin/roles", headers=gen).json()
    general = next(r for r in roles if r["nombre"] == "Auditor General")
    sin_admin = {**general, "permisos": [p for p in general["permisos"] if p != "usuarios.administrar"]}
    assert client.put(f"/api/admin/roles/{general['id']}", headers=gen, json=sin_admin).status_code == 409

    # Exportación de usuarios, roles y permisos
    r = client.get("/api/admin/usuarios/exportar", headers=gen)
    assert r.status_code == 200 and "camila@folio.demo" in r.text


def test_niveles_por_perfil_y_por_auditoria(client):
    gen = token(client, "general@folio.demo")
    jun = token(client, "junior@folio.demo")
    sen = token(client, "senior@folio.demo")

    def por_codigo(h):
        return {a["codigo"]: a for a in client.get("/api/auditorias", headers=h).json()}

    # Excepción del seed: el junior solo ve AI_TI_2_2027
    aud = por_codigo(jun)
    assert aud["AI_TI_1_2027"]["acceso"] == "editar" and aud["AI_TI_2_2027"]["acceso"] == "ver"
    ti2 = aud["AI_TI_2_2027"]["id"]
    assert client.get(f"/api/auditorias/{ti2}", headers=jun).json()["acceso"] == "ver"
    assert client.post(f"/api/auditorias/{ti2}/alcances", headers=jun,
                       json={"referencia": "AP.PT.A9", "nombre": "Intento"}).status_code == 403
    assert client.get(f"/api/auditorias/{ti2}/informe.docx", headers=jun).status_code == 200

    # El senior tiene Procesos en "solo ver": consulta, pero no crea auditorías ahí
    pro = por_codigo(sen)["AI_PRO_1_2027"]
    assert pro["acceso"] == "ver"
    r = client.post("/api/auditorias", headers=sen, json={
        "codigo": "AI_PRO_X", "nombre": "No permitida", "objetivo": "Perfil en solo lectura.",
        "periodo_desde": "2026-01-01", "periodo_hasta": "2026-02-01", "perfil_id": perfil_id(client, "Procesos"),
        "fases": FASES, "equipo": [{"usuario_id": usuario_id(client, "senior@folio.demo"), "cargo": "Auditor Senior"}]})
    assert r.status_code == 403

    # El administrador lista las auditorías del perfil y cambia el acceso del junior
    ti = perfil_id(client, "TI & SI")
    lista = client.get(f"/api/admin/perfiles/{ti}/auditorias", headers=gen).json()
    ids = {a["codigo"]: a["id"] for a in lista}
    usuarios = client.get("/api/admin/usuarios", headers=gen).json()
    junior = next(u for u in usuarios if u["email"] == "junior@folio.demo")
    datos = {"nombre": junior["nombre"], "cargo": junior["cargo"], "telefono": "", "email": junior["email"],
             "rol_id": junior["rol"]["id"], "activo": True,
             "perfiles": [{"perfil_id": ti, "nivel": "ver"}],
             "accesos": [{"auditoria_id": ids["AI_TI_1_2027"], "nivel": "ninguno"},
                         {"auditoria_id": ids["AI_TI_2_2027"], "nivel": "editar"}]}
    r = client.put(f"/api/admin/usuarios/{junior['id']}", headers=gen, json=datos)
    assert r.status_code == 200, r.text
    assert len(r.json()["accesos"]) == 2

    aud = por_codigo(jun)  # el cambio aplica de inmediato, sin volver a iniciar sesión
    assert "AI_TI_1_2027" not in aud and aud["AI_TI_2_2027"]["acceso"] == "editar"
    assert client.get(f"/api/auditorias/{ids['AI_TI_1_2027']}", headers=jun).status_code == 404

    # Una excepción sobre una auditoría de un perfil no asignado se rechaza
    otra = {**datos, "accesos": [{"auditoria_id": pro["id"], "nivel": "ver"}]}
    assert client.put(f"/api/admin/usuarios/{junior['id']}", headers=gen, json=otra).status_code == 422


def test_fases_ampliacion_y_equipo(client):
    sen = token(client, "senior@folio.demo")
    jun = token(client, "junior@folio.demo")
    ti = perfil_id(client, "TI & SI")
    # Pruebas anteriores dejaron al junior en "solo ver": se restablece a "editar"
    gen = token(client, "general@folio.demo")
    junior = next(u for u in client.get("/api/admin/usuarios", headers=gen).json() if u["email"] == "junior@folio.demo")
    client.put(f"/api/admin/usuarios/{junior['id']}", headers=gen, json={
        "nombre": junior["nombre"], "cargo": junior["cargo"], "telefono": "", "email": junior["email"],
        "rol_id": junior["rol"]["id"], "activo": True, "perfiles": [{"perfil_id": ti, "nivel": "editar"}], "accesos": []})
    base = {"nombre": "Auditoría de cronograma", "objetivo": "Probar fases y equipo.",
            "periodo_desde": "2026-01-01", "periodo_hasta": "2026-06-30", "perfil_id": ti,
            "equipo": [{"usuario_id": usuario_id(client, "senior@folio.demo"), "cargo": "Auditor Senior"}]}

    # Fases traslapadas o incompletas se rechazan
    malas = [dict(FASES[0]), dict(FASES[1], inicio="2026-07-15"), dict(FASES[2])]
    assert client.post("/api/auditorias", headers=sen, json={**base, "codigo": "AI_F0", "fases": malas}).status_code == 422
    assert client.post("/api/auditorias", headers=sen, json={**base, "codigo": "AI_F0", "fases": FASES[:2]}).status_code == 422
    # Un integrante sin el perfil se rechaza
    ajeno = {**base, "codigo": "AI_F0", "fases": FASES,
             "equipo": [{"usuario_id": usuario_id(client, "procesos@folio.demo"), "cargo": "Auditor Junior"}]}
    assert client.post("/api/auditorias", headers=sen, json=ajeno).status_code == 422

    r = client.post("/api/auditorias", headers=sen, json={**base, "codigo": "AI_F1", "fases": FASES})
    assert r.status_code == 201, r.text
    aud = r.json()
    assert [f["tipo"] for f in aud["fases"]] == ["planeacion", "ejecucion", "reporte", "seguimiento"]
    assert aud["fases"][0]["dias_habiles"] == 10
    cargos = {m["cargo_texto"] for m in aud["equipo"]}
    assert cargos == {"Auditor Senior de TI & SI", "Auditor General"}  # el Auditor General se agrega al crear

    # Candidatos del perfil TI & SI: incluye al junior, excluye al de Procesos
    nombres = {c["nombre"] for c in client.get(f"/api/auditorias/equipo/candidatos?perfil_id={ti}", headers=sen).json()}
    assert "Julián Junior" in nombres and "Pedro Procesos" not in nombres

    # El junior no puede ampliar; el senior sí, y la fase de reporte se corre
    url = f"/api/auditorias/{aud['id']}/fases/ejecucion/ampliar"
    assert client.post(url, headers=jun, json={"nuevo_fin": "2026-08-11", "motivo": "Evidencia entregada tarde."}).status_code == 403
    assert client.post(url, headers=sen, json={"nuevo_fin": "2026-08-01", "motivo": "Antes del fin actual."}).status_code == 422
    r = client.post(url, headers=sen, json={"nuevo_fin": "2026-08-11", "motivo": "Evidencia entregada tarde."})
    assert r.status_code == 200, r.text
    fases = {f["tipo"]: f for f in r.json()["fases"]}
    assert fases["ejecucion"]["fin"] == "2026-08-11" and fases["ejecucion"]["fin_original"] == "2026-08-07"
    assert fases["ejecucion"]["ampliaciones"][0]["dias_habiles"] == 2
    assert fases["reporte"]["inicio"] == "2026-08-14" and fases["reporte"]["fin"] == "2026-08-25"

    # Editar el equipo y generar el informe con las imágenes
    r = client.put(f"/api/auditorias/{aud['id']}/equipo", headers=sen, json={"miembros": [
        {"usuario_id": usuario_id(client, "senior@folio.demo"), "cargo": "Auditor Senior"},
        {"usuario_id": usuario_id(client, "junior@folio.demo"), "cargo": "Auditor Junior"}]})
    # Al editar se respeta el equipo tal cual (sin volver a agregar al Auditor General)
    assert r.status_code == 200 and len(r.json()["equipo"]) == 2
    assert {m["cargo"] for m in r.json()["equipo"]} == {"Auditor Senior", "Auditor Junior"}
    assert client.put(f"/api/auditorias/{aud['id']}/equipo", headers=sen, json={"miembros": [
        {"usuario_id": usuario_id(client, "senior@folio.demo"), "cargo": "Gerente"}]}).status_code == 422
    r = client.get(f"/api/auditorias/{aud['id']}/informe.docx", headers=sen)
    assert r.status_code == 200 and r.content.count(b"word/media/") >= 2


def test_alcance_con_macrotemas(client):
    jun = token(client, "junior@folio.demo")
    aud = next(a for a in client.get("/api/auditorias", headers=jun).json() if a["codigo"] == "AI_TI_2_2027")
    detalle = client.get(f"/api/auditorias/{aud['id']}", headers=jun).json()
    fijo = detalle["aspectos_generales"]
    assert fijo["titulo"].startswith("En la validación de aspectos generales")
    assert any(detalle["nombre"] in i for i in fijo["items"])  # el nombre de la auditoría se inserta solo

    # El junior tiene "solo ver" en AI_TI_2 desde el seed... salvo que otra prueba lo haya cambiado
    sen = token(client, "senior@folio.demo")
    url = f"/api/auditorias/{aud['id']}/macrotemas"
    assert client.post(url, headers=sen, json={"titulo": "Gestión de accesos", "items": ["  "]}).status_code == 422
    m1 = client.post(url, headers=sen, json={"titulo": "Gestión de accesos",
                                             "items": ["Revisión de altas y bajas", "Revisión de privilegios"]}).json()
    m2 = client.post(url, headers=sen, json={"titulo": "Vulnerabilidades", "items": ["Escaneo trimestral"]}).json()
    orden = client.post(f"/api/auditorias/macrotemas/{m2['id']}/mover", headers=sen, json={"direccion": "subir"}).json()
    assert [m["titulo"] for m in orden] == ["Vulnerabilidades", "Gestión de accesos"]
    r = client.put(f"/api/auditorias/macrotemas/{m1['id']}", headers=sen,
                   json={"titulo": "Gestión de accesos lógicos", "items": ["Revisión de altas y bajas"]})
    assert r.status_code == 200 and r.json()["items"] == ["Revisión de altas y bajas"]
    assert client.delete(f"/api/auditorias/macrotemas/{m2['id']}", headers=sen).status_code == 204
    detalle = client.get(f"/api/auditorias/{aud['id']}", headers=sen).json()
    assert [m["titulo"] for m in detalle["macrotemas"]] == ["Gestión de accesos lógicos"]
    informe = client.get(f"/api/auditorias/{aud['id']}/informe.docx", headers=sen)
    assert informe.status_code == 200


def test_foto_de_perfil(client):
    from io import BytesIO
    from PIL import Image
    jun = token(client, "junior@folio.demo")
    gen = token(client, "general@folio.demo")
    png = BytesIO()
    Image.new("RGB", (800, 600), "#336699").save(png, "PNG")

    assert client.put("/api/auth/foto", headers=jun,
                      files={"archivo": ("x.txt", b"no soy imagen", "text/plain")}).status_code == 415
    assert client.put("/api/auth/foto", headers=jun,
                      files={"archivo": ("falsa.png", b"no soy imagen", "image/png")}).status_code == 422
    r = client.put("/api/auth/foto", headers=jun, files={"archivo": ("foto.png", png.getvalue(), "image/png")})
    assert r.status_code == 200 and r.json()["tiene_foto"] is True
    uid = r.json()["id"]
    foto = client.get(f"/api/usuarios/{uid}/foto", headers=gen)
    assert foto.status_code == 200 and Image.open(BytesIO(foto.content)).size == (400, 400)
    assert client.get(f"/api/usuarios/{uid}/foto").status_code == 401
    assert client.delete("/api/auth/foto", headers=jun).json()["tiene_foto"] is False
    assert client.get(f"/api/usuarios/{uid}/foto", headers=gen).status_code == 404


def test_bitacora_solo_con_permiso(client):
    assert client.get("/api/bitacora", headers=token(client, "junior@folio.demo")).status_code == 403
    r = client.get("/api/bitacora", headers=token(client, "general@folio.demo"))
    assert r.status_code == 200 and any(e["accion"] == "aprobar" for e in r.json())


def test_bloqueo_por_intentos(client):
    for _ in range(3):
        client.post("/api/auth/login", data={"username": "centros@folio.demo", "password": "mala"})
    r = client.post("/api/auth/login", data={"username": "centros@folio.demo", "password": CLAVE})
    assert r.status_code == 423
