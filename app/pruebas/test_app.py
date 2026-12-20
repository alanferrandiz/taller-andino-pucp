"""Pruebas de la app con la base local de muestra. No necesitan Azure ni Microsoft: la respuesta de Microsoft se simula.

    pip install pytest
    python -m pytest pruebas
"""
import os, re, sys, tempfile
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.update(TALLER_DB=str(Path(tempfile.mkdtemp()) / "prueba.db"), MS_CLIENT_ID="cliente-de-prueba", SECRET_KEY="solo-para-pruebas",
                  ADMIN_CORREO="jefe@example.org", DEMO_ASESOR="asesor@example.org")
for k in ("AZURE_SQL_CONNECTION_STRING", "LOGIC_APP_URL", "CLAVE_ADMIN", "ORGANIZACIONES"): os.environ[k] = ""
import acceso, db, microsoft
from app import app

CLAVE = "clave-ficticia-de-prueba"
ORG = "11111111-1111-1111-1111-111111111111"


@pytest.fixture(autouse=True)
def limpio(monkeypatch):
    monkeypatch.setattr(acceso, "CLAVE_ADMIN", CLAVE); monkeypatch.setattr(microsoft, "ORGANIZACIONES", set()); acceso._errores.clear()


def entrar(monkeypatch, correo, oid=None, tid=ORG, nombre="Alumno de Prueba", clave=CLAVE):
    c = app.test_client()
    r = c.get("/entrar/microsoft", base_url="https://localhost")
    nonce = re.search(r"nonce=([^&]+)", r.location)[1]
    monkeypatch.setattr(microsoft, "leer_token", lambda token, n: dict(tid=tid, oid=oid or correo, preferred_username=correo, email=correo, name=nombre))
    r = c.post("/entrar/microsoft/respuesta", data=dict(state=nonce[:12], id_token="x"), base_url="https://localhost")
    c.destino = r.location
    if r.location == "/clave" and clave: r = c.post("/clave", data=dict(clave=clave), base_url="https://localhost"); c.destino = r.location or r.status_code
    c.get_ = lambda u: c.get(u, base_url="https://localhost"); c.post_ = lambda u, **d: c.post(u, data=d, base_url="https://localhost")
    return c


def sql(q, *p):
    b = db.Base(False)
    try: return b.filas(q, *p)
    finally: b.cerrar()


TODAS = ("/", "/clientes", "/ordenes", "/ordenes/nueva", "/dashboard", "/maestras/usuarios", "/datos", "/automatizaciones", "/mi-usuario", "/correos/1/COTIZADA")
usuarios = lambda correo: sql("SELECT u.rol, a.nombre AS asesor FROM usuarios u LEFT JOIN asesores a ON a.id = u.asesor_id WHERE u.correo = ?", correo)


def test_sin_ingresar_todo_esta_cerrado():
    c = app.test_client()
    for u in TODAS + ("/clave",): assert c.get(u).location == "/entrar", u


def test_con_microsoft_pero_sin_clave_no_entra(monkeypatch):
    c = entrar(monkeypatch, "sinclave@example.org", clave=None); assert c.destino == "/clave" and c.get_("/clave").status_code == 200
    for u in TODAS: assert c.get_(u).location == "/entrar", u
    assert c.post_("/clave", clave="otra").status_code == 403 and c.get_("/clientes").location == "/entrar"
    assert usuarios("sinclave@example.org") == []      # tampoco queda registrado


def test_con_la_clave_entra_como_administrador(monkeypatch):
    for correo, tid in (("alumno1@example.org", ORG), ("alguien@outlook.example", microsoft.PERSONALES)):
        c = entrar(monkeypatch, correo, tid=tid); assert c.destino == "/"
        for u in TODAS: assert c.get_(u).status_code == 200, u
        assert re.fullmatch(r"Asesor \d+", usuarios(correo)[0]["asesor"])
        entrar(monkeypatch, correo, tid=tid); assert len(usuarios(correo)) == 1


def test_el_administrador_guardado_tambien_necesita_la_clave(monkeypatch):
    c = entrar(monkeypatch, "jefe@example.org", tid=microsoft.PERSONALES, clave=None); assert c.get_("/clientes").location == "/entrar"


def test_al_salir_se_pide_de_nuevo(monkeypatch):
    c = entrar(monkeypatch, "alumno2@example.org"); c.post_("/salir"); assert c.get_("/clientes").location == "/entrar" and c.get_("/clave").location == "/entrar"


def test_solo_organizaciones_permitidas(monkeypatch):
    monkeypatch.setattr(microsoft, "ORGANIZACIONES", {ORG})
    assert entrar(monkeypatch, "dentro@example.org").destino == "/"
    assert entrar(monkeypatch, "fuera@example.org", tid="22222222-2222-2222-2222-222222222222").destino == "/entrar"


def test_cinco_errores_bloquean(monkeypatch):
    c = entrar(monkeypatch, "alumno3@example.org", clave=None)
    for _ in range(5): assert c.post_("/clave", clave="mala").status_code == 403
    assert c.post_("/clave", clave=CLAVE).status_code == 429


def test_cambiar_la_clave_cierra_las_sesiones(monkeypatch):
    c = entrar(monkeypatch, "alumno4@example.org"); assert c.get_("/dashboard").status_code == 200
    monkeypatch.setattr(acceso, "CLAVE_ADMIN", "una-clave-nueva"); assert c.get_("/clientes").location == "/entrar"


def test_una_sesion_anterior_sin_clave_se_cierra(monkeypatch):
    monkeypatch.setattr(acceso, "CLAVE_ADMIN", ""); c = entrar(monkeypatch, "alumno5@example.org"); assert c.get_("/clientes").status_code == 200
    monkeypatch.setattr(acceso, "CLAVE_ADMIN", CLAVE); assert c.get_("/clientes").location == "/entrar"


def test_sin_clave_configurada_manda_el_rol_guardado(monkeypatch):
    monkeypatch.setattr(acceso, "CLAVE_ADMIN", "")
    c = entrar(monkeypatch, "jefe@example.org", tid=microsoft.PERSONALES); assert c.destino == "/" and c.get_("/clave").status_code == 404
    assert entrar(monkeypatch, "alumno10@example.org").get_("/dashboard").status_code == 403


def test_vista_de_asesor(monkeypatch):
    c = entrar(monkeypatch, "alumno6@example.org")
    c.post_("/ver-como", asesor=1); assert c.get_("/dashboard").status_code == 403
    c.post_("/ver-como/salir"); assert c.get_("/dashboard").status_code == 200


def test_la_orden_solo_avanza_por_el_diagrama(monkeypatch):
    c = entrar(monkeypatch, "alumno7@example.org")
    datos = dict(documento="71234567", nombre="Cliente Prueba", correo="cliente@example.com", placa="ZZZ-999", marca="Kia", modelo="Rio", anio="2020", servicio="1", asesor="1")
    i = int(c.post_("/ordenes/nueva", **datos).location.rsplit("/", 1)[1])
    estado = lambda: sql("SELECT estado FROM ordenes WHERE id = ?", i)[0]["estado"]
    c.post_(f"/ordenes/{i}/entregar"); assert estado() == "COTIZADA"           # no se puede saltar el pago
    for accion, queda in (("aprobar", "EN_TALLER"), ("terminar", "LISTA"), ("pagar", "PAGADA"), ("entregar", "ENTREGADA")):
        c.post_(f"/ordenes/{i}/{accion}"); assert estado() == queda
    assert len(sql("SELECT id FROM pagos WHERE orden_id = ?", i)) == 1


def test_rechaza_formularios_de_otro_sitio(monkeypatch):
    c = entrar(monkeypatch, "alumno8@example.org")
    assert c.post("/ordenes/nueva", base_url="https://localhost", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403


def test_todas_las_pantallas_abren_para_el_administrador(monkeypatch):
    c = entrar(monkeypatch, "alumno9@example.org")
    for u in ("/", "/proceso", "/clientes", "/ordenes", "/ordenes/nueva", "/ordenes/1", "/automatizaciones", "/datos", "/dashboard", "/indicador", "/graficos", "/preguntas",
              "/reportes/ordenes", "/caso", "/arquitectura", "/modelo", "/hallazgos", "/powerbi", "/mi-usuario", "/maestras/servicios", "/maestras/asesores", "/maestras/clientes",
              "/maestras/vehiculos", "/maestras/usuarios"): assert c.get_(u).status_code == 200, u


def test_documentacion_abre_y_pide_clave(monkeypatch):
    c = entrar(monkeypatch, "doc@example.org")
    for u in ("fabric", "correos", "sql"):
        r = c.get_(f"/documentacion/{u}"); t = r.get_data(as_text=True)
        assert r.status_code == 200 and "<h1>" in t
        for img in set(re.findall(r'src="(/static/fabric/[^"]+)"', t)): assert c.get_(img).status_code == 200, img
        assert app.test_client().get(f"/documentacion/{u}").location == "/entrar"
