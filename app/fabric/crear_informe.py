import json, base64, re, sempy.fabric as fabric
H = "hecho_ordenes"
lit = lambda v: {"expr": {"Literal": {"Value": v}}}
txt = lambda v: lit("'" + v + "'")
col = lambda c: {"solid": {"color": txt(c)}}
LETRA = {"expr": {"Literal": {"Value": "'Segoe UI'"}}}
prop = lambda **k: [{"properties": k}]
ent = lambda q: H if q[0] == "*" else q.lstrip("^").split(".")[0]      # * es medida, ^ es el valor elegido de una columna
nom = lambda q: q[1:] if q[0] == "*" else q.split(".")[1]
ref = lambda q: f"Min({ent(q)}.{nom(q)})" if q[0] == "^" else ent(q) + "." + nom(q)
campo = lambda q: {("Measure" if q[0] == "*" else "Column"): {"Expression": {"SourceRef": {"Source": ent(q)}}, "Property": nom(q)}}
sel = lambda q: {**({"Aggregation": {"Expression": campo(q), "Function": 3}} if q[0] == "^" else campo(q)), "Name": ref(q)}
ENCABEZADOS = {"orden_id": "Orden", "mes": "Mes", "cliente": "Cliente", "placa": "Placa", "modelo": "Modelo", "asesor": "Asesor", "estado": "Estado", "Horas de ciclo": "Horas", "Monto pagado": "Pagado", "Ingreso por servicio": "Ingreso"}
marco = lambda t: {"title": prop(show=lit("true" if t else "false"), text=txt(t), fontSize=lit("13D"), bold=lit("true"), fontFamily=LETRA, fontColor=col("#121a42")), "background": prop(show=lit("true"), color=col("#FFFFFF"), transparency=lit("0D")), "border": prop(show=lit("true"), color=col("#FFFFFF"), radius=lit("14D")), "dropShadow": prop(show=lit("true"), preset=txt("Custom"), position=txt("Outer"), color=col("#121A42"), transparency=lit("88D"), shadowBlur=lit("14D"), shadowSpread=lit("1D"), shadowDistance=lit("3D"), angle=lit("90D")), "padding": prop(left=lit("14D"), right=lit("14D"), top=lit("10D"), bottom=lit("10D"))}
caja = lambda p, c: {**p, "z": 0, "config": json.dumps({"name": c.pop("id"), "layouts": [{"id": 0, "position": {**p, "z": 0}}], "singleVisual": c}), "filters": "[]"}
pos = lambda x, y, w, h: {"x": x, "y": y, "width": w, "height": h}
todos = lambda r: list(dict.fromkeys(q for l in r.values() for q in l))
consulta = lambda r, o: {"Version": 2, "From": [{"Name": e, "Entity": e, "Type": 0} for e in dict.fromkeys(ent(q) for q in todos(r))], "Select": [sel(q) for q in todos(r)], **({"OrderBy": [{"Direction": o[1], "Expression": {k: v for k, v in sel(o[0]).items() if k != "Name"}}]} if o else {})}
vis = lambda i, t, p, titulo, roles, orden=None, **ob: caja(pos(*p), {"id": i, "visualType": t, "projections": {k: [{"queryRef": ref(q), **({"active": True} if t != "tableEx" and q[0] not in "*^" else {})} for q in l] for k, l in roles.items()}, "prototypeQuery": consulta(roles, orden), **({"columnProperties": {ref(q): {"displayName": ENCABEZADOS[nom(q)]} for q in roles["Values"] if nom(q) in ENCABEZADOS}} if t == "tableEx" else {}), "drillFilterOtherVisuals": True, "objects": ob, "vcObjects": marco(titulo)})
nota = lambda i, p, *l: caja(pos(*p), {"id": i, "visualType": "textbox", "drillFilterOtherVisuals": True, "objects": {"general": [{"properties": {"paragraphs": [{"textRuns": [{"value": a, "textStyle": {"fontSize": b, "color": c, "fontWeight": d}}]} for a, b, c, d in l]}}]}, "vcObjects": {"background": prop(show=lit("false"))}})
hoja = lambda i, n, v, f="[]": {"name": i, "displayName": n, "displayOption": 1, "width": 1280, "height": 720, "filters": f, "config": json.dumps({"objects": {"background": prop(color=col("#EEF1FA"), transparency=lit("0D"))}}), "visualContainers": v}
azul = dict(dataPoint=prop(defaultColor=col("#2B54F0"), fill=col("#2B54F0")), labels=prop(show=lit("true"), fontSize=lit("11D")), valueAxis=prop(show=lit("false"), gridlineShow=lit("false"), showAxisTitle=lit("false")), categoryAxis=prop(showAxisTitle=lit("false"), fontSize=lit("11D"), maxMarginFactor=lit("50L")))
num = dict(labels=prop(fontSize=lit("26D"), fontFamily=LETRA, color=col("#121A42"), labelDisplayUnits=lit("1D")), categoryLabels=prop(show=lit("false")))
frase = dict(labels=prop(fontSize=lit("15D"), fontFamily=LETRA, color=col("#121A42")), categoryLabels=prop(show=lit("false")), wordWrap=prop(show=lit("true")))
T, M, P = "*Ticket promedio", "*Monto pagado", "*Órdenes pagadas"
tit = lambda i, a, b: nota(i, (30, 16, 1220, 92), (a, "26pt", "#121a42", "bold"), (b, "12pt", "#59617f", "normal"))
barra = lambda i, p, t, c, v: vis(i, "clusteredBarChart", p, t, {"Category": [c], "Y": [v]}, (v, 2), **azul)
columna = lambda i, p, t, c, v: vis(i, "clusteredColumnChart", p, t, {"Category": [c], "Y": [v]}, (c, 1), **azul)
dato = lambda i, p, t, v: vis(i, "card", p, t, {"Values": [v]}, **num)
filtro = lambda i, p, t, c: vis(i, "slicer", p, t, {"Values": [c]}, (c, 1), data=prop(mode=txt("Dropdown")), header=prop(show=lit("false")))
reloj = lambda i, p: vis(i, "gauge", p, "Ticket promedio contra la meta de S/ 500", {"Y": [T], "TargetValue": ["*Meta"], "MaxValue": ["*Tope"]}, dataPoint=prop(fill={"solid": {"color": {"expr": {"Measure": {"Expression": {"SourceRef": {"Entity": H}}, "Property": "Color del semáforo"}}}}}, target=col("#121A42")))
combo = lambda i, p: destacar(columna(i, p, "Ticket promedio por mes. Naranja: el más alto", "dim_fecha.mes", T), "Color 6", True)
def boton_detalle(i, destino, p=(930, 546, 320, 44), apagado="Elija una barra para ver su detalle"):
    """Se activa al elegir una barra. Hace lo mismo que el clic derecho, Obtener detalles."""
    letra = lambda estado, t, c: {"properties": {"text": txt(t), "fontSize": lit("12D"), "bold": lit("true"), "fontColor": col(c)}, "selector": {"id": estado}}
    fondo = lambda estado, c: {"properties": {"fillColor": col(c), "transparency": lit("0D")}, "selector": {"id": estado}}
    mostrar = {"properties": {"show": lit("true")}}
    return caja(pos(*p), {"id": i, "visualType": "actionButton", "drillFilterOtherVisuals": True, "objects": {"icon": [{"properties": {"shapeType": txt("blank")}, "selector": {"id": "default"}}],
        "text": [mostrar, letra("default", "Ver detalle de la barra", "#FFFFFF"), letra("disabled", apagado, "#59617F")],
        "shape": [{"properties": {"tileShape": txt("rectangleRounded"), "rectangleRoundedCurve": lit("10L")}, "selector": {"id": "default"}}],
        "outline": [{"properties": {"show": lit("false")}}],
        "fill": [mostrar, fondo("default", "#2B54F0"), fondo("disabled", "#DDE3F8")]}, "vcObjects": {"visualLink": prop(show=lit("true"), type=txt("Drillthrough"), drillthroughSection=txt(destino)), "background": prop(show=lit("false"))}})
def fondo_de(v, c, radio=14):
    """Pone un color de fondo con esquinas redondeadas a un cuadro de texto."""
    x = json.loads(v["config"]); m = marco(""); m["background"], m["border"] = prop(show=lit("true"), color=col(c), transparency=lit("0D")), prop(show=lit("true"), color=col(c), radius=lit(f"{radio}D"))
    x["singleVisual"]["vcObjects"] = m; v["config"] = json.dumps(x); return v
blanca = lambda i, p, *l: fondo_de(nota(i, p, *l), "#FFFFFF")
lectura = dict(labels=prop(fontSize=lit("15D"), fontFamily=LETRA, color=col("#121A42")), categoryLabels=prop(show=lit("false")), wordWrap=prop(show=lit("true")))
grande = lambda tam, color: dict(labels=prop(fontSize=lit(f"{tam}D"), fontFamily=LETRA, color=col(color), bold=lit("true")), categoryLabels=prop(show=lit("false")), wordWrap=prop(show=lit("true")))
def fila(i, y, alto, rotulo, ingles, contenido, ancho=560, lado=200):
    """Una fila de ficha: rótulo azul a la izquierda y su texto a la derecha, que sale de una medida."""
    r = fondo_de(nota(i + "r", (30, y, lado, alto), (rotulo, "15pt", "#ffffff", "bold"), (ingles, "9pt", "#b9c2ee", "normal")), "#121A42")
    p = (30 + lado + 10, y, ancho, alto)
    return [r, vis(i + "c", "card", p, "", {"Values": [contenido]}, **lectura)]
LINEA_META = [{"properties": {"show": lit("true"), "displayName": txt("Meta S/ 500"), "value": lit("500D"), "lineColor": col("#121A42"), "style": txt("dashed"), "dataLabelShow": lit("true"), "dataLabelText": txt("Name"), "dataLabelColor": col("#121A42")}, "selector": {"id": "1"}}]
def destacar(v, medida=None, meta=False):
    """Atributos preatentivos: una sola barra naranja y el resto gris, cifras en negrita y, si se pide, la línea de la meta."""
    x = json.loads(v["config"]); o = x["singleVisual"]["objects"]
    if medida: o["dataPoint"] = [{"properties": {"fill": {"solid": {"color": {"expr": {"Measure": {"Expression": {"SourceRef": {"Entity": H}}, "Property": medida}}}}}}, "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}}]
    o["labels"][0]["properties"].update(bold=lit("true"), color=col("#121A42"))
    if meta: o["labels"][0]["properties"]["labelPosition"] = txt("InsideBase"); o["y1AxisReferenceLine"] = LINEA_META      # la cifra va en la base y no choca con la línea
    v["config"] = json.dumps(x); return v
grafico_adicional = lambda i, p: destacar(barra(i, p, "Órdenes con un servicio adicional, por asesor", "dim_asesor.asesor", "*% con adicional"), "Color 2")
# ---------- La historia, con la estructura de los portafolios: inicio, caso de negocio, indicador, dashboard y reporte.
h1 = hoja("p1", "Inicio", [tit("a1", "¿Llega el taller a la meta de ticket promedio?", "Taller Andino. Empresa y datos ficticios. Fuente: data warehouse TALLER_WH."), reloj("a2", (30, 108, 600, 450)), combo("a3", (650, 108, 600, 398)), boton_detalle("a8", "detalle_mes", (650, 516, 600, 42), "Elija un mes para ver sus órdenes")] + [
    blanca(f"a{4 + n}", (30 + 308 * n, 572, 296, 118), (t, "15pt", "#2b54f0", "bold"), (d, "12pt", "#121a42", "normal")) for n, (t, d) in enumerate([
        ("1. Caso de negocio", "Qué quiere lograr el taller, con qué estrategia y cuánto ganaría."), ("2. Indicador", "Qué mide el ticket promedio, cómo se calcula y cuándo está en verde."),
        ("3. Dashboard", "Los números de hoy, con filtros por asesor, mes y marca."), ("4. Reporte", "La historia completa: qué pasa, por qué importa y qué hacer. Luego, diez preguntas.")])])
h2 = hoja("p2", "Caso de negocio", [tit("e1", "Caso de negocio: vender más en cada visita", "Taller Andino repara autos particulares. Cobra bien los servicios principales, pero no siempre ofrece un adicional."),
    *fila("e2", 108, 184, "Objetivo", "Objective", "*Objetivo del caso"),
    *fila("e3", 304, 184, "Estrategia", "Strategy", "*Estrategia del caso"),
    *fila("e4", 500, 190, "Costo y beneficio", "Cost-benefit", "*Beneficio del caso"),
    grafico_adicional("e5", (820, 108, 430, 526)), boton_detalle("e6", "detalle_asesor", (820, 646, 430, 44), "Elija un asesor para ver sus órdenes")])
rango = lambda i, x, c, letra, a, b: fondo_de(nota(i, (x, 578, 180, 112), (a, "15pt", letra, "bold"), (b, "11pt", letra, "normal")), c)
h3 = hoja("p3", "Indicador", [tit("b1", "Indicador: ticket promedio mensual", "Cuánto paga en promedio un cliente por cada orden atendida."),
    *fila("b2", 108, 108, "Definición", "Definition", "*Definición del indicador"),
    *fila("b3", 226, 88, "Fórmula", "Formula", "*Fórmula del indicador"),
    *fila("b4", 324, 88, "Unidad y frecuencia", "Unit and frequency", "*Unidad del indicador"),
    *fila("b5", 422, 146, "Impacto económico", "Economic impact", "*Impacto del indicador"),
    fondo_de(nota("b6", (30, 578, 200, 112), ("Rangos", "15pt", "#ffffff", "bold"), ("Ranges", "9pt", "#b9c2ee", "normal")), "#121A42"),
    rango("b7", 240, "#12A37F", "#ffffff", "Verde", "S/ 500 o más"), rango("b8", 430, "#FFB81F", "#121a42", "Amarillo", "De S/ 400 a menos de S/ 500"), rango("b9", 620, "#D93A54", "#ffffff", "Rojo", "Menos de S/ 400"),
    dato("b10", (820, 108, 430, 130), "Ticket promedio actual", T), destacar(barra("b11", (820, 250, 430, 384), "Ticket promedio por asesor", "dim_asesor.asesor", T), "Color 1", True), boton_detalle("b12", "detalle_asesor", (820, 646, 430, 44), "Elija un asesor para ver sus órdenes")])
h4 = hoja("p4", "Dashboard", [tit("c1", "Dashboard de Taller Andino", "Filtre por asesor, mes o marca. Naranja: el valor más alto. Para ver las órdenes, elija una barra y pulse el botón de abajo."), filtro("c2", (30, 104, 296, 78), "Asesor", "dim_asesor.asesor"), filtro("c3", (338, 104, 296, 78), "Mes", "dim_fecha.mes"), filtro("c4", (646, 104, 296, 78), "Marca del auto", "dim_vehiculo.marca"), vis("c14", "card", (954, 104, 296, 78), "Último pago registrado", {"Values": ["*Último pago"]}, **frase),
    reloj("c15", (30, 194, 604, 240)), dato("c5", (646, 194, 296, 114), "Ticket promedio", T), dato("c6", (954, 194, 296, 114), "Monto pagado", M), dato("c7", (646, 320, 296, 114), "Cotizaciones aprobadas", "*% aprobadas"), dato("c8", (954, 320, 296, 114), "Horas del ingreso a la entrega", "*Horas de ciclo"),
    destacar(columna("c9", (30, 446, 604, 204), "Monto pagado por mes", "dim_fecha.mes", M), "Color del mes"), destacar(barra("c10", (646, 446, 296, 204), "Ticket por asesor", "dim_asesor.asesor", T), "Color 1"), destacar(barra("c11", (954, 446, 296, 204), "Órdenes con adicional", "dim_asesor.asesor", "*% con adicional"), "Color 2"), boton_detalle("c12", "detalle_mes", (30, 658, 604, 38), "Elija un mes para ver sus órdenes"), boton_detalle("c13", "detalle_asesor", (646, 658, 604, 38), "Elija un asesor para ver sus órdenes")])
dos_tickets = vis("f2", "clusteredColumnChart", (30, 104, 740, 290), "Ticket promedio por mes, en soles: con y sin un servicio adicional", {"Category": ["dim_fecha.mes"], "Y": ["*Ticket con adicional", "*Ticket sin adicional"]}, ("dim_fecha.mes", 1), **{**azul, "labels": prop(show=lit("true"), fontSize=lit("11D"), labelPrecision=lit("0L"), labelDisplayUnits=lit("1D")), "legend": prop(show=lit("true"), position=txt("Top"), fontSize=lit("11D")),
    "dataPoint": [{"properties": {"fill": col("#FF6A3D")}, "selector": {"metadata": ref("*Ticket con adicional")}}, {"properties": {"fill": col("#B4BAD0")}, "selector": {"metadata": ref("*Ticket sin adicional")}}]})
def paso(i, y, rotulo, ingles, cifra, contenido, letra=24):
    """Un paso de la historia: rótulo, la cifra clave en grande y naranja, y la explicación."""
    r, c = fila(i, y, 74, rotulo, ingles, contenido, 750, 220); x = json.loads(c["config"]); c["x"] = 500; x["layouts"][0]["position"]["x"] = 500; c["config"] = json.dumps(x)
    return [r, vis(i + "n", "card", (260, y, 230, 74), "", {"Values": [cifra]}, **grande(letra, "#FF6A3D")), c]
h5 = hoja("p5", "Reporte", [tit("f1", "Reporte: cada auto que sale sin un adicional baja el ticket", "Naranja: órdenes con un servicio adicional, y el asesor que más los vende. Solo el naranja pasa la línea de la meta."),
    destacar(dos_tickets, meta=True), boton_detalle("f3", "detalle_mes", (30, 402, 740, 38), "Elija un mes para ver sus órdenes"), grafico_adicional("f4", (790, 104, 460, 290)), boton_detalle("f5", "detalle_asesor", (790, 402, 460, 38), "Elija un asesor para ver sus órdenes"),
    *paso("f6", 452, "¿Qué pasa?", "What", "*Cifra qué pasa", "*Historia qué pasa"), *paso("f7", 534, "¿Por qué importa?", "So what", "*Cifra por qué importa", "*Historia por qué importa"), *paso("f8", 616, "¿Qué hacer?", "Now what", "*Cifra qué hacer", "*Historia qué hacer", 17)])
def medidas_historia():
    """Textos que se escriben solos con los datos. Cambian con los filtros."""
    soles = lambda x: f'"S/ " & FORMAT({x}, "#,0")'
    luz = 'VAR t = [Ticket promedio] VAR luz = IF(t >= [Meta], "verde", IF(t >= 400, "amarillo", "rojo")) '
    con, sin = [f"CALCULATE([Ticket promedio], hecho_ordenes[con_adicional] = {n})" for n in (1, 0)]
    fin = 'FORMAT(CALCULATE(MAX(hecho_ordenes[fecha]), hecho_ordenes[pagada] = 1), "dd/MM/yyyy")'
    return {"Último pago": fin,
        "Color del semáforo": 'VAR t = [Ticket promedio] RETURN IF(t >= [Meta], "#12A37F", IF(t >= 400, "#FFB81F", "#D93A54"))',
        "Color del mes": 'VAR t = MAXX(ALL(dim_fecha[mes]), [Monto pagado]) RETURN IF([Monto pagado] = t, "#FF6A3D", "#C9CCD6")',
        "Cifra qué pasa": soles("[Ticket promedio]"), "Cifra por qué importa": f'IF([Ticket promedio] >= [Meta], "Meta cumplida", {soles("[Ingreso por alcanzar]")})', "Cifra qué hacer": "[Ganador 2]",
        "Ticket con adicional": con, "Ticket sin adicional": sin,
        "Definición del indicador": '"Monto promedio que paga un cliente por cada orden. Si sube, el taller gana más con los mismos autos."',
        "Fórmula del indicador": '"Monto pagado  ÷  Órdenes pagadas"',
        "Unidad del indicador": '"Soles por orden. Se revisa cada mes."',
        "Estrategia del caso": '"Ofrecer al menos un servicio adicional en cada ingreso. Usar como modelo la forma de atender de " & [Ganador 2] & ", que más adicionales vende, y medir el cambio a 30 días."',
        "Objetivo del caso": luz + f'RETURN "Al " & {fin} & ", el ticket promedio es " & {soles("t")} & " (semáforo " & luz & "). El objetivo es llegar a " & {soles("[Meta]")} & " por orden (semáforo verde) en los próximos 30 días."',
        "Beneficio del caso": f'"Beneficio: llegar a la meta habría sumado " & {soles("[Ingreso por alcanzar]")} & " en las " & FORMAT([Órdenes pagadas], "#,0") & " órdenes pagadas. Costo: horas de capacitación de los asesores, que el taller debe estimar antes de empezar. No se compran equipos."',
        "Impacto del indicador": f'VAR n = [Órdenes pagadas] RETURN "Cada sol adicional en el ticket suma " & {soles("n")} & " en " & FORMAT(n, "#,0") & " órdenes pagadas. Pasar de " & {soles("[Ticket promedio]")} & " a " & {soles("[Meta]")} & " habría sumado " & {soles("[Ingreso por alcanzar]")} & " sin atender más autos."',
        "Historia qué pasa": luz + f'RETURN "El ticket promedio es " & {soles("t")} & ", en semáforo " & luz & ". Con un servicio adicional es " & {soles(con)} & "; sin él, " & {soles(sin)} & "."',
        "Historia por qué importa": f'IF([Ticket promedio] >= [Meta], "Se cumple la meta de " & {soles("[Meta]")} & " por orden. Conviene mantener lo que se hace.", "Cada orden queda " & {soles("MAX([Meta] - [Ticket promedio], 0)")} & " por debajo de la meta. En " & FORMAT([Órdenes pagadas], "#,0") & " órdenes pagadas son " & {soles("[Ingreso por alcanzar]")} & " que el taller no cobró.")',
        "Historia qué hacer": '"Ofrecer un servicio adicional en cada ingreso. Compartir con el equipo la forma de atender de " & [Ganador 2] & " y medir el ticket a los 30 días."'}
# ---------- Diez preguntas, con el formato de los portafolios: pregunta arriba, gráfico al centro y respuesta escrita.
# Atributos preatentivos, para ver la respuesta antes de leerla:
#   color: una sola barra naranja y el resto gris    posición: de mayor a menor, y la línea de la meta
#   tamaño: el ganador y su valor en letra grande    grosor: negrita solo en las palabras clave de la pregunta
# clave: (número, título corto, pregunta, campo, medida, formato DAX, frase con {0} nombre y {1} valor, vínculo con el indicador, decisión, límite)
PREGUNTAS = [
 (1, "¿Qué asesor logra el mayor ticket promedio?", "dim_asesor.asesor", T, "S/ #,0", "{0} logra el mayor ticket promedio, con {1} por orden.", "Muestra quién ya está más cerca de la meta de S/ 500.", "Tomar como modelo su forma de atender y compartirla con el equipo.", "El promedio sube o baja mucho si un asesor tiene pocas órdenes."),
 (2, "¿Qué asesor vende más servicios adicionales?", "dim_asesor.asesor", "*% con adicional", "0 %", "{0} incluye un adicional en {1} de sus órdenes pagadas.", "Cada adicional aumenta el monto de la orden sin sumar clientes.", "Ofrecer al menos un adicional en cada ingreso.", "Mide si se vendió un adicional, no cuántos ni de qué precio."),
 (3, "¿Qué servicio genera más ingreso?", "dim_servicio.servicio", "*Ingreso por servicio", "S/ #,0", "{0} es el servicio que más ingresa, con {1}.", "Los servicios de mayor precio empujan el ticket hacia arriba.", "Asegurar repuestos y horas de taller para este servicio.", "Es ingreso, no utilidad: el modelo no tiene costos."),
 (4, "¿Qué marca de auto deja más ingreso?", "dim_vehiculo.marca", M, "S/ #,0", "{0} es la marca que deja más ingreso, con {1}.", "Indica dónde está el volumen que sostiene el indicador.", "Preparar paquetes de mantenimiento para esa marca.", "Una marca puede ingresar más solo porque trae más autos."),
 (5, "¿Qué modelo de auto tiene el mayor ticket promedio?", "dim_vehiculo.modelo", T, "S/ #,0", "{0} es el modelo con mayor ticket promedio: {1}.", "Señala qué clientes ya pagan cerca o por encima de la meta.", "Revisar qué servicios compran y ofrecerlos a otros modelos.", "Conviene mirar en el detalle cuántas órdenes hay por modelo."),
 (6, "¿En qué mes fue más alto el ticket promedio?", "dim_fecha.mes", T, "S/ #,0", "El mes con mayor ticket promedio fue {0}, con {1}.", "Muestra si el indicador avanza hacia la meta con el tiempo.", "Buscar qué se hizo distinto ese mes y repetirlo.", "El mes en curso está incompleto."),
 (7, "¿Qué día de la semana se cobra más?", "dim_fecha.dia_semana", M, "S/ #,0", "El día con más cobros es {0}, con {1}.", "Ayuda a ofrecer adicionales cuando hay más clientes en caja.", "Reforzar la atención ese día.", "Usa la fecha del pago, no la del ingreso del auto."),
 (8, "¿Con qué medio de pago se cobra más?", H + ".medio_pago", M, "S/ #,0", "{0} es el medio con más monto cobrado: {1}.", "Un pago fácil ayuda a aceptar un servicio adicional.", "Mantener disponible ese medio y revisar sus comisiones.", "El modelo no guarda las comisiones de cada medio."),
 (9, "¿Qué asesor consigue más cotizaciones aprobadas?", "dim_asesor.asesor", "*% aprobadas", "0 %", "{0} consigue la mayor aprobación: {1} de sus cotizaciones respondidas.", "Una cotización rechazada no llega a pagarse ni suma ingreso.", "Comparar cómo explica el precio frente a los demás.", "No se registra el motivo de cada rechazo."),
 (10, "¿Qué marca tarda más del ingreso a la entrega?", "dim_vehiculo.marca", "*Horas de ciclo", "0.0", "{0} es la marca que más demora, con {1} horas en promedio.", "Menos horas liberan espacio para atender más órdenes.", "Revisar si faltan repuestos de esa marca.", "Solo cuenta las órdenes entregadas, e incluye noches y domingos."),
]
dax = lambda q: ("[" + nom(q) + "]") if q[0] == "*" else ent(q) + "[" + nom(q) + "]"
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "setiembre", "octubre", "noviembre", "diciembre"]
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
def en_palabras(c, x):
    """2026-11 se escribe noviembre de 2026, y 1 Lun se escribe lunes."""
    if c == "dim_fecha.mes": return f"SWITCH(RIGHT({x}, 2), " + ", ".join(f'"{n:02d}", "{m}"' for n, m in enumerate(MESES, 1)) + f') & " de " & LEFT({x}, 4)'
    if c == "dim_fecha.dia_semana": return f"SWITCH(LEFT({x}, 1), " + ", ".join(f'"{n}", "{d}"' for n, d in enumerate(DIAS, 1)) + ")"
    return x
def medidas_nuevas():
    """Dos medidas por pregunta: la respuesta escrita y el color que resalta la barra ganadora."""
    r = {}
    for n, _, c, m, fmt, frase_, *_ in PREGUNTAS:
        a, resto = frase_.split("{0}"); b, d = resto.split("{1}")
        tabla = f'TOPN(1, FILTER(ADDCOLUMNS(ALL({dax(c)}), "@v", {dax(m)}), NOT ISBLANK([@v]) && NOT ISBLANK({dax(c)})), [@v], DESC)'
        valor = f'SUBSTITUTE(FORMAT(MAXX(t, [@v]), "{"0%" if fmt == "0 %" else fmt.replace("S/ ", "")}"), "%", " %")'
        r[f"Respuesta {n}"] = f'VAR t = {tabla} RETURN "{a}" & {en_palabras(c, f"MAXX(t, {dax(c)})")} & "{b}{"S/ " if fmt[0] == "S" else ""}" & {valor} & "{d}"'
        r[f"Ganador {n}"] = f'VAR t = {tabla} RETURN {en_palabras(c, f"MAXX(t, {dax(c)})")}'
        r[f"Valor {n}"] = f'VAR t = {tabla} RETURN "{"S/ " if fmt[0] == "S" else ""}" & {valor} & "{" h" if m == "*Horas de ciclo" else ""}"'
        r[f"Color {n}"] = f'VAR t = MAXX(ALL({dax(c)}), {dax(m)}) RETURN IF({dax(m)} = t, "#FF6A3D", "#C9CCD6")'
    return r
volver = lambda i: caja(pos(24, 18, 44, 44), {"id": i, "visualType": "actionButton", "drillFilterOtherVisuals": True, "objects": {"icon": [{"properties": {"shapeType": txt("back")}, "selector": {"id": "default"}}]}, "vcObjects": {"visualLink": prop(show=lit("true"), type=txt("Back")), "background": prop(show=lit("false"))}})
# Palabras de cada pregunta que van en negrita
CLAVES = {1: ["asesor", "mayor ticket promedio"], 2: ["asesor", "más servicios adicionales"], 3: ["servicio", "más ingreso"], 4: ["marca", "más ingreso"], 5: ["modelo", "mayor ticket promedio"], 6: ["mes", "más alto", "ticket promedio"], 7: ["día de la semana", "más"], 8: ["medio de pago", "más"], 9: ["asesor", "más cotizaciones aprobadas"], 10: ["marca", "tarda más"]}
def con_negrita(n, texto):
    partes = re.split("(" + "|".join(sorted(map(re.escape, CLAVES[n]), key=len, reverse=True)) + ")", texto)
    return [{"value": p, "textStyle": {"fontSize": "20pt", "color": "#121a42", "fontWeight": "bold" if p in CLAVES[n] else "normal"}} for p in partes if p]
def titulo_pregunta(i, n, texto, por_asesor):
    runs = [{"value": f"{n}. ", "textStyle": {"fontSize": "20pt", "color": "#ff6a3d", "fontWeight": "bold"}}] + con_negrita(n, texto)
    periodo = [{"value": "Incluye todos los meses. Puede elegir un asesor." if por_asesor else "Incluye todos los meses, salvo que elija uno.", "textStyle": {"fontSize": "10pt", "color": "#59617f"}}]
    return caja(pos(30, 46, 1220, 76), {"id": i, "visualType": "textbox", "drillFilterOtherVisuals": True, "objects": {"general": [{"properties": {"paragraphs": [{"textRuns": runs}, {"textRuns": periodo}]}}]}, "vcObjects": {"background": prop(show=lit("false"))}})
TITULOS = {"*Ingreso por servicio": "Ingreso", "*% con adicional": "Órdenes con un servicio adicional", "*% aprobadas": "Cotizaciones aprobadas", "*Horas de ciclo": "Horas del ingreso a la entrega"}
def oscura(v):
    """Tarjeta azul oscuro: la respuesta es lo último que se lee y debe pesar más."""
    x = json.loads(v["config"]); m = x["singleVisual"]["vcObjects"]
    m["background"], m["border"] = prop(show=lit("true"), color=col("#121A42"), transparency=lit("0D")), prop(show=lit("true"), color=col("#121A42"), radius=lit("14D"))
    m["title"][0]["properties"]["fontColor"] = col("#FFB81F"); v["config"] = json.dumps(x); return v
def pagina_pregunta(n, pregunta, c, m, fmt, frase_, vinculo, decision, limite):
    q = f"q{n}"; tiempo = ent(c) == "dim_fecha"; destino = "detalle_" + next(k for k, _, x in CAMPOS if x == c)
    color = [{"properties": {"fill": {"solid": {"color": {"expr": {"Measure": {"Expression": {"SourceRef": {"Entity": H}}, "Property": f"Color {n}"}}}}}}, "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}}]
    objetos = {**azul, "dataPoint": color, "labels": prop(show=lit("true"), fontSize=lit("12D"), bold=lit("true"), color=col("#121A42"), labelDisplayUnits=lit("1D"))}
    if m == T: objetos["labels"] = prop(show=lit("true"), fontSize=lit("12D"), bold=lit("true"), color=col("#121A42"), labelPosition=txt("InsideBase"))      # no choca con la línea de meta
    if m == T: objetos["y1AxisReferenceLine"] = [{"properties": {"show": lit("true"), "displayName": txt("Meta S/ 500"), "value": lit("500D"), "lineColor": col("#121A42"), "style": txt("dashed"), "dataLabelShow": lit("true"), "dataLabelText": txt("Name"), "dataLabelColor": col("#121A42")}, "selector": {"id": "1"}}]
    eje = {"dim_asesor.asesor": "asesor", "dim_servicio.servicio": "servicio", "dim_vehiculo.marca": "marca", "dim_vehiculo.modelo": "modelo", "dim_fecha.mes": "mes", "dim_fecha.dia_semana": "día"}.get(c, "medio de pago")
    graf = vis(q + "g", "clusteredColumnChart" if tiempo else "clusteredBarChart", (30, 126, 880, 464), f"{TITULOS.get(m, nom(m))} por {eje}", {"Category": [c], "Y": [m]}, (c, 1) if tiempo else (m, 2), **objetos)
    corte = ("Asesor", "dim_asesor.asesor") if tiempo or c == H + ".medio_pago" else ("Mes", "dim_fecha.mes")
    tarjeta = lambda i, p, t, med, ob: vis(q + i, "card", p, t, {"Values": [med]}, **ob)
    return hoja(f"pregunta{n}", f"Pregunta {n}", [titulo_pregunta(q + "t", n, pregunta, corte[0] == "Asesor"), graf, filtro(q + "f", (930, 126, 320, 76), *corte),
        tarjeta("w", (930, 212, 320, 78), "Destaca", f"*Ganador {n}", grande(13 if n == 3 else 18, "#FF6A3D")), tarjeta("v", (930, 298, 320, 78), TITULOS.get(m, nom(m)), f"*Valor {n}", grande(24, "#FF6A3D")),
        nota(q + "l", (930, 382, 320, 160), ("Decisión sugerida", "11pt", "#121a42", "bold"), (decision, "10pt", "#59617f", "normal"), ("Límite del análisis", "11pt", "#121a42", "bold"), (limite, "10pt", "#59617f", "normal")),
        boton_detalle(q + "b", destino), oscura(tarjeta("r", (30, 602, 1220, 92), "Respuesta", f"*Respuesta {n}", grande(18, "#FFFFFF")))])
# Una página de detalle por campo. Se llega con clic derecho desde cualquier gráfico que use ese campo.
CAMPOS = [("asesor", "Detalle por asesor", "dim_asesor.asesor"), ("servicio", "Detalle por servicio", "dim_servicio.servicio"), ("marca", "Detalle por marca", "dim_vehiculo.marca"), ("modelo", "Detalle por modelo", "dim_vehiculo.modelo"), ("mes", "Detalle por mes", "dim_fecha.mes"), ("dia", "Detalle por día", "dim_fecha.dia_semana"), ("medio", "Detalle por medio de pago", H + ".medio_pago")]
def tabla(cols):
    """Encabezado oscuro, filas alternadas y columnas que llenan el ancho."""
    return {"grid": prop(textSize=lit("11D"), gridVertical=lit("false"), gridHorizontal=lit("false"), rowPadding=lit("4D"), outlineColor=col("#121A42")),
        "columnHeaders": prop(backColor=col("#121A42"), fontColor=col("#FFFFFF"), bold=lit("true"), autoSizeColumnWidth=lit("false")),
        "values": prop(backColorPrimary=col("#FFFFFF"), backColorSecondary=col("#F3F5FD"), fontColorPrimary=col("#121A42"), fontColorSecondary=col("#121A42")),
        "total": prop(backColor=col("#E3E7FA"), fontColor=col("#121A42"), bold=lit("true")),
        "columnWidth": [{"properties": {"value": lit(f"{int(1150 / len(cols)) + a}D")}, "selector": {"metadata": ref(x)}} for x in cols for a in [{"orden_id": -40, "cliente": 40}.get(nom(x), 0)]]}
def pagina_detalle(clave, titulo, c):
    q = "d" + clave; serv = clave == "servicio"
    cols = [H + ".orden_id" if not serv else "hecho_servicios.orden_id", "dim_fecha.mes", "dim_vehiculo.cliente", "dim_vehiculo.placa", "dim_vehiculo.modelo", "dim_asesor.asesor"] + (["*Ingreso por servicio"] if serv else [H + ".estado", M, "*Horas de ciclo"])
    f = json.dumps([{"name": "F" + clave, "expression": {"Column": {"Expression": {"SourceRef": {"Entity": ent(c)}}, "Property": nom(c)}}, "type": "Categorical", "howCreated": 5}])
    tarjetas = [("Total", "*Ingreso por servicio")] if serv else [("Órdenes pagadas", P), ("Monto pagado", M), ("Ticket promedio", T)]
    h = hoja("detalle_" + clave, titulo, [volver(q + "v"), nota(q + "t", (80, 14, 640, 60), (titulo, "24pt", "#121a42", "bold")), vis(q + "s", "card", (730, 10, 520, 66), "Elegido", {"Values": ["^" + c]}, **frase)] + [dato(q + str(x), (30 + 410 * x, 86, 396, 110), a, b) for x, (a, b) in enumerate(tarjetas)] + [vis(q + "x", "tableEx", (30, 206, 1220, 494), "Órdenes que forman el número", {"Values": cols}, (cols[0], 2), **tabla(cols))], f)
    x = json.loads(h["config"]); x["visibility"] = 1; h["config"] = json.dumps(x); return h
preguntas, detalles = [pagina_pregunta(*p) for p in PREGUNTAS], [pagina_detalle(*c) for c in CAMPOS]
TEMA = {"name": "CY24SU10", "dataColors": ["#2B54F0", "#FF6A3D", "#12A37F", "#FFB81F", "#8D6BF0", "#F0526A", "#59617F", "#7FA0FF"], "foreground": "#141B3C", "background": "#FFFFFF", "tableAccent": "#2B54F0", "textClasses": {"label": {"fontFace": "Segoe UI", "fontSize": 10, "color": "#141B3C"}, "callout": {"fontFace": "Segoe UI Semibold", "fontSize": 26, "color": "#121A42"}, "title": {"fontFace": "Segoe UI Semibold", "fontSize": 12, "color": "#121A42"}}, "visualStyles": {"*": {"*": {}}}}
informe = {"config": json.dumps({"version": "5.59", "themeCollection": {"baseTheme": {"name": "CY24SU10", "version": "5.61", "type": 2}}, "activeSectionIndex": 0, "defaultDrillFilterOtherVisuals": True, "linguisticSchemaSyncVersion": 0, "settings": {"useNewFilterPaneExperience": True, "allowChangeFilterTypes": True, "useStylableVisualContainerHeader": True, "queryLimitOption": 6, "exportDataMode": 1, "useDefaultAggregateDisplayName": True}, "objects": {"section": prop(verticalAlignment=txt("Top")), "outspacePane": prop(expanded=lit("false"))}}), "layoutOptimization": 0, "resourcePackages": [{"resourcePackage": {"disabled": False, "items": [{"name": "CY24SU10", "path": "BaseThemes/CY24SU10.json", "type": 202}], "name": "SharedResources", "type": 2}}], "sections": [h1, h2, h3, h4, h5] + preguntas + detalles}
informe["pods"] = [{"name": "Pod" + k, "boundSection": "detalle_" + k, "parameters": json.dumps([{"name": "Param_F" + k, "boundFilter": "F" + k, "isLegacySingleSelection": False, "asAggregation": False, "fieldExpr": {"Column": {"Expression": {"SourceRef": {"Entity": ent(x)}}, "Property": nom(x)}}}]), "type": 1, "config": json.dumps({"acceptsFilterContext": 0})} for k, _, x in CAMPOS]
# ---------- Diseño común: menú lateral oscuro, como el de la aplicación, y el contenido a la derecha.
ANCHO, ALTO, MENU = 1464, 823, 190
def menu(i):
    fondo = lambda n, p, c: caja(pos(*p), {"id": i + n, "visualType": "textbox", "drillFilterOtherVisuals": True, "objects": {"general": [{"properties": {"paragraphs": [{"textRuns": [{"value": " "}]}]}}]}, "vcObjects": {"background": prop(show=lit("true"), color=col(c), transparency=lit("0D"))}})
    estado = lambda e, **k: {"properties": k, "selector": {"id": e}}
    return [fondo("m1", (0, 0, MENU, ALTO), "#121A42"), fondo("m2", (18, 26, 6, 44), "#FFB81F"),
        nota(i + "m3", (28, 16, 160, 66), ("Taller Andino", "14pt", "#ffffff", "bold"), ("Informe de gestión", "9pt", "#b9c2ee", "normal")),
        caja(pos(10, 100, MENU - 20, 640), {"id": i + "m4", "visualType": "pageNavigator", "drillFilterOtherVisuals": True, "objects": {
            "pages": prop(showHiddenPages=lit("false"), showTooltipPages=lit("false")), "layout": prop(orientation=lit("1D"), cellPadding=lit("6L")),
            "shape": [estado("default", tileShape=txt("rectangleRounded"), rectangleRoundedCurve=lit("12L"))], "outline": prop(show=lit("false")),
            "fill": [{"properties": {"show": lit("true")}}, estado("default", fillColor=col("#121A42"), transparency=lit("0D")), estado("hover", fillColor=col("#26326B"), transparency=lit("0D")), estado("selected", fillColor=col("#2B54F0"), transparency=lit("0D"))],
            "text": [{"properties": {"show": lit("true")}}, estado("default", fontSize=lit("11D"), fontColor=col("#DCE2FF")), estado("hover", fontColor=col("#FFFFFF")), estado("selected", fontSize=lit("11D"), bold=lit("true"), fontColor=col("#FFFFFF"))]}})]
def vestir(h):
    """Corre el contenido a la derecha del menú y lo estira a 16:9."""
    sube, escala = (20, 1.17) if h["name"].startswith("pregunta") else (0, ALTO / 720)
    for v in h["visualContainers"]: v.update(x=v["x"] + MENU - 5, y=round((v["y"] - sube) * escala), height=round(v["height"] * escala))
    h["visualContainers"] = menu(h["name"][:2] + h["name"][-3:]) + h["visualContainers"]
    for z, v in enumerate(h["visualContainers"]):
        v["z"] = z * 100; x = json.loads(v["config"]); x["layouts"] = [{"id": 0, "position": {k: v[k] for k in ("x", "y", "z", "width", "height")}}]; v["config"] = json.dumps(x)
    h.update(width=ANCHO, height=ALTO)
for n_, h_ in enumerate(informe["sections"]): h_["ordinal"] = n_; vestir(h_)
modelo = fabric.resolve_item_id("TALLER_MODELO", "SemanticModel")
pbir = {"version": "1.0", "datasetReference": {"byPath": None, "byConnection": {"connectionString": None, "pbiServiceModelId": None, "pbiModelVirtualServerName": "sobe_wowvirtualserver", "pbiModelDatabaseName": str(modelo), "name": "EntityDataSource", "connectionType": "pbiServiceXmlaStyleLive"}}}
parte = lambda n, d: {"path": n, "payload": base64.b64encode(json.dumps(d).encode()).decode(), "payloadType": "InlineBase64"}
partes = {"definition": {"parts": [parte("definition.pbir", pbir), parte("report.json", informe), parte("StaticResources/SharedResources/BaseThemes/CY24SU10.json", TEMA)]}}
c, ws = fabric.FabricRestClient(), fabric.get_workspace_id()
# 1. Agrega al modelo las medidas de las preguntas. Si ya existían, las reemplaza.
def con_medidas(tmdl):
    tmdl = re.sub(r"\n\tmeasure '(?:(?:Respuesta|Color|Ganador|Valor) \d+|" + "|".join(medidas_historia()) + "|Monto con la meta" + r")' =[^\n]*(?:\n\t\t[^\n]*|\n(?=\n))*", "", tmdl.replace("\r\n", "\n"))
    linea = re.search(r"(?m)^table hecho_ordenes[^\n]*\n(?:\t[^\n:]+: [^\n]*\n)*", tmdl).end()
    return tmdl[:linea] + "".join(f"\n\tmeasure '{k}' = {v}\n" for k, v in {**medidas_nuevas(), **medidas_historia()}.items()) + tmdl[linea:]
ruta = f"/v1/workspaces/{ws}/semanticModels/{modelo}"
d = c.post(ruta + "/getDefinition", lro_wait=True).json()["definition"]
for p_ in d["parts"]:
    if p_["path"].endswith("tables/hecho_ordenes.tmdl"): p_["payload"] = base64.b64encode(con_medidas(base64.b64decode(p_["payload"]).decode("utf-8-sig")).encode()).decode()
r = c.post(ruta + "/updateDefinition", json={"definition": {"parts": [p_ for p_ in d["parts"] if p_["path"] != ".platform"]}}, lro_wait=True)
print("medidas", r.status_code, r.text[:800])
# 2. Crea o actualiza el informe
NOMBRE = globals().get("NOMBRE", "Taller Andino")      # otro nombre crea una copia de prueba
existe = [x["id"] for x in c.get(f"/v1/workspaces/{ws}/reports").json()["value"] if x["displayName"] == NOMBRE]
r = c.post(f"/v1/workspaces/{ws}/reports/{existe[0]}/updateDefinition", json=partes, lro_wait=True) if existe else c.post(f"/v1/workspaces/{ws}/reports", json={"displayName": NOMBRE, **partes}, lro_wait=True)
print("actualizado" if existe else "creado", NOMBRE, r.status_code, r.text[:800])
