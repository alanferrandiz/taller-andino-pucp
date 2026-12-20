"""Login y permisos. Dos roles:

ADMIN   entra a todo: proyecto, operación, reportes, dashboards, tablas maestras y usuarios.
ASESOR  atiende en el taller: busca o registra clientes, crea órdenes y las avanza por el proceso.

Solo se entra con Microsoft: la app no guarda ni pide contraseñas.
El cliente no entra a la app: siempre lo registra un asesor, como indica el diagrama.
El administrador puede ver la app como un asesor: mientras dura, tiene solo los permisos de ese rol.
Con CLAVE_ADMIN configurada, nadie entra sin escribir esa clave después de ingresar con Microsoft. Quien la escribe es administrador.
Sin CLAVE_ADMIN, manda el rol guardado en la tabla usuarios.
La regla es «cerrado por defecto»: una ruta que no está en PUBLICAS ni en DEL_ASESOR exige ADMIN.
"""
import hashlib, hmac, os, time
from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request, session, url_for
import db

PUBLICAS = {"static", "acceso.entrar", "acceso.clave"}
DEL_ASESOR = {"proceso", "clientes", "nueva", "crear", "ordenes", "detalle", "avanzar", "agregar_linea", "quitar_linea", "eliminar", "ver_correo",
              "acceso.mi_usuario", "acceso.salir", "acceso.dejar_de_ver"}
PENDIENTE = "ms:pendiente"                     # columna clave: la identidad de Microsoft, que se anota en el primer ingreso
CLAVE_ADMIN = (os.environ.get("CLAVE_ADMIN") or "").strip()      # la clave vive solo en el servidor. Nunca en GitHub ni en la base
INTENTOS, ESPERA = 5, 15 * 60                  # errores permitidos por usuario, y segundos que se bloquea después
_errores = {}                                  # identidad de Microsoft -> momentos de sus errores recientes
zona = Blueprint("acceso", __name__)


def huella():
    """Lo que se guarda en la sesión en lugar de la clave. Si la clave cambia, las sesiones abiertas se cierran."""
    return hmac.new(str(current_app.secret_key).encode(), CLAVE_ADMIN.encode(), hashlib.sha256).hexdigest()


def con_clave():
    """La sesión escribió la clave vigente. Sin clave configurada, siempre es cierto."""
    return not CLAVE_ADMIN or hmac.compare_digest(str(session.get("admin", "")), huella())


def rol_actual(u): return "ADMIN" if CLAVE_ADMIN else u["rol"]


def con_asesor(b, uid):
    """Todo usuario que atiende necesita su fila en asesores. Lleva un nombre neutro: esa tabla llega al informe público."""
    nombre = f"Asesor {uid}"; a = b.una("SELECT id FROM asesores WHERE nombre = ?", nombre)
    b.ejecutar("UPDATE usuarios SET asesor_id = ? WHERE id = ?", a["id"] if a else b.insertar("asesores", nombre=nombre), uid)


def registrar(b, mail, marca, nombre):
    """Primer ingreso de una cuenta de Microsoft: crea su usuario, siempre como asesor."""
    antes, b.registrar = b.registrar, False
    try:
        uid = guardar(b, correo=mail[:120], clave=marca, rol="ASESOR", nombre=(nombre or mail)[:120], asesor_id=None)
        con_asesor(b, uid); b.confirmar()
    finally: b.registrar = antes
    return b.una("SELECT * FROM usuarios WHERE id = ?", uid)


def guardar(b, **d):
    """Escribe en usuarios sin anotar la sentencia en la bitácora que se muestra en clase."""
    antes, b.registrar = b.registrar, False
    try: return b.insertar("usuarios", creado=db.txt(db.ahora()), **d)
    finally: b.registrar = antes


def asegurar_admin():
    """Crea, si faltan, el administrador (ADMIN_CORREO) y el asesor de muestra (DEMO_ASESOR)."""
    b = db.Base(False)
    try: b.una("SELECT id FROM usuarios")
    except Exception: b.cerrar(); raise SystemExit("\n  Falta la tabla de usuarios. Ejecute sql/05_usuarios_azure.sql en su base de Azure SQL.\n")
    try:
        mail = (os.environ.get("ADMIN_CORREO") or "alanferrandiz@msn.com").lower()
        if not b.una("SELECT id FROM usuarios WHERE correo = ?", mail): guardar(b, correo=mail, clave=PENDIENTE, rol="ADMIN", nombre="Administrador", asesor_id=None)
        demo = os.environ.get("DEMO_ASESOR", "aferrandiz@coreanalitica.com").lower()
        if demo and not b.una("SELECT id FROM usuarios WHERE correo = ?", demo):
            a = b.una("SELECT id FROM asesores WHERE nombre = ?", "Alan Ferrandiz")
            guardar(b, correo=demo, clave=PENDIENTE, rol="ASESOR", nombre="Alan Ferrandiz", asesor_id=a["id"] if a else b.insertar("asesores", nombre="Alan Ferrandiz"))
        b.confirmar()
    finally: b.cerrar()


def permisos():
    """Corre antes de cada pedido."""
    g.usuario = g.viendo = None
    if request.endpoint == "static": return
    if session.get("uid"):
        g.usuario = current_app.bd().una("""SELECT u.id, u.correo, u.rol, u.nombre, u.asesor_id, a.nombre AS asesor FROM usuarios u
            LEFT JOIN asesores a ON a.id = u.asesor_id WHERE u.id = ?""", session["uid"])
        if not g.usuario or not con_clave(): session.clear(); g.usuario = None
        else: g.usuario["rol"] = rol_actual(g.usuario); aplicar_vista()
    if request.endpoint is None or request.endpoint in PUBLICAS: return
    if not g.usuario: return redirect(url_for("acceso.entrar"))
    if g.usuario["rol"] != "ADMIN" and request.endpoint not in DEL_ASESOR: abort(403)


def aplicar_vista():
    """Si el administrador eligió ver como un asesor, este pedido se atiende con el rol de asesor.
    El rol real se lee de la base en cada pedido: si dejó de ser administrador, la vista termina."""
    if not session.get("como"): return
    a = current_app.bd().una("SELECT id, nombre FROM asesores WHERE id = ?", session["como"]) if g.usuario["rol"] == "ADMIN" else None
    if not a: session.pop("como"); return
    g.viendo = g.usuario                        # la cuenta real, para mostrarla en el aviso
    g.usuario = {**g.usuario, "rol": "ASESOR", "nombre": a["nombre"], "asesor": a["nombre"], "asesor_id": a["id"]}


def casa(u): return url_for("inicio" if rol_actual(u) == "ADMIN" else "clientes")


def iniciar(u):
    session.clear(); session["uid"] = u["id"]
    if CLAVE_ADMIN and not u["asesor_id"]:      # también atiende órdenes
        b = current_app.bd(); antes, b.registrar = b.registrar, False
        try: con_asesor(b, u["id"]); b.confirmar()
        finally: b.registrar = antes


def en_local():
    """Solo para desarrollar en la propia computadora, sin Microsoft configurado. Nunca en Azure."""
    import microsoft
    return not microsoft.CLIENTE and not os.environ.get("WEBSITE_HOSTNAME") and request.remote_addr in ("127.0.0.1", "::1") and request.host.split(":")[0] in ("localhost", "127.0.0.1")


@zona.route("/entrar", methods=["GET", "POST"])
def entrar():
    if g.usuario and request.method == "GET": return redirect(casa(g.usuario))
    b = current_app.bd()
    if request.method == "POST":
        if not en_local(): abort(404)
        u = b.una("SELECT * FROM usuarios WHERE id = ?", request.form.get("usuario", 0, type=int)) or abort(404)
        iniciar(u); return redirect(casa(u))
    return render_template("entrar.html", locales=b.filas("SELECT id, nombre, rol FROM usuarios ORDER BY rol, nombre") if en_local() else None)


@zona.post("/salir")
def salir(): session.clear(); return redirect(url_for("acceso.entrar"))


@zona.route("/clave", methods=["GET", "POST"])
def clave():
    """Segundo paso del ingreso. Microsoft ya confirmó quién es; sin la clave no se abre ninguna pantalla ni se crea el usuario."""
    if not CLAVE_ADMIN: abort(404)
    if g.usuario: return redirect(casa(g.usuario))
    quien = session.get("espera")
    if not quien: return redirect(url_for("acceso.entrar"))
    marca, mail, nombre = quien; ver = lambda: render_template("clave.html", mail=mail)
    if request.method == "GET": return ver()
    t = time.time(); recientes = [x for x in _errores.get(marca, []) if t - x < ESPERA]
    if len(recientes) >= INTENTOS: flash("Demasiados intentos. Espere 15 minutos y vuelva a probar.", "error"); return ver(), 429
    if not hmac.compare_digest(request.form.get("clave", "").strip().encode(), CLAVE_ADMIN.encode()):
        _errores[marca] = recientes + [t]; current_app.logger.warning("Clave de ingreso incorrecta")
        flash("La clave no es correcta.", "error"); return ver(), 403
    _errores.pop(marca, None); b = current_app.bd()
    u = b.una("SELECT * FROM usuarios WHERE clave = ?", marca) or b.una("SELECT * FROM usuarios WHERE correo = ?", mail) or registrar(b, mail, marca, nombre)
    iniciar(u); session["admin"] = huella(); return redirect(url_for("inicio"))


@zona.post("/ver-como")
def ver_como():
    """Solo para ADMIN: no está en DEL_ASESOR."""
    a = current_app.bd().una("SELECT id FROM asesores WHERE id = ?", request.form.get("asesor", 0, type=int))
    if not a: flash("Elija un asesor de la lista.", "error"); return redirect(url_for("inicio"))
    session["como"] = a["id"]; return redirect(url_for("clientes"))


@zona.post("/ver-como/salir")
def dejar_de_ver():
    session.pop("como", None); return redirect(casa(g.viendo or g.usuario))


def lista_asesores(): return current_app.bd().filas("SELECT id, nombre FROM asesores ORDER BY nombre")


@zona.get("/mi-usuario")
def mi_usuario(): return render_template("mi_usuario.html", asesores=lista_asesores() if g.usuario["rol"] == "ADMIN" else [])
