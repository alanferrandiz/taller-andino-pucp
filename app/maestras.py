"""Mantenimiento de las tablas maestras (las dimensiones del negocio) y de los usuarios. Solo para ADMIN.

Cada tabla se describe como datos. Una sola página crea, edita y elimina en todas.
"""
from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request, url_for
import acceso, correo, db

zona = Blueprint("maestras", __name__)

# campo: (nombre, etiqueta, tipo, largo máximo, obligatorio)
TABLAS = {
    "servicios": dict(titulo="Servicios", uno="servicio", campos=[
        ("nombre", "Servicio", "texto", 80, 1), ("precio", "Precio en soles", "precio", 0, 1), ("es_adicional", "Es un servicio adicional", "si_no", 0, 0)],
        unicos=["nombre"], buscar=["nombre"], usos=[("orden_detalle", "servicio_id", "órdenes")]),
    "asesores": dict(titulo="Asesores", uno="asesor", campos=[("nombre", "Nombre", "texto", 80, 1)],
        unicos=["nombre"], buscar=["nombre"], usos=[("ordenes", "asesor_id", "órdenes"), ("usuarios", "asesor_id", "usuarios")]),
    "clientes": dict(titulo="Clientes", uno="cliente", campos=[
        ("documento", "Documento", "documento", 11, 1), ("nombre", "Nombre", "texto", 120, 1), ("correo", "Correo", "correo", 120, 1), ("telefono", "Teléfono", "texto", 20, 0)],
        unicos=["documento"], buscar=["documento", "nombre", "correo"], usos=[("vehiculos", "cliente_id", "vehículos")]),
    "vehiculos": dict(titulo="Vehículos", uno="vehículo", campos=[
        ("placa", "Placa", "placa", 10, 1), ("marca", "Marca", "texto", 40, 1), ("modelo", "Modelo", "texto", 40, 1), ("anio", "Año", "anio", 0, 1), ("cliente_id", "Cliente", "cliente", 0, 1)],
        unicos=["placa"], buscar=["placa", "marca", "modelo"], usos=[("ordenes", "vehiculo_id", "órdenes")]),
    "usuarios": dict(titulo="Usuarios", uno="usuario", campos=[
        ("correo", "Correo", "correo", 120, 1), ("nombre", "Nombre", "texto", 120, 1), ("rol", "Rol", "rol", 0, 1), ("asesor_id", "Atiende como", "asesor", 0, 0)],
        unicos=["correo"], buscar=["correo", "nombre"], usos=[]),
}


def leer(t, m, i):
    """Valida el formulario. Devuelve (datos, errores)."""
    b, f, d, err = current_app.bd(), request.form, {}, []
    for c, etiqueta, tipo, largo, oblig in m["campos"]:
        v = f.get(c, "").strip()
        if tipo == "si_no": d[c] = 1 if v else 0; continue
        if tipo in ("cliente", "asesor"):
            d[c] = int(v) if v.isdigit() and b.una(f"SELECT id FROM {tipo + ('es' if tipo == 'asesor' else 's')} WHERE id = ?", int(v)) else None
            if oblig and not d[c]: err.append("Elija un cliente.")
            continue
        if not v:
            if oblig: err.append(f"Falta: {etiqueta.lower()}.")
            d[c] = ""; continue
        if tipo == "precio":
            try: n = round(float(v), 2)
            except ValueError: n = 0
            if not 0 < n < 100000: err.append("El precio debe ser mayor que cero.")
            d[c] = n
        elif tipo == "anio":
            if not v.isdigit() or not 1980 <= int(v) <= db.ahora().year + 1: err.append("El año no es válido."); v = "0"
            d[c] = int(v)
        elif tipo == "rol":
            if v not in ("ADMIN", "ASESOR"): err.append("Elija un rol.")
            d[c] = v
        else:
            if tipo == "correo":
                v = v.lower()
                if not correo.valido(v): err.append("El correo no es válido.")
            if tipo == "documento" and (not v.isdigit() or not 8 <= len(v) <= 11): err.append("El documento debe tener entre 8 y 11 dígitos.")
            if tipo == "placa": v = v.upper()
            d[c] = v[:largo]
    if t == "usuarios":
        if d.get("rol") == "ASESOR" and not d.get("asesor_id"): err.append("Elija con qué asesor atiende este usuario.")
        if d.get("rol") == "ADMIN": d["asesor_id"] = None
        antes = b.una("SELECT correo, clave FROM usuarios WHERE id = ?", i) if i else None
        if not antes or antes["correo"] != d.get("correo"): d["clave"] = acceso.PENDIENTE      # se enlaza con Microsoft en el primer ingreso
        if i == g.usuario["id"] and d.get("rol") != "ADMIN" and not acceso.CLAVE_ADMIN: err.append("No puede quitarse a sí mismo el rol de administrador.")
    for c in m["unicos"]:
        if d.get(c) and b.una(f"SELECT id FROM {t} WHERE {c} = ? AND id <> ?", d[c], i or 0): err.append(f"Ya existe un registro con ese dato: {d[c]}.")
    return d, err


def escribir(t, accion):
    """En usuarios no se anota la sentencia: llevaría la identidad a la bitácora que se muestra en clase."""
    b = current_app.bd(); antes = b.registrar; b.registrar = antes and t != "usuarios"
    try: r = accion(b)
    finally: b.registrar = antes
    b.confirmar(); return r


def pagina(t, m, datos=None, errores=()):
    b = current_app.bd(); q = request.args.get("q", "").strip(); editar = request.args.get("editar", type=int)
    sql, p = f"SELECT * FROM {t}", []
    if q: sql += " WHERE " + " OR ".join(f"{c} LIKE ?" for c in m["buscar"]); p = [f"%{q}%"] * len(m["buscar"])
    filas = b.filas(sql + " ORDER BY id DESC", *p, maximo=60)
    actual = b.una(f"SELECT * FROM {t} WHERE id = ?", editar) if editar else None
    clientes = b.filas("SELECT id, nombre, documento FROM clientes ORDER BY nombre") if any(c[2] == "cliente" for c in m["campos"]) else []
    asesores = b.filas("SELECT id, nombre FROM asesores ORDER BY nombre") if t == "usuarios" else []
    for f in filas + ([actual] if actual else []): f.pop("clave", None)
    return render_template("maestras.html", t=t, m=m, tablas=TABLAS, filas=filas, q=q, editar=editar if actual else None, errores=errores,
        datos=datos if datos is not None else actual or {}, clientes=clientes, asesores=asesores, nombre_asesor={a["id"]: a["nombre"] for a in asesores}, nombre_cliente={c["id"]: c["nombre"] for c in clientes},
        total=b.una(f"SELECT COUNT(*) AS n FROM {t}")["n"], yo=g.usuario["id"], con_clave=bool(acceso.CLAVE_ADMIN))


@zona.route("/maestras/<t>", methods=["GET", "POST"])
def ver(t):
    m = TABLAS.get(t) or abort(404)
    if request.method == "GET": return pagina(t, m)
    i = request.args.get("editar", type=int)
    if i and not current_app.bd().una(f"SELECT id FROM {t} WHERE id = ?", i): abort(404)
    d, err = leer(t, m, i)
    if err: return pagina(t, m, request.form.to_dict(), err), 400
    if i: escribir(t, lambda b: b.ejecutar(f"UPDATE {t} SET " + ", ".join(f"{c} = ?" for c in d) + " WHERE id = ?", *d.values(), i))
    else:
        if t in ("clientes", "usuarios"): d["creado"] = db.txt(db.ahora())
        escribir(t, lambda b: b.insertar(t, **d))
    flash(f"{m['uno'].capitalize()} {'actualizado' if i else 'creado'}." + (" Las órdenes anteriores conservan su precio." if t == "servicios" and i else ""))
    return redirect(url_for("maestras.ver", t=t))


@zona.post("/maestras/<t>/<int:i>/eliminar")
def eliminar(t, i):
    m = TABLAS.get(t) or abort(404); b = current_app.bd()
    if t == "usuarios" and i == g.usuario["id"]: flash("No puede eliminar su propio usuario.", "error"); return redirect(url_for("maestras.ver", t=t))
    for tabla, col, que in m["usos"]:
        n = b.una(f"SELECT COUNT(*) AS n FROM {tabla} WHERE {col} = ?", i)["n"]
        if n: flash(f"No se puede eliminar: tiene {n} {que} que dependen de este registro.", "error"); return redirect(url_for("maestras.ver", t=t))
    escribir(t, lambda b: b.ejecutar(f"DELETE FROM {t} WHERE id = ?", i)); flash(f"{m['uno'].capitalize()} eliminado.")
    return redirect(url_for("maestras.ver", t=t))
