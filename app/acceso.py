"""Login y permisos. Dos roles:

ADMIN    entra a todo: proyecto, operación, reportes y dashboards.
CLIENTE  solo crea órdenes para sí mismo y ve su cuenta con sus órdenes.

La regla es «cerrado por defecto»: una ruta que no está en PUBLICAS ni en DEL_CLIENTE exige ADMIN.
"""
import os, secrets, time
from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
import correo, db

PUBLICAS = {"static", "acceso.entrar", "acceso.registro"}
DEL_CLIENTE = {"nueva", "crear", "mi_cuenta", "mi_orden", "acceso.salir", "acceso.clave"}
_FALLOS = {}                                   # correo -> horas de los intentos fallidos
_FALSO = generate_password_hash(secrets.token_hex(8))
zona = Blueprint("acceso", __name__)


def guardar(b, **d):
    """Escribe en usuarios sin anotar la sentencia en la bitácora que se muestra en clase."""
    antes, b.registrar = b.registrar, False
    try: return b.insertar("usuarios", creado=db.txt(db.ahora()), **d)
    finally: b.registrar = antes


def cambiar_clave(b, uid, clave):
    antes, b.registrar = b.registrar, False
    b.ejecutar("UPDATE usuarios SET clave = ? WHERE id = ?", generate_password_hash(clave), uid); b.registrar = antes


def asegurar_admin():
    """Usa ADMIN_CORREO y ADMIN_CLAVE. Si no hay administrador ni clave, crea una al azar y la muestra en la ventana negra."""
    b = db.Base(False)
    try: b.una("SELECT id FROM usuarios")
    except Exception: b.cerrar(); raise SystemExit("\n  Falta la tabla de usuarios. Ejecute sql/05_usuarios_azure.sql en su base de Azure SQL.\n")
    try:
        mail = (os.environ.get("ADMIN_CORREO") or "alanferrandiz@msn.com").lower(); clave = os.environ.get("ADMIN_CLAVE")
        u = b.una("SELECT * FROM usuarios WHERE correo = ?", mail)
        if u and clave and not check_password_hash(u["clave"], clave): cambiar_clave(b, u["id"], clave)
        elif not u and (clave or not b.una("SELECT id FROM usuarios WHERE rol = 'ADMIN'")):
            nueva = clave or secrets.token_urlsafe(9)
            guardar(b, correo=mail, clave=generate_password_hash(nueva), rol="ADMIN", nombre="Administrador", cliente_id=None)
            if not clave: print(f"\n  Usuario administrador: {mail}\n  Contraseña:            {nueva}\n  Anótela: no se vuelve a mostrar. Para elegir otra, use ADMIN_CLAVE en configuracion.env.\n", flush=True)
        # Cliente de muestra: toma al cliente ficticio con más órdenes. Entra con Microsoft, o con la clave que le ponga el administrador
        demo = os.environ.get("DEMO_CLIENTE", "aferrandiz@coreanalitica.com").lower()
        if demo and not b.una("SELECT id FROM usuarios WHERE correo = ?", demo):
            c = b.una("""SELECT c.id, COUNT(*) AS n FROM clientes c JOIN vehiculos v ON v.cliente_id = c.id JOIN ordenes o ON o.vehiculo_id = v.id
                WHERE c.id NOT IN (SELECT cliente_id FROM usuarios WHERE cliente_id IS NOT NULL) GROUP BY c.id ORDER BY COUNT(*) DESC, c.id""")
            if c:
                b.ejecutar("UPDATE clientes SET nombre = ?, correo = ? WHERE id = ?", "Alan Cliente", demo, c["id"])
                guardar(b, correo=demo, clave="ms:pendiente", rol="CLIENTE", nombre="Alan Cliente", cliente_id=c["id"])
        b.confirmar()
    finally: b.cerrar()


def permisos():
    """Corre antes de cada pedido."""
    g.usuario = None
    if request.endpoint == "static": return
    if session.get("uid"):
        g.usuario = current_app.bd().una("SELECT id, correo, rol, nombre, cliente_id FROM usuarios WHERE id = ?", session["uid"])
        if not g.usuario: session.clear()
    if request.endpoint is None or request.endpoint in PUBLICAS: return
    if not g.usuario: return redirect(url_for("acceso.entrar"))
    if g.usuario["rol"] != "ADMIN" and request.endpoint not in DEL_CLIENTE: abort(403)


def casa(u): return url_for("inicio" if u["rol"] == "ADMIN" else "mi_cuenta")


def iniciar(u): session.clear(); session["uid"] = u["id"]


@zona.route("/entrar", methods=["GET", "POST"])
def entrar():
    if g.usuario and request.method == "GET": return redirect(casa(g.usuario))
    error = None; mail = request.form.get("correo", "").strip().lower()[:120]
    if request.method == "POST":
        ya = time.time(); malos = _FALLOS[mail] = [t for t in _FALLOS.get(mail, []) if ya - t < 600]
        if len(malos) >= 5: error = "Demasiados intentos. Espere 10 minutos."
        else:
            u = current_app.bd().una("SELECT * FROM usuarios WHERE correo = ?", mail)
            bien = check_password_hash(u["clave"] if u else _FALSO, request.form.get("clave", ""))
            if u and bien: _FALLOS.pop(mail, None); iniciar(u); return redirect(casa(u))
            malos.append(ya); error = "El correo o la contraseña no son correctos."
    return render_template("entrar.html", error=error, correo=mail, modo="entrar"), 401 if error else 200


@zona.route("/registro", methods=["GET", "POST"])
def registro():
    f, err, b = request.form, [], current_app.bd(); v = lambda k: f.get(k, "").strip()
    if request.method == "POST":
        mail = v("correo").lower()
        if not v("documento").isdigit() or not 8 <= len(v("documento")) <= 11: err.append("El documento debe tener entre 8 y 11 dígitos.")
        if not v("nombre") or not correo.valido(mail): err.append("Falta el nombre o un correo válido.")
        if len(f.get("clave", "")) < 8: err.append("La contraseña debe tener al menos 8 caracteres.")
        if not err and (b.una("SELECT id FROM clientes WHERE documento = ?", v("documento")) or b.una("SELECT id FROM usuarios WHERE correo = ?", mail)):
            # No se enlaza solo: cualquiera podría ver las órdenes de otro con saber su documento
            err.append("Ese documento o correo ya está registrado. Si ya es cliente, pida su acceso en el taller.")
        if not err:
            cid = b.insertar("clientes", documento=v("documento"), nombre=v("nombre")[:120], correo=mail, telefono=v("telefono")[:20], creado=db.txt(db.ahora()))
            uid = guardar(b, correo=mail, clave=generate_password_hash(f["clave"]), rol="CLIENTE", nombre=v("nombre")[:120], cliente_id=cid)
            b.confirmar(); iniciar({"id": uid}); flash("Su cuenta está lista. Ya puede generar su primera orden.")
            return redirect(url_for("mi_cuenta"))
    return render_template("entrar.html", errores=err, datos=f, modo="registro"), 400 if err else 200


@zona.post("/salir")
def salir(): session.clear(); return redirect(url_for("acceso.entrar"))


@zona.post("/mi-cuenta/clave")
def clave():
    b = current_app.bd(); u = b.una("SELECT * FROM usuarios WHERE id = ?", g.usuario["id"])
    if not check_password_hash(u["clave"], request.form.get("actual", "")): flash("La contraseña actual no es correcta.", "error")
    elif len(request.form.get("nueva", "")) < 8: flash("La contraseña nueva debe tener al menos 8 caracteres.", "error")
    else: cambiar_clave(b, u["id"], request.form["nueva"]); b.confirmar(); flash("Contraseña cambiada.")
    return redirect(casa(g.usuario))
