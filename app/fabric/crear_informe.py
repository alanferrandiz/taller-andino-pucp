import json, base64, re, sempy.fabric as fabric
H = "hecho_ordenes"
lit = lambda v: {"expr": {"Literal": {"Value": v}}}
txt = lambda v: lit("'" + v + "'")
col = lambda c: {"solid": {"color": txt(c)}}
prop = lambda **k: [{"properties": k}]
ent = lambda q: H if q[0] == "*" else q.split(".")[0]
nom = lambda q: q[1:] if q[0] == "*" else q.split(".")[1]
ref = lambda q: ent(q) + "." + nom(q)
sel = lambda q: {("Measure" if q[0] == "*" else "Column"): {"Expression": {"SourceRef": {"Source": ent(q)}}, "Property": nom(q)}, "Name": ref(q)}
marco = lambda t: {"title": prop(show=lit("true" if t else "false"), text=txt(t), fontSize=lit("13D"), bold=lit("true"), fontColor=col("#121a42")), "background": prop(show=lit("true"), color=col("#FFFFFF"), transparency=lit("0D")), "border": prop(show=lit("true"), color=col("#E1E5F2"), radius=lit("12D"))}
caja = lambda p, c: {**p, "z": 0, "config": json.dumps({"name": c.pop("id"), "layouts": [{"id": 0, "position": {**p, "z": 0}}], "singleVisual": c}), "filters": "[]"}
pos = lambda x, y, w, h: {"x": x, "y": y, "width": w, "height": h}
todos = lambda r: list(dict.fromkeys(q for l in r.values() for q in l))
consulta = lambda r, o: {"Version": 2, "From": [{"Name": e, "Entity": e, "Type": 0} for e in dict.fromkeys(ent(q) for q in todos(r))], "Select": [sel(q) for q in todos(r)], **({"OrderBy": [{"Direction": o[1], "Expression": {k: v for k, v in sel(o[0]).items() if k != "Name"}}]} if o else {})}
vis = lambda i, t, p, titulo, roles, orden=None, **ob: caja(pos(*p), {"id": i, "visualType": t, "projections": {k: [{"queryRef": ref(q), **({"active": True} if q[0] != "*" else {})} for q in l] for k, l in roles.items()}, "prototypeQuery": consulta(roles, orden), "drillFilterOtherVisuals": True, "objects": ob, "vcObjects": marco(titulo)})
nota = lambda i, p, *l: caja(pos(*p), {"id": i, "visualType": "textbox", "drillFilterOtherVisuals": True, "objects": {"general": [{"properties": {"paragraphs": [{"textRuns": [{"value": a, "textStyle": {"fontSize": b, "color": c, "fontWeight": d}}]} for a, b, c, d in l]}}]}, "vcObjects": {"background": prop(show=lit("false"))}})
hoja = lambda i, n, v, f="[]": {"name": i, "displayName": n, "displayOption": 1, "width": 1280, "height": 720, "filters": f, "config": json.dumps({"objects": {"background": prop(color=col("#F3F5FE"), transparency=lit("0D"))}}), "visualContainers": v}
azul = dict(dataPoint=prop(defaultColor=col("#2B54F0"), fill=col("#2B54F0")), labels=prop(show=lit("true"), fontSize=lit("11D")), valueAxis=prop(show=lit("false"), gridlineShow=lit("false"), showAxisTitle=lit("false")), categoryAxis=prop(showAxisTitle=lit("false"), fontSize=lit("11D")))
num = dict(labels=prop(fontSize=lit("26D"), color=col("#121A42"), labelDisplayUnits=lit("1D")), categoryLabels=prop(show=lit("false")))
frase = dict(labels=prop(fontSize=lit("15D"), color=col("#121A42")), categoryLabels=prop(show=lit("false")), wordWrap=prop(show=lit("true")))
T, M, P = "*Ticket promedio", "*Monto pagado", "*Órdenes pagadas"
tit = lambda i, a, b: nota(i, (30, 16, 1220, 92), (a, "26pt", "#121a42", "bold"), (b, "12pt", "#59617f", "normal"))
barra = lambda i, p, t, c, v: vis(i, "clusteredBarChart", p, t, {"Category": [c], "Y": [v]}, (v, 2), **azul)
columna = lambda i, p, t, c, v: vis(i, "clusteredColumnChart", p, t, {"Category": [c], "Y": [v]}, (c, 1), **azul)
dato = lambda i, p, t, v: vis(i, "card", p, t, {"Values": [v]}, **num)
filtro = lambda i, p, t, c: vis(i, "slicer", p, t, {"Values": [c]}, (c, 1), data=prop(mode=txt("Dropdown")), header=prop(show=lit("false")))
reloj = lambda i, p: vis(i, "gauge", p, "Ticket promedio contra la meta de S/ 500", {"Y": [T], "TargetValue": ["*Meta"], "MaxValue": ["*Tope"]}, dataPoint=prop(fill=col("#2B54F0"), target=col("#121A42")))
combo = lambda i, p: columna(i, p, "Ticket promedio por mes (meta: S/ 500)", "dim_fecha.mes", T)
h1 = hoja("p1", "Inicio", [tit("a1", "¿Llega el taller a la meta de ticket promedio?", "Taller Andino. Empresa y datos ficticios. Fuente: data warehouse TALLER_WH."), reloj("a2", (30, 120, 600, 350)), combo("a3", (650, 120, 600, 350))] + [vis(i, "card", (30 + 308 * n, 490, 296, 200), t, {"Values": [m]}, **frase) for n, (i, t, m) in enumerate([("a4", "¿Qué pasa?", "*Qué pasa"), ("a5", "¿Por qué?", "*Por qué"), ("a6", "¿Cuánto cuesta?", "*Cuánto cuesta")])] + [nota("a7", (954, 490, 296, 200), ("¿Qué hacer?", "13pt", "#121a42", "bold"), ("Ofrecer un servicio adicional en cada ingreso y medir el cambio a 30 días.", "15pt", "#121a42", "normal"))])
h2 = hoja("p2", "Indicador", [tit("b1", "Indicador: ticket promedio", "Cuánto paga en promedio un cliente por cada orden atendida."), reloj("b2", (30, 120, 600, 330)), nota("b3", (660, 120, 590, 330), ("Fórmula: monto pagado / órdenes pagadas", "16pt", "#121a42", "bold"), ("Meta: S/ 500 por orden. Frecuencia: mensual.", "14pt", "#121a42", "normal"), ("Verde: S/ 500 o más. Amarillo: de S/ 400 a menos de S/ 500. Rojo: menos de S/ 400.", "14pt", "#121a42", "normal"), ("Nace en el paso «Paga el servicio» del proceso.", "14pt", "#121a42", "normal")), dato("b4", (30, 470, 296, 200), "Ticket promedio", T), dato("b5", (338, 470, 296, 200), "Monto pagado", M), dato("b6", (646, 470, 296, 200), "Órdenes pagadas", P), dato("b7", (954, 470, 296, 200), "Ingreso por alcanzar", "*Ingreso por alcanzar")])
h3 = hoja("p3", "Tablero", [tit("c1", "Tablero general", "Elija un asesor, un mes o una marca de auto. Clic derecho en un asesor: Obtener detalles."), filtro("c2", (30, 115, 390, 84), "Asesor", "dim_asesor.asesor"), filtro("c3", (445, 115, 390, 84), "Mes", "dim_fecha.mes"), filtro("c4", (860, 115, 390, 84), "Marca del auto", "dim_vehiculo.marca"), dato("c5", (30, 212, 296, 120), "Ticket promedio", T), dato("c6", (338, 212, 296, 120), "Monto pagado", M), dato("c7", (646, 212, 296, 120), "Cotizaciones aprobadas", "*% aprobadas"), dato("c8", (954, 212, 296, 120), "Horas del ingreso a la entrega", "*Horas de ciclo"), columna("c9", (30, 345, 600, 350), "Monto pagado por mes", "dim_fecha.mes", M), barra("c10", (650, 345, 295, 350), "Ticket por asesor", "dim_asesor.asesor", T), barra("c11", (955, 345, 295, 350), "Órdenes con adicional", "dim_asesor.asesor", "*% con adicional")])
# ---------- Diez preguntas. Cada página: la pregunta, el gráfico con la respuesta resaltada, la respuesta escrita y su lectura.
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
def medidas_nuevas():
    """Dos medidas por pregunta: la respuesta escrita y el color que resalta la barra ganadora."""
    r = {}
    for n, _, c, m, fmt, frase_, *_ in PREGUNTAS:
        a, resto = frase_.split("{0}"); b, d = resto.split("{1}")
        tabla = f'TOPN(1, FILTER(ADDCOLUMNS(ALL({dax(c)}), "@v", {dax(m)}), NOT ISBLANK([@v]) && NOT ISBLANK({dax(c)})), [@v], DESC)'
        valor = f'SUBSTITUTE(FORMAT(MAXX(t, [@v]), "{"0%" if fmt == "0 %" else fmt.replace("S/ ", "")}"), "%", " %")'
        r[f"Respuesta {n}"] = f'VAR t = {tabla} RETURN "{a}" & MAXX(t, {dax(c)}) & "{b}{"S/ " if fmt[0] == "S" else ""}" & {valor} & "{d}"'
        r[f"Color {n}"] = f'VAR t = MAXX(ALL({dax(c)}), {dax(m)}) RETURN IF({dax(m)} = t, "#FF6A3D", "#B9C3E6")'
    return r
navegar = lambda i: caja(pos(20, 4, 1240, 34), {"id": i, "visualType": "pageNavigator", "drillFilterOtherVisuals": True, "objects": {"pages": prop(showHiddenPages=lit("false"), showTooltipPages=lit("false")), "text": [{"properties": {"fontSize": lit("9D")}, "selector": {"id": "default"}}]}})
volver = lambda i: caja(pos(24, 18, 44, 44), {"id": i, "visualType": "actionButton", "drillFilterOtherVisuals": True, "objects": {"icon": [{"properties": {"shapeType": txt("back")}, "selector": {"id": "default"}}]}, "vcObjects": {"visualLink": prop(show=lit("true"), type=txt("Back")), "background": prop(show=lit("false"))}})
def pagina_pregunta(n, pregunta, c, m, fmt, frase_, vinculo, decision, limite):
    color = [{"properties": {"fill": {"solid": {"color": {"expr": {"Measure": {"Expression": {"SourceRef": {"Entity": H}}, "Property": f"Color {n}"}}}}}}, "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}}]
    tiempo = ent(c) == "dim_fecha"; q = f"q{n}"
    graf = vis(q + "g", "clusteredColumnChart" if tiempo else "clusteredBarChart", (30, 190, 780, 500), pregunta, {"Category": [c], "Y": [m]}, (c, 1) if tiempo else (m, 2), **{**azul, "dataPoint": color})
    corte = ("Asesor", "dim_asesor.asesor") if tiempo or c == H + ".medio_pago" else ("Mes", "dim_fecha.mes")
    lectura = nota(q + "l", (830, 290, 420, 400), ("Vínculo con el indicador", "13pt", "#121a42", "bold"), (vinculo, "12pt", "#141b3c", "normal"), ("Decisión sugerida", "13pt", "#121a42", "bold"), (decision, "12pt", "#141b3c", "normal"), ("Límite del análisis", "13pt", "#121a42", "bold"), (limite, "12pt", "#141b3c", "normal"), ("Ver el detalle", "13pt", "#121a42", "bold"), ("Clic derecho en una barra, Obtener detalles, y elija la página.", "12pt", "#141b3c", "normal"))
    return hoja(f"pregunta{n}", f"P{n}", [navegar(q + "n"), nota(q + "t", (30, 44, 1220, 56), (f"{n}. {pregunta}", "24pt", "#121a42", "bold")), vis(q + "r", "card", (30, 104, 1220, 76), "Respuesta", {"Values": [f"*Respuesta {n}"]}, **frase), filtro(q + "f", (830, 190, 420, 84), *corte), graf, lectura])
# Una página de detalle por campo. Se llega con clic derecho desde cualquier gráfico que use ese campo.
CAMPOS = [("asesor", "Detalle por asesor", "dim_asesor.asesor"), ("servicio", "Detalle por servicio", "dim_servicio.servicio"), ("marca", "Detalle por marca", "dim_vehiculo.marca"), ("modelo", "Detalle por modelo", "dim_vehiculo.modelo"), ("mes", "Detalle por mes", "dim_fecha.mes"), ("dia", "Detalle por día", "dim_fecha.dia_semana"), ("medio", "Detalle por medio de pago", H + ".medio_pago")]
def pagina_detalle(clave, titulo, c):
    q = "d" + clave; serv = clave == "servicio"
    cols = [H + ".orden_id" if not serv else "hecho_servicios.orden_id", "dim_fecha.mes", "dim_vehiculo.cliente", "dim_vehiculo.placa", "dim_vehiculo.modelo", "dim_asesor.asesor"] + (["*Ingreso por servicio"] if serv else [H + ".estado", M, "*Horas de ciclo"])
    f = json.dumps([{"name": "F" + clave, "expression": {"Column": {"Expression": {"SourceRef": {"Entity": ent(c)}}, "Property": nom(c)}}, "type": "Categorical", "howCreated": 5}])
    tarjetas = [("Total", "*Ingreso por servicio")] if serv else [("Órdenes pagadas", P), ("Monto pagado", M), ("Ticket promedio", T)]
    h = hoja("detalle_" + clave, titulo, [volver(q + "v"), nota(q + "t", (80, 14, 640, 60), (titulo, "24pt", "#121a42", "bold")), vis(q + "s", "card", (730, 10, 520, 66), "Elegido", {"Values": [c]}, **frase)] + [dato(q + str(x), (30 + 410 * x, 86, 396, 110), a, b) for x, (a, b) in enumerate(tarjetas)] + [vis(q + "x", "tableEx", (30, 206, 1220, 494), "Órdenes que forman el número", {"Values": cols}, (cols[0], 2))], f)
    x = json.loads(h["config"]); x["visibility"] = 1; h["config"] = json.dumps(x); return h
preguntas, detalles = [pagina_pregunta(*p) for p in PREGUNTAS], [pagina_detalle(*c) for c in CAMPOS]
TEMA = {"name": "CY24SU10", "dataColors": ["#2B54F0", "#FF6A3D", "#12A37F", "#FFB81F", "#8D6BF0", "#F0526A", "#59617F", "#7FA0FF"], "foreground": "#141B3C", "background": "#FFFFFF", "tableAccent": "#2B54F0", "textClasses": {"label": {"fontFace": "Segoe UI", "fontSize": 10, "color": "#141B3C"}, "callout": {"fontFace": "Segoe UI Semibold", "fontSize": 26, "color": "#121A42"}, "title": {"fontFace": "Segoe UI Semibold", "fontSize": 12, "color": "#121A42"}}, "visualStyles": {"*": {"*": {}}}}
informe = {"config": json.dumps({"version": "5.59", "themeCollection": {"baseTheme": {"name": "CY24SU10", "version": "5.61", "type": 2}}, "activeSectionIndex": 0, "defaultDrillFilterOtherVisuals": True, "linguisticSchemaSyncVersion": 0, "settings": {"useNewFilterPaneExperience": True, "allowChangeFilterTypes": True, "useStylableVisualContainerHeader": True, "queryLimitOption": 6, "exportDataMode": 1, "useDefaultAggregateDisplayName": True}, "objects": {"section": prop(verticalAlignment=txt("Top")), "outspacePane": prop(expanded=lit("false"))}}), "layoutOptimization": 0, "resourcePackages": [{"resourcePackage": {"disabled": False, "items": [{"name": "CY24SU10", "path": "BaseThemes/CY24SU10.json", "type": 202}], "name": "SharedResources", "type": 2}}], "sections": [h1, h2, h3] + preguntas + detalles}
informe["pods"] = [{"name": "Pod" + k, "boundSection": "detalle_" + k, "parameters": json.dumps([{"name": "Par" + k, "boundFilter": "F" + k}]), "type": 1, "config": json.dumps({"acceptsFilterContext": 0})} for k, _, _ in CAMPOS]
for n_, h_ in enumerate(informe["sections"]): h_["ordinal"] = n_
modelo = fabric.resolve_item_id("TALLER_MODELO", "SemanticModel")
pbir = {"version": "1.0", "datasetReference": {"byPath": None, "byConnection": {"connectionString": None, "pbiServiceModelId": None, "pbiModelVirtualServerName": "sobe_wowvirtualserver", "pbiModelDatabaseName": str(modelo), "name": "EntityDataSource", "connectionType": "pbiServiceXmlaStyleLive"}}}
parte = lambda n, d: {"path": n, "payload": base64.b64encode(json.dumps(d).encode()).decode(), "payloadType": "InlineBase64"}
partes = {"definition": {"parts": [parte("definition.pbir", pbir), parte("report.json", informe), parte("StaticResources/SharedResources/BaseThemes/CY24SU10.json", TEMA)]}}
c, ws = fabric.FabricRestClient(), fabric.get_workspace_id()
# 1. Agrega al modelo las medidas de las preguntas. Si ya existían, las reemplaza.
def con_medidas(tmdl):
    tmdl = re.sub(r"\n\tmeasure '(?:Respuesta|Color) \d+' =[^\n]*(?:\n\t\t[^\n]*|\n(?=\n))*", "", tmdl.replace("\r\n", "\n"))
    linea = re.search(r"(?m)^table hecho_ordenes[^\n]*\n(?:\t[^\n:]+: [^\n]*\n)*", tmdl).end()
    return tmdl[:linea] + "".join(f"\n\tmeasure '{k}' = {v}\n" for k, v in medidas_nuevas().items()) + tmdl[linea:]
ruta = f"/v1/workspaces/{ws}/semanticModels/{modelo}"
d = c.post(ruta + "/getDefinition", lro_wait=True).json()["definition"]
for p_ in d["parts"]:
    if p_["path"].endswith("tables/hecho_ordenes.tmdl"): p_["payload"] = base64.b64encode(con_medidas(base64.b64decode(p_["payload"]).decode("utf-8-sig")).encode()).decode()
r = c.post(ruta + "/updateDefinition", json={"definition": {"parts": [p_ for p_ in d["parts"] if p_["path"] != ".platform"]}}, lro_wait=True)
print("medidas", r.status_code)
# 2. Crea o actualiza el informe
existe = [x["id"] for x in c.get(f"/v1/workspaces/{ws}/reports").json()["value"] if x["displayName"] == "Taller Andino"]
r = c.post(f"/v1/workspaces/{ws}/reports/{existe[0]}/updateDefinition", json=partes) if existe else c.post(f"/v1/workspaces/{ws}/reports", json={"displayName": "Taller Andino", **partes})
print("actualizado" if existe else "creado", r.status_code, r.text[:600])
