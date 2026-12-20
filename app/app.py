import csv, io, os, secrets
from collections import defaultdict
from datetime import datetime, timedelta
from flask import Flask, Response, abort, flash, g, redirect, render_template, request, url_for
import acceso, correo, db, maestras, microsoft, plantillas
from proceso import AUTOMATIZACIONES, CAMINO, CORREOS, ESTADOS, INDICADORES, META_TICKET, MINIMO_TICKET, TRANSICIONES, semaforo, transicion

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(16)
app.config.update(SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=bool(os.environ.get("WEBSITE_HOSTNAME")),   # solo HTTPS en App Service
                  PERMANENT_SESSION_LIFETIME=timedelta(hours=12), MAX_CONTENT_LENGTH=256 * 1024)      # la sesión vence a las 12 horas; ningún formulario pesa más
# Qué puede cargar el navegador. Impide mostrar la app dentro de otro sitio y enviar datos a otra dirección
CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; base-uri 'self'; "
       "form-action 'self'; frame-ancestors 'self'; frame-src 'self' https://app.powerbi.com https://app.fabric.microsoft.com")
if os.environ.get("WEBSITE_HOSTNAME"):      # App Service recibe HTTPS y lo pasa a la app por HTTP
    from werkzeug.middleware.proxy_fix import ProxyFix
    app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)
db.preparar(); acceso.asegurar_admin()
MESES = "ene feb mar abr may jun jul ago sep oct nov dic".split()
MEDIOS = ["Tarjeta", "Yape", "Transferencia", "Efectivo"]


def bd():
    if "bd" not in g: g.bd = db.Base()
    return g.bd


@app.teardown_appcontext
def _cerrar(_):
    b = g.pop("bd", None)
    if b: b.cerrar()


@app.before_request
def _mismo_origen():
    # Rechaza formularios enviados desde otro sitio
    if request.endpoint == "microsoft.respuesta": return      # llega desde Microsoft; la protegen el nonce y la firma
    if request.method == "POST" and request.headers.get("Sec-Fetch-Site", "same-origin") not in ("same-origin", "none"):
        abort(403)


app.bd = bd
app.before_request(acceso.permisos)       # login y roles: ver acceso.py
app.register_blueprint(acceso.zona)
app.register_blueprint(microsoft.zona)    # ingreso con Microsoft: ver microsoft.py
app.register_blueprint(maestras.zona)     # CRUD de tablas maestras y usuarios: ver maestras.py


@app.errorhandler(403)
def _sin_acceso(_): return render_template("error403.html"), 403


@app.after_request
def _encabezados(r):
    for k, v in {"Content-Security-Policy": CSP, "X-Content-Type-Options": "nosniff", "Referrer-Policy": "same-origin"}.items(): r.headers.setdefault(k, v)
    if request.is_secure: r.headers["Strict-Transport-Security"] = "max-age=31536000"
    if request.endpoint != "static": r.headers["Cache-Control"] = "no-store"
    return r


@app.template_filter("soles")
def soles(v): return f"S/\u00a0{v or 0:,.0f}"


@app.template_filter("medida")
def medida(v, clave):
    """Escribe el valor de un indicador con su unidad."""
    if v is None: return "Sin datos"
    u = INDICADORES[clave]["unidad"]
    return soles(v) if u == "soles" else f"{v:,.0f}\u00a0%" if u == "%" else f"{v:,.1f}\u00a0h".replace(".0\u00a0h", "\u00a0h")


@app.template_filter("fecha")
def fecha(v):
    if not v: return ""
    f = datetime.strptime(v[:19], "%Y-%m-%d %H:%M:%S")
    return f"{f.day} {MESES[f.month-1]}, {f:%H:%M}"


@app.context_processor
def _comun():
    u = g.get("usuario") or {}; admin = u.get("rol") == "ADMIN"
    return dict(con_microsoft=bool(microsoft.CLIENTE), clave_admin=bool(acceso.CLAVE_ADMIN), usuario=u.get("nombre", "Visitante"), es_admin=admin, viendo=g.get("viendo"), ESTADOS=ESTADOS, CAMINO=CAMINO, ES_AZURE=db.ES_AZURE, CANALES=correo.CANALES, META=META_TICKET, MINIMO=MINIMO_TICKET,
                avisos=bd().filas("SELECT * FROM notificaciones ORDER BY id DESC", maximo=6) if admin else [])


SQL_ORDENES = """SELECT o.id, o.estado, o.notas, o.ingreso, o.entrega, o.asesor_id, v.placa, v.marca, v.modelo, v.anio,
 c.id AS cliente_id, c.nombre AS cliente, c.correo, c.telefono, c.documento, a.nombre AS asesor,
 (SELECT SUM(d.precio) FROM orden_detalle d WHERE d.orden_id = o.id) AS total
 FROM ordenes o JOIN vehiculos v ON v.id = o.vehiculo_id JOIN clientes c ON c.id = v.cliente_id
 JOIN asesores a ON a.id = o.asesor_id"""


def la_orden(i): return bd().una(SQL_ORDENES + " WHERE o.id = ?", i) or abort(404)


def datos_correo(i):
    """Lo que necesitan las plantillas de correo: la orden, sus servicios y su pago."""
    o = la_orden(i); p = bd().una("SELECT * FROM pagos WHERE orden_id = ?", i) or {}
    return {**o, "orden": i, "pagado": p.get("monto") or o["total"], "medio": p.get("medio", ""), "fecha_pago": fecha(p.get("fecha")),
            "servicios": bd().filas("SELECT s.nombre, d.precio FROM orden_detalle d JOIN servicios s ON s.id = d.servicio_id WHERE d.orden_id = ? ORDER BY d.id", i)}


def avisar(orden_id, evento):
    """Guarda el correo que el proceso define para ese evento. Se envía después de confirmar la transacción."""
    if evento in CORREOS:
        d = datos_correo(orden_id); asunto, mensaje, _ = plantillas.POR_EVENTO[evento](d)
        nid = bd().insertar("notificaciones", orden_id=orden_id, para=d["correo"], asunto=asunto[:120], evento=evento, canal=CORREOS[evento][0], estado="PENDIENTE",
            detalle=None, fecha=db.txt(db.ahora()), mensaje=mensaje[:500])
        g.setdefault("por_enviar", []).append(nid)


def enviar_correos():
    """Dispara las automatizaciones ya guardadas. Si una falla, la orden sigue igual."""
    for nid in g.pop("por_enviar", []): enviar_uno(nid)


def enviar_uno(nid, canal=None):
    n = bd().una("SELECT * FROM notificaciones WHERE id = ?", nid) or abort(404); canal = canal or n["canal"]
    estado, detalle = correo.enviar(canal, n["para"], n["asunto"], n["mensaje"], plantillas.POR_EVENTO[n["evento"]](datos_correo(n["orden_id"]))[2], orden=n["orden_id"], evento=n["evento"])
    bd().ejecutar("UPDATE notificaciones SET canal = ?, estado = ?, detalle = ? WHERE id = ?", canal, estado, detalle, nid); bd().confirmar()
    return estado, detalle


def llegar_a(orden_id, estado, quien):
    """Registra el hito en el historial y dispara su automatización."""
    bd().insertar("orden_eventos", orden_id=orden_id, estado=estado, quien=quien, fecha=db.txt(db.ahora()))
    avisar(orden_id, estado)


@app.get("/")
def inicio():
    n = {f["estado"]: f["n"] for f in bd().filas("SELECT estado, COUNT(*) AS n FROM ordenes GROUP BY estado")}
    return render_template("inicio.html", asesores=acceso.lista_asesores(), abiertas=sum(n.get(e, 0) for e in ("COTIZADA", "EN_TALLER", "LISTA", "PAGADA")))


@app.get("/proceso")
def proceso():
    n = {e: 0 for e in ESTADOS}
    n.update({f["estado"]: f["n"] for f in bd().filas("SELECT estado, COUNT(*) AS n FROM ordenes GROUP BY estado")})
    return render_template("proceso.html", n=n)


@app.get("/clientes")
def clientes():
    q = request.args.get("q", "").strip(); cond, p = "", []
    if q: cond = " WHERE c.nombre LIKE ? OR c.documento LIKE ? OR c.correo LIKE ? OR c.id IN (SELECT cliente_id FROM vehiculos WHERE placa LIKE ?)"; p = [f"%{q}%"] * 4
    filas = bd().filas("""SELECT c.id, c.documento, c.nombre, c.correo, c.telefono,
        (SELECT COUNT(*) FROM ordenes o JOIN vehiculos v ON v.id = o.vehiculo_id WHERE v.cliente_id = c.id) AS ordenes FROM clientes c""" + cond + " ORDER BY c.id DESC", *p, maximo=60)
    autos = defaultdict(list)
    for v in bd().filas("SELECT cliente_id, placa, marca, modelo FROM vehiculos"): autos[v["cliente_id"]].append(v)
    return render_template("clientes.html", filas=filas, autos=autos, q=q, total=bd().una("SELECT COUNT(*) AS n FROM clientes")["n"])


# ---------- Paso 1 a 3: ingreso, cliente, vehículo, requerimiento ----------
def pantalla_nueva(datos, errores=()):
    doc = (datos.get("documento") or "").strip()
    cliente = bd().una("SELECT * FROM clientes WHERE documento = ?", doc) if doc else None
    return render_template("nueva.html", doc=doc, cliente=cliente, datos=datos, errores=errores,
        autos=bd().filas("SELECT * FROM vehiculos WHERE cliente_id = ? ORDER BY placa", cliente["id"]) if cliente else [],
        elegidos=set(datos.getlist("servicio")),
        servicios=bd().filas("SELECT * FROM servicios ORDER BY es_adicional, id"),
        asesores=bd().filas("SELECT * FROM asesores ORDER BY nombre"),
        muestra=[] if doc else bd().filas("""SELECT c.nombre, c.documento, v.placa, v.marca, v.modelo FROM clientes c JOIN vehiculos v ON v.cliente_id = c.id ORDER BY c.id""", maximo=8))


@app.get("/ordenes/nueva")
def nueva(): return pantalla_nueva(request.args)


@app.post("/ordenes/nueva")
def crear():
    f, b, err = request.form, bd(), []
    v = lambda k: (f.get(k) or "").strip()
    doc = v("documento")
    cliente = b.una("SELECT * FROM clientes WHERE documento = ?", doc)
    if not doc.isdigit() or not 8 <= len(doc) <= 11: err.append("El documento debe tener entre 8 y 11 dígitos.")
    if not cliente and (not v("nombre") or not correo.valido(v("correo"))): err.append("Falta el nombre o un correo válido del cliente.")
    auto = None
    if v("vehiculo").isdigit() and cliente:
        auto = b.una("SELECT id FROM vehiculos WHERE id = ? AND cliente_id = ?", int(v("vehiculo")), cliente["id"])
    placa = v("placa").upper()
    if not auto:
        if not placa or not v("marca") or not v("modelo"): err.append("Falta la placa, la marca o el modelo del vehículo.")
        elif b.una("SELECT id FROM vehiculos WHERE placa = ?", placa): err.append(f"La placa {placa} ya está registrada.")
        if not v("anio").isdigit() or not 1980 <= int(v("anio")) <= db.ahora().year + 1: err.append("El año del vehículo no es válido.")
    ids = {int(s) for s in f.getlist("servicio") if s.isdigit()}
    servs = [s for s in b.filas("SELECT * FROM servicios") if s["id"] in ids]
    if not servs: err.append("Elija al menos un servicio.")
    propio = g.usuario["asesor_id"] if g.usuario["rol"] == "ASESOR" else None      # el asesor atiende sus propias órdenes
    aid = propio or (int(v("asesor")) if v("asesor").isdigit() else 0)
    asesor = b.una("SELECT * FROM asesores WHERE id = ?", aid)
    if not asesor: err.append("Elija al asesor que atiende.")
    if err: return pantalla_nueva(f, err), 400
    t = db.txt(db.ahora())
    cid = cliente["id"] if cliente else b.insertar("clientes", documento=doc, nombre=v("nombre")[:120],
                                                   correo=v("correo")[:120], telefono=v("telefono")[:20], creado=t)
    vid = auto["id"] if auto else b.insertar("vehiculos", cliente_id=cid, placa=placa[:10], marca=v("marca")[:40],
                                             modelo=v("modelo")[:40], anio=int(v("anio")))
    oid = b.insertar("ordenes", vehiculo_id=vid, asesor_id=asesor["id"], estado="COTIZADA",
                     notas=v("notas")[:400] or None, ingreso=t, entrega=None)
    for s in servs: b.insertar("orden_detalle", orden_id=oid, servicio_id=s["id"], precio=s["precio"])
    primera = b.una("SELECT COUNT(*) AS n FROM ordenes o JOIN vehiculos x ON x.id = o.vehiculo_id WHERE x.cliente_id = ?", cid)["n"] == 1
    if primera: avisar(oid, "REGISTRO")          # automatización 1: cliente nuevo
    llegar_a(oid, "COTIZADA", asesor["nombre"])  # automatización 2: orden generada
    b.confirmar(); enviar_correos()
    flash(f"Orden {oid} registrada. Se dispararon los correos de {'bienvenida y cotización' if primera else 'cotización'}.")
    return redirect(url_for("detalle", i=oid))


# ---------- Pasos 4 a 8: la orden avanza solo por las flechas del diagrama ----------
@app.get("/ordenes")
def ordenes():
    e, q = request.args.get("estado", ""), request.args.get("q", "").strip()
    sql, p = SQL_ORDENES + " WHERE 1 = 1", []
    if e in ESTADOS: sql += " AND o.estado = ?"; p.append(e)
    if q: sql += " AND (v.placa LIKE ? OR c.nombre LIKE ? OR c.documento LIKE ?)"; p += [f"%{q}%"] * 3
    return render_template("ordenes.html", ordenes=bd().filas(sql + " ORDER BY o.id DESC", *p, maximo=60), e=e, q=q)


@app.get("/ordenes/<int:i>")
def detalle(i):
    o = la_orden(i)
    lineas = bd().filas("SELECT d.id, d.servicio_id, d.precio, s.nombre, s.es_adicional FROM orden_detalle d JOIN servicios s ON s.id = d.servicio_id WHERE d.orden_id = ? ORDER BY d.id", i)
    tiene = {l["servicio_id"] for l in lineas}
    return render_template("detalle.html", o=o, lineas=lineas, acciones=TRANSICIONES[o["estado"]], medios=MEDIOS,
        faltan=[s for s in bd().filas("SELECT * FROM servicios ORDER BY es_adicional DESC, id") if s["id"] not in tiene],
        eventos=bd().filas("SELECT * FROM orden_eventos WHERE orden_id = ? ORDER BY id", i),
        correos=bd().filas("SELECT * FROM notificaciones WHERE orden_id = ? ORDER BY id DESC", i),
        pago=bd().una("SELECT * FROM pagos WHERE orden_id = ?", i))


@app.post("/ordenes/<int:i>/<accion>")
def avanzar(i, accion):
    b, o = bd(), la_orden(i); t = transicion(o["estado"], accion)
    if not t:
        flash(f"El proceso no permite esa acción: la orden está en «{ESTADOS[o['estado']]}».", "error")
        return redirect(url_for("detalle", i=i))
    ahora = db.txt(db.ahora())
    # El estado anterior va en el WHERE: si dos personas hacen clic a la vez, solo una avanza
    entrega = ahora if t["destino"] == "ENTREGADA" else None
    if b.ejecutar("UPDATE ordenes SET estado = ?, entrega = ? WHERE id = ? AND estado = ?", t["destino"], entrega, i, o["estado"]) != 1:
        flash("Otra persona ya movió esta orden.", "error"); return redirect(url_for("detalle", i=i))
    if accion == "pagar":
        medio = request.form.get("medio")
        b.insertar("pagos", orden_id=i, monto=o["total"], medio=medio if medio in MEDIOS else MEDIOS[0], fecha=ahora)
    llegar_a(i, t["destino"], o["asesor"] if t["quien"] == "Asesor" else t["quien"])
    b.confirmar(); enviar_correos(); flash(f"Orden {i}: {ESTADOS[t['destino']].lower()}.")
    return redirect(url_for("detalle", i=i))


def editable(i):
    o = la_orden(i)
    if o["estado"] != "COTIZADA":
        flash("La orden solo se puede modificar antes de que el cliente la apruebe.", "error"); return None
    return o


@app.post("/ordenes/<int:i>/linea")
def agregar_linea(i):
    s = request.form.get("servicio", "")
    if editable(i) and s.isdigit():
        x = bd().una("SELECT * FROM servicios WHERE id = ?", int(s))
        if x and not bd().una("SELECT id FROM orden_detalle WHERE orden_id = ? AND servicio_id = ?", i, x["id"]):
            bd().insertar("orden_detalle", orden_id=i, servicio_id=x["id"], precio=x["precio"])
            avisar(i, "COTIZADA"); bd().confirmar(); enviar_correos(); flash(f"Se agregó {x['nombre']} y se envió la cotización actualizada.")
    return redirect(url_for("detalle", i=i))


@app.post("/ordenes/<int:i>/linea/<int:d>/quitar")
def quitar_linea(i, d):
    if editable(i):
        if bd().una("SELECT COUNT(*) AS n FROM orden_detalle WHERE orden_id = ?", i)["n"] < 2:
            flash("La orden necesita al menos un servicio.", "error")
        else:
            bd().ejecutar("DELETE FROM orden_detalle WHERE id = ? AND orden_id = ?", d, i); avisar(i, "COTIZADA"); bd().confirmar(); enviar_correos(); flash("Servicio retirado. Se envió la cotización actualizada.")
    return redirect(url_for("detalle", i=i))


@app.post("/ordenes/<int:i>/eliminar")
def eliminar(i):
    if not editable(i): return redirect(url_for("detalle", i=i))
    for t in ("notificaciones", "orden_eventos", "orden_detalle"): bd().ejecutar(f"DELETE FROM {t} WHERE orden_id = ?", i)
    bd().ejecutar("DELETE FROM ordenes WHERE id = ?", i); bd().confirmar(); flash(f"Orden {i} eliminada.")
    return redirect(url_for("ordenes"))


@app.get("/automatizaciones")
def automatizaciones():
    pagada = bd().una("SELECT MAX(orden_id) AS i FROM pagos")["i"]
    return render_template("automatizaciones.html", CORREOS=CORREOS, autos=AUTOMATIZACIONES, pagada=pagada, listo={k: correo.configurado(k) for k in correo.CANALES},
        cuenta={f["canal"]: f["n"] for f in bd().filas("SELECT canal, COUNT(*) AS n FROM notificaciones GROUP BY canal")},
        envios=bd().filas("SELECT * FROM notificaciones ORDER BY id DESC", maximo=15))


@app.get("/correos/<int:i>/<evento>")
def ver_correo(i, evento):
    """Muestra el correo tal como lo recibe el cliente o, en GERENCIA, el reporte del indicador."""
    if evento == "GERENCIA":
        if g.usuario["rol"] != "ADMIN": abort(403)
        f = bd().filas("""SELECT a.nombre, COUNT(*) AS n, SUM(p.monto) AS monto FROM pagos p JOIN ordenes o ON o.id = p.orden_id JOIN asesores a ON a.id = o.asesor_id
            WHERE p.fecha >= ? GROUP BY a.nombre""", db.txt(db.ahora() - timedelta(days=30)))
        n, monto = sum(x["n"] for x in f), sum(x["monto"] for x in f)
        cuerpo = plantillas.reporte_gerencia(dict(ticket=monto / n if n else 0, meta=META_TICKET, minimo=MINIMO_TICKET, ordenes=n, monto=monto,
            asesores=sorted(((x["nombre"], x["n"], x["monto"] / x["n"]) for x in f), key=lambda x: -x[2])))[2]
    elif evento in plantillas.POR_EVENTO: cuerpo = plantillas.POR_EVENTO[evento](datos_correo(i))[2]
    else: abort(404)
    r = Response(cuerpo, mimetype="text/html")
    r.headers["Content-Security-Policy"] = "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'self'"; return r


@app.post("/automatizaciones/<int:nid>/<canal>")
def reenviar(nid, canal):
    if canal not in correo.CANALES: abort(404)
    estado, detalle = enviar_uno(nid, canal)
    flash(f"{correo.CANALES[canal]}: {estado.lower()}. {detalle}.", "error" if estado == "ERROR" else "message")
    return redirect(url_for("automatizaciones"))


# ---------- Lo que se escribió en la base ----------
@app.get("/datos")
def datos():
    t = request.args.get("tabla", "ordenes"); t = t if t in db.TABLAS else "ordenes"
    cuenta = {x: bd().una(f"SELECT COUNT(*) AS n FROM {x}")["n"] for x in db.TABLAS}
    return render_template("datos.html", t=t, cuenta=cuenta, filas=bd().filas(f"SELECT * FROM {t} ORDER BY id DESC", maximo=10), bitacora=list(db.BITACORA))


@app.post("/datos/reiniciar")
def reiniciar():
    if db.ES_AZURE: abort(403)
    db.preparar(True); acceso.asegurar_admin(); flash("Datos de muestra reiniciados."); return redirect(url_for("proceso"))


# ---------- Capa de presentación ----------
def valores(dias=90, aid=None):
    """Los cuatro indicadores del periodo, con su semáforo."""
    b, desde = bd(), db.txt(db.ahora() - timedelta(days=dias)); cond, p = (" AND o.asesor_id = ?", [aid]) if aid else ("", [])
    pagos = b.filas("""SELECT p.monto, o.ingreso, o.entrega, (SELECT COUNT(*) FROM orden_detalle d JOIN servicios s ON s.id = d.servicio_id
        WHERE d.orden_id = o.id AND s.es_adicional = 1) AS extras FROM pagos p JOIN ordenes o ON o.id = p.orden_id WHERE p.fecha >= ?""" + cond, desde, *p)
    ev = {e["estado"]: e["n"] for e in b.filas("""SELECT e.estado, COUNT(*) AS n FROM orden_eventos e JOIN ordenes o ON o.id = e.orden_id
        WHERE e.fecha >= ? AND e.estado IN ('EN_TALLER','RECHAZADA')""" + cond + " GROUP BY e.estado", desde, *p)}
    hora = lambda x: datetime.fromisoformat(x); n = len(pagos); dec = sum(ev.values())
    ciclos = [(hora(x["entrega"]) - hora(x["ingreso"])).total_seconds() / 3600 for x in pagos if x["entrega"]]; con = sum(1 for x in pagos if x["extras"])
    v = dict(ticket=(sum(x["monto"] for x in pagos), n), adicional=(con, n), aprobacion=(ev.get("EN_TALLER", 0), dec), ciclo=(sum(ciclos), len(ciclos)))
    r = {}
    for k, (a, d) in v.items():
        x = (a / d * (100 if INDICADORES[k]["unidad"] == "%" else 1)) if d else None
        r[k] = dict(INDICADORES[k], clave=k, valor=x, color=semaforo(k, x), num=a, den=d)
    return r


@app.get("/dashboard")
def dashboard():
    b = bd(); ases = b.filas("SELECT * FROM asesores ORDER BY id"); aid = request.args.get("asesor", type=int)
    dias = request.args.get("dias", 90, type=int); dias = dias if dias in (30, 90, 180) else 90
    desde = db.txt(db.ahora() - timedelta(days=dias))
    pagos = b.filas("""SELECT p.orden_id, p.monto, p.fecha, o.ingreso, o.entrega, o.asesor_id, a.nombre AS asesor,
        (SELECT COUNT(*) FROM orden_detalle d JOIN servicios s ON s.id = d.servicio_id WHERE d.orden_id = o.id AND s.es_adicional = 1) AS extras
        FROM pagos p JOIN ordenes o ON o.id = p.orden_id JOIN asesores a ON a.id = o.asesor_id ORDER BY p.fecha""")
    todos = [p for p in pagos if not aid or p["asesor_id"] == aid]
    per = [p for p in todos if p["fecha"] >= desde]
    prom = lambda l: sum(l) / len(l) if l else 0
    meses = defaultdict(list)
    for p in todos: meses[p["fecha"][:7]].append(p["monto"])
    serie = [dict(mes=f"{MESES[int(m[5:])-1]} {m[2:4]}", ticket=prom(v), n=len(v)) for m, v in sorted(meses.items())][-6:]
    grupo = defaultdict(list)
    for p in pagos:                       # la comparación siempre incluye a todos los asesores
        if p["fecha"] >= desde: grupo[p["asesor"]].append(p)
    por_asesor = sorted((dict(nombre=k, ticket=prom([x["monto"] for x in v]), n=len(v), cruce=100 * prom([1 if x["extras"] else 0 for x in v]))
                         for k, v in grupo.items()), key=lambda x: -x["ticket"])
    extra, p = (" AND o.asesor_id = ?", [aid]) if aid else ("", [])
    servicios = b.filas("""SELECT s.nombre, s.es_adicional, SUM(d.precio) AS monto, COUNT(*) AS n FROM pagos p JOIN ordenes o ON o.id = p.orden_id
        JOIN orden_detalle d ON d.orden_id = o.id JOIN servicios s ON s.id = d.servicio_id WHERE p.fecha >= ?""" + extra +
        " GROUP BY s.nombre, s.es_adicional ORDER BY SUM(d.precio) DESC", desde, *p)
    historia = None
    if len(por_asesor) > 1:
        m, u = por_asesor[0], por_asesor[-1]
        historia = dict(mejor=m, ultimo=u, brecha=sum((m["ticket"] - x["ticket"]) * x["n"] for x in por_asesor[1:]))
    ult = per[-1] if per else None
    return render_template("dashboard.html", v=valores(dias, aid), dias=dias, aid=aid, asesores=ases, ticket=prom([x["monto"] for x in per]), n=len(per),
        monto=sum(x["monto"] for x in per), serie=serie, por_asesor=por_asesor, servicios=servicios, historia=historia,
        ultimo=ult, hora=db.ahora().strftime("%H:%M:%S"), total_general=prom([x["monto"] for v in grupo.values() for x in v]))


@app.get("/indicador")
def indicador():
    k = request.args.get("k", "ticket"); k = k if k in INDICADORES else "ticket"; v = valores(); i = v[k]; b = bd()
    desde = db.txt(db.ahora() - timedelta(days=90)); mes = v["ticket"]["den"] / 3; falta = abs(i["meta"] - (i["valor"] or 0))
    if k == "ticket":
        impacto = f"El taller cobra unas {mes:.0f} órdenes al mes. Cada sol más de ticket suma {soles(mes)} mensuales." + (f" Llegar a la meta sumaría {soles(falta * mes)} al mes." if i["color"] != "verde" else "")
    elif k == "adicional":
        r = resumen_90(); impacto = f"Una orden con adicional deja {soles(r['con'])}; sin él, {soles(r['sin'])}. Son {soles(r['con'] - r['sin'])} de diferencia por orden."
    elif k == "aprobacion":
        x = b.una("""SELECT COUNT(DISTINCT o.id) AS n, SUM(d.precio) AS monto FROM ordenes o JOIN orden_detalle d ON d.orden_id = o.id WHERE o.estado = 'RECHAZADA' AND o.ingreso >= ?""", desde)
        impacto = f"En 90 días se rechazaron {x['n']} cotizaciones por {soles(x['monto'])}."
    else: impacto = "Menos horas liberan espacio en el taller para atender otro auto, y el cliente espera menos."
    ases = [dict(nombre=a["nombre"], **{q: valores(90, a["id"])[k][q] for q in ("valor", "color", "den")}) for a in b.filas("SELECT * FROM asesores ORDER BY nombre")]
    return render_template("indicador.html", v=v, i=i, impacto=impacto, ases=[a for a in ases if a["den"]])


@app.get("/graficos")
def graficos():
    b, hoy = bd(), db.ahora(); dia0 = hoy.replace(hour=0, minute=0, second=0)
    d30 = dia0 - timedelta(days=29); mes1 = dia0.replace(day=1); ant1 = (mes1 - timedelta(days=1)).replace(day=1)
    pagos = b.filas("""SELECT p.id, p.orden_id, p.monto, p.medio, p.fecha, c.nombre AS cliente FROM pagos p JOIN ordenes o ON o.id = p.orden_id
        JOIN vehiculos v ON v.id = o.vehiculo_id JOIN clientes c ON c.id = v.cliente_id WHERE p.fecha >= ? ORDER BY p.fecha, p.id""", db.txt(min(d30, ant1)))
    por_dia, veces = defaultdict(float), defaultdict(int)
    for p in pagos: por_dia[p["fecha"][:10]] += p["monto"]; veces[p["fecha"][:10]] += 1
    dias = []
    for i in range(30):
        f = d30 + timedelta(days=i); k = f.strftime("%Y-%m-%d")
        dias.append(dict(eje=str(f.day) if i % 4 == 1 else "", nombre=f"{f.day} {MESES[f.month-1]}", v=por_dia[k], n=veces[k], hoy=i == 29))
    def acumulado(inicio, hasta):
        total, puntos, f = 0, [], inicio
        while f <= hasta: total += por_dia[f.strftime("%Y-%m-%d")]; puntos.append(total); f += timedelta(days=1)
        return puntos
    # Embudo: órdenes ingresadas en 30 días que llegaron a cada paso
    ll = {f["estado"]: f["n"] for f in b.filas("""SELECT e.estado, COUNT(*) AS n FROM orden_eventos e JOIN ordenes o ON o.id = e.orden_id
        WHERE o.ingreso >= ? GROUP BY e.estado""", db.txt(d30))}
    embudo = [dict(nombre=n, n=ll.get(e, 0)) for e, n in [("COTIZADA", "Cotizadas"), ("EN_TALLER", "Aprobadas"), ("LISTA", "Terminadas"), ("PAGADA", "Pagadas"), ("ENTREGADA", "Entregadas")]]
    semana = [0] * 7
    for o in b.filas("SELECT ingreso FROM ordenes WHERE ingreso >= ?", db.txt(dia0 - timedelta(days=90))): semana[datetime.fromisoformat(o["ingreso"]).weekday()] += 1
    rangos = [0] * 10                        # tramos de S/ 100; el último junta S/ 900 o más
    for p in pagos:
        if p["fecha"] >= db.txt(d30): rangos[min(int(p["monto"] // 100), 9)] += 1
    return render_template("graficos.html", dias=dias, embudo=embudo, hora=hoy.strftime("%H:%M:%S"),
        actual=acumulado(mes1, dia0), anterior=acumulado(ant1, mes1 - timedelta(days=1)), mes=MESES[mes1.month-1], mes_ant=MESES[ant1.month-1],
        semana=[dict(eje=n, nombre=n, v=semana[i]) for i, n in enumerate("lun mar mié jue vie sáb".split())],
        rangos=[dict(eje=str(i * 100) + ("+" if i == 9 else ""), nombre=f"S/ {i*100} a {i*100+99}" if i < 9 else "S/ 900 o más", v=n, hoy=False) for i, n in enumerate(rangos)],
        ultimos=pagos[::-1][:6])


PREGUNTAS = [
    ("¿Qué asesor logra el mayor ticket promedio?", "El mayor ticket promedio es de {0}, con {1}.", "soles"),
    ("¿Qué servicio genera más ingreso?", "{0} es el servicio que más ingresa, con {1}.", "soles"),
    ("¿Qué servicio adicional se vende más?", "{0} es el adicional más vendido, con {1}.", "veces"),
    ("¿Qué marca de auto deja más ingreso?", "{0} es la marca que más ingresa, con {1}.", "soles"),
    ("¿Con qué medio pagan más los clientes?", "{0} es el medio con más monto pagado: {1}.", "soles"),
    ("¿En qué etapa pasa más tiempo un auto?", "La etapa más larga es «{0}», con {1} en promedio.", "horas"),
]


@app.get("/preguntas")
def preguntas():
    b, a = bd(), request.args
    k = a.get("p", 1, type=int); k = k if 1 <= k <= len(PREGUNTAS) else 1
    dias = a.get("dias", 90, type=int); dias = dias if dias in (30, 90, 180) else 90
    desde = db.txt(db.ahora() - timedelta(days=dias))
    filas = b.filas("""SELECT o.id, o.ingreso, p.monto, p.medio, v.placa, v.marca, v.modelo, c.nombre AS cliente, a.nombre AS asesor
        FROM pagos p JOIN ordenes o ON o.id = p.orden_id JOIN asesores a ON a.id = o.asesor_id
        JOIN vehiculos v ON v.id = o.vehiculo_id JOIN clientes c ON c.id = v.cliente_id WHERE p.fecha >= ? ORDER BY o.id DESC""", desde)
    orden = {f["id"]: f for f in filas}; g = defaultdict(list)      # grupo -> [(valor, orden)]
    if k in (2, 3):
        for d in b.filas("""SELECT d.orden_id, d.precio, s.nombre, s.es_adicional FROM orden_detalle d JOIN servicios s ON s.id = d.servicio_id
                JOIN pagos p ON p.orden_id = d.orden_id WHERE p.fecha >= ? ORDER BY d.orden_id DESC""", desde):
            if k == 2 or d["es_adicional"]: g[d["nombre"]].append((d["precio"] if k == 2 else 1, orden[d["orden_id"]]))
    elif k == 6:
        h = defaultdict(list)
        for e in b.filas("SELECT e.orden_id, e.estado, e.fecha FROM orden_eventos e JOIN pagos p ON p.orden_id = e.orden_id WHERE p.fecha >= ? ORDER BY e.id", desde): h[e["orden_id"]].append(e)
        for i in sorted(h, reverse=True):
            for x, y in zip(h[i], h[i][1:]):
                g[ESTADOS[x["estado"]]].append(((datetime.fromisoformat(y["fecha"]) - datetime.fromisoformat(x["fecha"])).total_seconds() / 3600, orden[i]))
    else:
        for f in filas: g[f[{1: "asesor", 4: "marca", 5: "medio"}[k]]].append((f["monto"], f))
    unidad = PREGUNTAS[k-1][2]
    fmt = {"soles": soles, "veces": lambda v: f"{v:,.0f} ventas", "horas": lambda v: f"{v:,.1f} h"}[unidad]
    barras = sorted((dict(nombre=n, v=sum(x for x, _ in l) / (len(l) if k in (1, 6) else 1), n=len(l)) for n, l in g.items()), key=lambda x: -x["v"])
    for x in barras: x["texto"] = fmt(x["v"])
    sel = a.get("detalle", ""); sel = sel if sel in g else ""
    return render_template("preguntas.html", preguntas=PREGUNTAS, k=k, dias=dias, barras=barras, sel=sel,
        respuesta=PREGUNTAS[k-1][1].format(barras[0]["nombre"], barras[0]["texto"]) if barras else "No hay pagos en el periodo.",
        detalle=[dict(o, aporte=fmt(v) if unidad != "veces" else soles(o["monto"])) for v, o in g[sel]] if sel else [],
        columna={"soles": "Monto", "veces": "Total de la orden", "horas": "Tiempo en la etapa"}[unidad])


@app.get("/reportes/ordenes")
def reporte():
    a, hoy = request.args, db.ahora()
    def dia(k, defecto):
        try: return datetime.strptime(a.get(k, ""), "%Y-%m-%d")
        except ValueError: return defecto
    desde, hasta = dia("desde", hoy - timedelta(days=30)), dia("hasta", hoy)
    e, aid = a.get("estado", ""), a.get("asesor", type=int)
    sql, p = SQL_ORDENES + " WHERE o.ingreso >= ? AND o.ingreso < ?", [desde.strftime("%Y-%m-%d"), (hasta + timedelta(days=1)).strftime("%Y-%m-%d")]
    if e in ESTADOS: sql += " AND o.estado = ?"; p.append(e)
    if aid: sql += " AND o.asesor_id = ?"; p.append(aid)
    filas = bd().filas(sql + " ORDER BY o.ingreso DESC, o.id DESC", *p)
    if a.get("formato") == "csv":
        # Un texto que empieza con =, +, - o @ se ejecutaría como fórmula en Excel
        limpio = lambda v: "'" + v if isinstance(v, str) and v[:1] in "=+-@" and v else v
        s = io.StringIO(); w = csv.writer(s)
        w.writerow(["orden", "ingreso", "entrega", "cliente", "placa", "asesor", "estado", "total"])
        for f in filas: w.writerow([limpio(f[k]) for k in ("id", "ingreso", "entrega", "cliente", "placa", "asesor", "estado", "total")])
        return Response("\ufeff" + s.getvalue(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=reporte_ordenes.csv"})
    pagadas = [f["total"] for f in filas if f["estado"] in ("PAGADA", "ENTREGADA")]
    return render_template("reporte.html", filas=filas, desde=desde.strftime("%Y-%m-%d"), hasta=hasta.strftime("%Y-%m-%d"), e=e, aid=aid,
        asesores=bd().filas("SELECT * FROM asesores ORDER BY nombre"), monto=sum(pagadas), n=len(pagadas))


# ---------- El proyecto: caso, arquitectura, modelo y hallazgos ----------
def control():
    """Totales del origen, para validar la carga del warehouse."""
    b = bd(); uno = lambda q: b.una(q)["n"] or 0
    return [("Órdenes", f"{uno('SELECT COUNT(*) AS n FROM ordenes'):,}", "Órdenes"),
            ("Órdenes pagadas", f"{uno('SELECT COUNT(*) AS n FROM pagos'):,}", "Órdenes pagadas"),
            ("Monto pagado", soles(uno("SELECT SUM(monto) AS n FROM pagos")), "Monto pagado"),
            ("Ticket promedio", f"S/\u00a0{uno('SELECT SUM(monto) / COUNT(*) AS n FROM pagos'):,.2f}", "Ticket promedio"),
            ("Líneas de servicio", f"{uno('SELECT COUNT(*) AS n FROM orden_detalle'):,}", "Filas de hecho_servicios")]


def resumen_90():
    desde = db.txt(db.ahora() - timedelta(days=90))
    p = bd().filas("""SELECT p.monto, a.nombre AS asesor, (SELECT COUNT(*) FROM orden_detalle d JOIN servicios s ON s.id = d.servicio_id
        WHERE d.orden_id = o.id AND s.es_adicional = 1) AS extras FROM pagos p JOIN ordenes o ON o.id = p.orden_id JOIN asesores a ON a.id = o.asesor_id
        WHERE p.fecha >= ?""", desde)
    prom = lambda l: sum(l) / len(l) if l else 0
    g = defaultdict(list)
    for x in p: g[x["asesor"]].append(1 if x["extras"] else 0)
    ases = sorted((dict(nombre=k, cruce=100 * prom(v)) for k, v in g.items()), key=lambda x: -x["cruce"])
    return dict(desde=desde, ticket=prom([x["monto"] for x in p]), mes=len(p) / 3, ases=ases,
                con=prom([x["monto"] for x in p if x["extras"]]), sin=prom([x["monto"] for x in p if not x["extras"]]))


@app.get("/caso")
def caso():
    r = resumen_90(); a = r["ases"]
    return render_template("caso.html", ticket=r["ticket"], mes=r["mes"], brecha=a[0]["cruce"] - a[-1]["cruce"] if a else 0,
        n={t: bd().una(f"SELECT COUNT(*) AS n FROM {t}")["n"] for t in ("asesores", "clientes", "servicios")})


@app.get("/arquitectura")
def arquitectura(): return render_template("arquitectura.html")


# Documentación dentro de la app. Las cinco páginas las escribe herramientas/documentar.py
@app.get("/documentacion/fabric")
def doc_fabric(): return render_template("doc_fabric.html")


@app.get("/documentacion/correos")
def doc_correos(): return render_template("doc_correos.html")


@app.get("/documentacion/sql")
def doc_sql(): return render_template("doc_sql.html")


@app.get("/documentacion/negocio")
def doc_negocio(): return render_template("doc_negocio.html")


@app.get("/documentacion/operacion")
def doc_operacion(): return render_template("doc_operacion.html")


@app.get("/modelo")
def modelo(): return render_template("modelo.html", control=control())


@app.get("/hallazgos")
def hallazgos():
    r = resumen_90(); a = r["ases"]; dos = len(a) > 1
    rech = bd().una("""SELECT COUNT(DISTINCT o.id) AS n, SUM(d.precio) AS monto FROM ordenes o JOIN orden_detalle d ON d.orden_id = o.id
        WHERE o.estado = 'RECHAZADA' AND o.ingreso >= ?""", r["desde"])
    top = bd().una("""SELECT s.nombre, SUM(d.precio) AS monto, COUNT(*) AS n FROM pagos p JOIN orden_detalle d ON d.orden_id = p.orden_id
        JOIN servicios s ON s.id = d.servicio_id WHERE s.es_adicional = 1 AND p.fecha >= ? GROUP BY s.nombre ORDER BY SUM(d.precio) DESC""", r["desde"])
    return render_template("hallazgos.html", ticket=r["ticket"], con=r["con"], sin=r["sin"], mejor=a[0] if dos else None, peor=a[-1] if dos else None, rech=rech, top=top)


# Informe publicado en la web, con datos ficticios. Para usar el suyo, defina POWERBI_EMBED_URL
INFORME = "https://app.fabric.microsoft.com/view?r=eyJrIjoiNmEzOGVmYzMtZTNhZi00MmRlLWE1YjItMDEzMDVhZjEwOTJmIiwidCI6IjZiNGU3MzAyLWZiNDctNGRkNC05YWNkLWRlNDhjMzE5N2U4ZiIsImMiOjZ9"


@app.get("/powerbi")
def powerbi():
    u = os.environ.get("POWERBI_EMBED_URL") or INFORME
    return render_template("powerbi.html", url=u if u.startswith(("https://app.powerbi.com/", "https://app.fabric.microsoft.com/")) else "", control=[c[:2] for c in control()])


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)))
