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


def entrar(monkeypatch, correo, oid=None, tid=ORG, nombre="Alumno de Prueba", admin=False):
    c = app.test_client()
    r = c.get("/entrar/microsoft" + ("?admin=1" if admin else ""), base_url="https://localhost")
    nonce = re.search(r"nonce=([^&]+)", r.location)[1]
    monkeypatch.setattr(microsoft, "leer_token", lambda token, n: dict(tid=tid, oid=oid or correo, preferred_username=correo, email=correo, name=nombre))
    r = c.post("/entrar/microsoft/respuesta", data=dict(state=nonce[:12], id_token="x"), base_url="https://localhost")
    c.destino = r.location; c.get_ = lambda u: c.get(u, base_url="https://localhost"); c.post_ = lambda u, **d: c.post(u, data=d, base_url="https://localhost")
    return c


def sql(q, *p):
    b = db.Base(False)
    try: return b.filas(q, *p)
    finally: b.cerrar()


def test_sin_ingresar_todo_esta_cerrado():
    c = app.test_client()
    for u in ("/", "/clientes", "/dashboard", "/administrador", "/maestras/usuarios"): assert c.get(u).location == "/entrar"


def test_alumno_nuevo_entra_como_asesor(monkeypatch):
    c = entrar(monkeypatch, "alumno1@example.org"); assert c.destino == "/clientes"
    u = sql("SELECT u.rol, a.nombre AS asesor FROM usuarios u JOIN asesores a ON a.id = u.asesor_id WHERE u.correo = ?", "alumno1@example.org")[0]
    assert u["rol"] == "ASESOR" and re.fullmatch(r"Asesor \d+", u["asesor"])
    assert c.get_("/clientes").status_code == 200
    for u in ("/", "/dashboard", "/maestras/usuarios", "/datos", "/automatizaciones"): assert c.get_(u).status_code == 403
    entrar(monkeypatch, "alumno1@example.org"); assert len(sql("SELECT id FROM usuarios WHERE correo = ?", "alumno1@example.org")) == 1


def test_cuenta_personal_tambien_entra(monkeypatch):
    assert entrar(monkeypatch, "alguien@outlook.example", tid=microsoft.PERSONALES).destino == "/clientes"


def test_solo_organizaciones_permitidas(monkeypatch):
    monkeypatch.setattr(microsoft, "ORGANIZACIONES", {ORG})
    assert entrar(monkeypatch, "dentro@example.org").destino == "/clientes"
    assert entrar(monkeypatch, "fuera@example.org", tid="22222222-2222-2222-2222-222222222222").destino == "/entrar"


def test_la_clave_convierte_en_administrador(monkeypatch):
    c = entrar(monkeypatch, "alumno2@example.org", admin=True); assert c.destino == "/administrador"
    assert c.post_("/administrador", clave="otra").status_code == 403 and c.get_("/dashboard").status_code == 403
    assert c.post_("/administrador", clave=CLAVE).location == "/" and c.get_("/dashboard").status_code == 200
    assert sql("SELECT rol FROM usuarios WHERE correo = ?", "alumno2@example.org")[0]["rol"] == "ASESOR"      # vale solo para la sesión
    c.post_("/administrador/salir"); assert c.get_("/dashboard").status_code == 403


def test_cinco_errores_bloquean(monkeypatch):
    c = entrar(monkeypatch, "alumno3@example.org")
    for _ in range(5): assert c.post_("/administrador", clave="mala").status_code == 403
    assert c.post_("/administrador", clave=CLAVE).status_code == 429


def test_el_rol_guardado_no_basta_con_clave(monkeypatch):
    c = entrar(monkeypatch, "jefe@example.org", tid=microsoft.PERSONALES)
    assert c.destino == "/clientes" and c.get_("/dashboard").status_code == 403


def test_cambiar_la_clave_cierra_a_los_administradores(monkeypatch):
    c = entrar(monkeypatch, "alumno4@example.org"); c.post_("/administrador", clave=CLAVE); assert c.get_("/dashboard").status_code == 200
    monkeypatch.setattr(acceso, "CLAVE_ADMIN", "una-clave-nueva"); assert c.get_("/dashboard").status_code == 403


def test_sin_clave_manda_el_rol_guardado(monkeypatch):
    monkeypatch.setattr(acceso, "CLAVE_ADMIN", "")
    c = entrar(monkeypatch, "jefe@example.org", tid=microsoft.PERSONALES); assert c.destino == "/" and c.get_("/administrador").status_code == 404
    assert entrar(monkeypatch, "alumno5@example.org").get_("/dashboard").status_code == 403


def test_vista_de_asesor_desde_la_clave(monkeypatch):
    c = entrar(monkeypatch, "alumno6@example.org"); c.post_("/administrador", clave=CLAVE)
    c.post_("/ver-como", asesor=1); assert c.get_("/dashboard").status_code == 403
    c.post_("/ver-como/salir"); assert c.get_("/dashboard").status_code == 200


def test_la_orden_solo_avanza_por_el_diagrama(monkeypatch):
    c = entrar(monkeypatch, "alumno7@example.org")
    datos = dict(documento="71234567", nombre="Cliente Prueba", correo="cliente@example.com", placa="ZZZ-999", marca="Kia", modelo="Rio", anio="2020", servicio="1")
    i = int(c.post_("/ordenes/nueva", **datos).location.rsplit("/", 1)[1])
    estado = lambda: sql("SELECT estado FROM ordenes WHERE id = ?", i)[0]["estado"]
    c.post_(f"/ordenes/{i}/entregar"); assert estado() == "COTIZADA"           # no se puede saltar el pago
    for accion, queda in (("aprobar", "EN_TALLER"), ("terminar", "LISTA"), ("pagar", "PAGADA"), ("entregar", "ENTREGADA")):
        c.post_(f"/ordenes/{i}/{accion}"); assert estado() == queda
    assert len(sql("SELECT id FROM pagos WHERE orden_id = ?", i)) == 1
    quien = sql("SELECT a.nombre FROM ordenes o JOIN asesores a ON a.id = o.asesor_id WHERE o.id = ?", i)[0]["nombre"]; assert re.fullmatch(r"Asesor \d+", quien)


def test_rechaza_formularios_de_otro_sitio(monkeypatch):
    c = entrar(monkeypatch, "alumno8@example.org")
    assert c.post("/ordenes/nueva", base_url="https://localhost", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403


def test_todas_las_pantallas_abren_para_el_administrador(monkeypatch):
    c = entrar(monkeypatch, "alumno9@example.org"); c.post_("/administrador", clave=CLAVE)
    for u in ("/", "/proceso", "/clientes", "/ordenes", "/ordenes/nueva", "/ordenes/1", "/automatizaciones", "/datos", "/dashboard", "/indicador", "/graficos", "/preguntas",
              "/reportes/ordenes", "/caso", "/arquitectura", "/modelo", "/hallazgos", "/powerbi", "/mi-usuario", "/maestras/servicios", "/maestras/asesores", "/maestras/clientes",
              "/maestras/vehiculos", "/maestras/usuarios"): assert c.get_(u).status_code == 200, u
