"""Escribe las páginas Fabric, Correos automáticos y Scripts SQL en dos lugares:
el portafolio (docs/) y la aplicación (app/templates/). El código que muestran se copia de los archivos reales.
Uso, desde la raíz del repositorio:  python herramientas/documentar.py
"""
import ast, json, pathlib, re, shutil, sys, types
from html import escape as e
R = pathlib.Path(__file__).resolve().parent.parent
leer = lambda p: (R / p).read_text(encoding="utf-8-sig")
IMG = "@@IMG@@"      # cada destino pone su carpeta
GIT = "https://github.com/alanferrandiz/taller-andino-pucp/blob/main/"

# ---------- Piezas
def md(t): return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", re.sub(r"`(.+?)`", r"<code>\1</code>", re.sub(r"\[(.+?)\]\((.+?)\)", r'<a href="\2">\1</a>', t)))
def p(*t): return "".join(f"<p>{md(x)}</p>" for x in t)
def h(t, i=""): return f'<h3{f" id={chr(34)}{i}{chr(34)}" if i else ""}>{md(t)}</h3>'
def ol(*t): return "<ol>" + "".join(f"<li>{md(x)}</li>" for x in t) + "</ol>"
def ul(*t): return "<ul>" + "".join(f"<li>{md(x)}</li>" for x in t) + "</ul>"
def tb(cab, filas): return '<div class="t"><table class="pt"><thead><tr>' + "".join(f"<th>{md(c)}</th>" for c in cab) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{md(str(c))}</td>" for c in f) + "</tr>" for f in filas) + "</tbody></table></div>"
def cod(t): return f"<pre><code>{e(t.strip())}</code></pre>"
def plegado(titulo, t): return f'<details class="cod"><summary>{md(titulo)}</summary>{cod(t)}</details>'
def fig(n, alt, pie, ancho=""): return f'<figure><a href="{IMG}{n}.png"><img src="{IMG}{n}.png" alt="{e(alt)}" loading="lazy"{f" style={chr(34)}max-width:{ancho}{chr(34)}" if ancho else ""}></a><figcaption>{md(pie)}</figcaption></figure>'
def aviso(t): return f'<p class="ojo">{md(t)}</p>'
def funcion(archivo, nombre):
    s = leer(archivo); n = next(x for x in ast.parse(s).body if isinstance(x, ast.FunctionDef) and x.name == nombre); return "\n".join(s.splitlines()[n.lineno - 1:n.end_lineno])

# ---------- Medidas: las del informe se leen de crear_informe.py; las base, del modelo en Fabric
def medidas_del_informe():
    s = leer("app/fabric/crear_informe.py").split("modelo = fabric.resolve_item_id")[0]
    f = types.ModuleType("sempy.fabric"); m = types.ModuleType("sempy"); m.fabric = f; sys.modules.update({"sempy": m, "sempy.fabric": f})
    g = {}; exec(s, g); return g["medidas_nuevas"](), g["medidas_historia"](), g["PREGUNTAS"]
NUEVAS, HISTORIA, PREGUNTAS = medidas_del_informe()
BASE = [("Órdenes", "COUNTROWS(hecho_ordenes)", "Cuántas órdenes hay, en cualquier estado"),
 ("Órdenes pagadas", "SUM(hecho_ordenes[pagada])", "Cuántas se cobraron"),
 ("Monto pagado", "SUM(hecho_ordenes[monto_pagado])", "Cuánto se cobró"),
 ("Ticket promedio", "DIVIDE([Monto pagado], [Órdenes pagadas])", "Indicador principal"),
 ("Meta", "500", "Meta del ticket, en soles"),
 ("Tope", "700", "Final de la escala del velocímetro"),
 ("% con adicional", "DIVIDE(CALCULATE([Órdenes pagadas], hecho_ordenes[con_adicional] = 1), [Órdenes pagadas])", "Parte de las órdenes pagadas con un servicio adicional"),
 ("% aprobadas", "DIVIDE(SUM(hecho_ordenes[aprobada]), SUM(hecho_ordenes[respondida]))", "Cotizaciones aceptadas entre las respondidas"),
 ("Horas de ciclo", "AVERAGE(hecho_ordenes[horas_ciclo])", "Horas entre el ingreso y la entrega"),
 ("Ingreso por servicio", "SUM(hecho_servicios[ingreso])", "Cuánto aporta cada servicio pagado"),
 ("Ingreso por alcanzar", "MAX(0, ([Meta] - [Ticket promedio]) * [Órdenes pagadas])", "Lo que se dejó de cobrar por no llegar a la meta")]
USO = {"Último pago": "Fecha del último pago cargado", "Color del semáforo": "Pinta el velocímetro de verde, amarillo o rojo", "Ticket con adicional": "Ticket de las órdenes con un adicional", "Ticket sin adicional": "Ticket de las órdenes sin adicional",
 "Definición del indicador": "Página Indicador", "Fórmula del indicador": "Página Indicador", "Unidad del indicador": "Página Indicador", "Impacto del indicador": "Página Indicador: cuánto vale cada sol",
 "Estrategia del caso": "Página Caso de negocio", "Objetivo del caso": "Página Caso de negocio", "Beneficio del caso": "Página Caso de negocio: costo y beneficio",
 "Historia qué pasa": "Página Reporte, paso 1", "Historia por qué importa": "Página Reporte, paso 2", "Historia qué hacer": "Página Reporte, paso 3"}

# ---------- Página 1: Fabric
ESTRELLA = leer("app/fabric/estrella_TALLER_WH.sql")
DIMS, HECHOS = [("CREATE PROCEDURE" + x).split("\nGO")[0] for x in ESTRELLA.split("CREATE PROCEDURE")[1:]]
fabric = [
("workspace", "Qué hay en Fabric", p("Todo vive en un workspace de Microsoft Fabric. Los datos entran por un dataflow, se ordenan en un data warehouse y salen por un modelo semántico y un informe de Power BI.")
 + fig("workspace", "Lista de objetos de Taller Andino en el workspace de Fabric", "Los objetos del proyecto en el workspace `PUCP_2026_GRUPO_02`.")
 + tb(["Objeto", "Tipo", "Qué hace", "Cómo se ejecuta"], [
  ["`DF_TALLER`", "Dataflow Gen2", "Copia ocho tablas de Azure SQL al warehouse", "Cada día, desde el pipeline"],
  ["`TALLER_WH`", "Warehouse", "Guarda las tablas copiadas y el modelo estrella", "Siempre disponible"],
  ["`sp_cargar_dimensiones`, `sp_cargar_hechos`", "Procedimientos SQL", "Arman las dimensiones y los hechos", "Cada día, después del dataflow"],
  ["`TALLER_MODELO`", "Modelo semántico", "Relaciones y medidas que usa el informe", "Lee el warehouse en modo Direct Lake"],
  ["`Taller Andino`", "Informe de Power BI", "15 páginas visibles y 7 de detalle", "Público, e incrustado en la aplicación"],
  ["`NB_TALLER_CORREOS`", "Notebook de Python", "Envía correos y el reporte a la gerencia", "A mano, o programado"],
  ["`NB_TALLER_INFORME`", "Notebook de PySpark", "Crea el informe y sus medidas con código", "Cuando cambia el diseño"],
  ["`PL_REFRESH_TABLAS`", "Pipeline", "Ejecuta el dataflow y los dos procedimientos, en orden", "Cada día, a las 4:00 a. m. (hora de Lima)"]])
 + h("El camino del dato") + ol("La aplicación guarda cada paso en Azure SQL, en el esquema `taller`.", "`DF_TALLER` copia ocho tablas a `TALLER_WH`.", "`sp_cargar_dimensiones` y luego `sp_cargar_hechos` arman la estrella.", "`TALLER_MODELO` lee la estrella y calcula las medidas.", "El informe muestra los resultados.")),
("dataflow", "Dataflow DF_TALLER", p("Es la etapa de extracción y carga. Se hizo con Power Query, sin código.")
 + fig("dataflow", "Dataflow DF_TALLER en Power Query con ocho consultas", "Ocho consultas, una por tabla. A la derecha se ven los pasos y el destino, que es el warehouse.")
 + tb(["Dato", "Valor"], [["Tipo", "Dataflow Gen2"], ["Origen", "Azure SQL Database, base `pucp`, esquema `taller`"], ["Destino", "`TALLER_WH`, esquema `dbo`"], ["Modo de escritura", "Replace: cada carga reemplaza las tablas completas"], ["Última ejecución", "20 de diciembre de 2026, correcta, en poco más de un minuto"], ["Horario", "Lo ejecuta el pipeline `PL_REFRESH_TABLAS`, cada día"]])
 + h("Las ocho consultas") + tb(["Consulta", "Tabla de origen", "Una fila por"], [["`taller clientes`", "`taller.clientes`", "Cliente"], ["`taller vehiculos`", "`taller.vehiculos`", "Auto"], ["`taller asesores`", "`taller.asesores`", "Asesor"], ["`taller servicios`", "`taller.servicios`", "Servicio del catálogo"], ["`taller ordenes`", "`taller.ordenes`", "Orden"], ["`taller orden_detalle`", "`taller.orden_detalle`", "Servicio de una orden"], ["`taller pagos`", "`taller.pagos`", "Pago"], ["`taller orden_eventos`", "`taller.orden_eventos`", "Cambio de estado"]])
 + p("Las ocho siguen el mismo patrón. Solo cambia el nombre de la tabla:") + cod('let\n  Source     = Sql.Database("SU_SERVIDOR.database.windows.net", "pucp"),\n  Navigation = Source{[Schema = "taller", Item = "servicios"]}[Data]\nin\n  Navigation')
 + p("No se copian `notificaciones` ni `usuarios`: no hacen falta para los indicadores, y `usuarios` guarda correos de personas.")
 + h("Cómo crearlo desde cero") + ol("En el workspace, elija **New item** y luego **Dataflow Gen2**.", "Elija **Get data**, **Azure SQL database**, y escriba el servidor y la base.", "Marque las ocho tablas del esquema `taller`.", "En cada consulta, elija el destino: **Warehouse**, `TALLER_WH`, esquema `dbo`.", "En el destino, elija el método **Replace**.", "Pulse **Save and run** y espere a que el estado sea correcto.")
 + aviso("**Por qué Replace y no Append.** Append agrega filas. Si una orden cambia de estado entre dos cargas, quedarían dos versiones de la misma orden y el total subiría. Replace borra la copia anterior y escribe la nueva.")),
("pipeline", "Pipeline PL_REFRESH_TABLAS", p("Un pipeline ejecuta varias tareas en orden y en un horario. Este trae los datos nuevos cada día a las 4:00 a. m. (hora de Lima), sin que nadie intervenga. Tarda cerca de un minuto y medio.")
 + fig("pipeline", "Pipeline PL_REFRESH_TABLAS con tres actividades correctas", "Ejecución del 20 de diciembre de 2026: las tres actividades terminaron bien.")
 + h("Cómo crearlo") + ol("Compruebe que el dataflow esté en modo **Replace**.", "Cree un pipeline y agregue la actividad **Dataflow**. Elija `DF_TALLER`.", "Agregue **Stored procedure** y elija `dbo.sp_cargar_dimensiones`.", "Agregue otra **Stored procedure** con `dbo.sp_cargar_hechos`.", "Una las tres con la flecha verde, **On success**: cada una empieza si la anterior terminó bien.", "Pulse **Validate**, **Save** y **Run**. Compare los totales con los de Azure SQL.", "Pulse **Schedule** y elija la frecuencia diaria.") + p(f"También se puede hacer con código: [automatizar_carga.py]({GIT}app/fabric/automatizar_carga.py) cambia el dataflow y arma el pipeline desde un notebook.")
 + tb(["Orden", "Actividad", "Por qué va ahí"], [["1", "Dataflow `DF_TALLER`", "Trae los datos nuevos"], ["2", "`sp_cargar_dimensiones`", "Los hechos necesitan `dim_servicio` para saber qué es adicional"], ["3", "`sp_cargar_hechos`", "Usa las tablas copiadas y las dimensiones"]])),
("warehouse", "Data warehouse TALLER_WH", p("Es una base analítica, separada de la base de la operación. Así, las consultas del informe no frenan el trabajo del taller. Tiene 14 tablas y dos procedimientos en el esquema `dbo`.")
 + fig("tabla", "Tabla hecho_ordenes en el warehouse, con filas, columnas y tamaño", "`hecho_ordenes`: 318 filas y 13 columnas. A la izquierda se ve el resto de las tablas.")
 + tb(["Tabla", "Capa", "Una fila por", "Filas"], [["`taller …` (ocho tablas)", "Copia del origen", "Igual que en Azure SQL", "Las mismas que en Azure SQL"], ["`dim_fecha`", "Dimensión", "Día", "400"], ["`dim_asesor`", "Dimensión", "Asesor", "5"], ["`dim_servicio`", "Dimensión", "Servicio", "10"], ["`dim_vehiculo`", "Dimensión", "Auto y su dueño", "130"], ["`hecho_ordenes`", "Hechos", "Orden", "318"], ["`hecho_servicios`", "Hechos", "Servicio de una orden", "533"]])
 + p("Las filas se contaron el 20 de diciembre de 2026. Las tablas no declaran claves primarias ni foráneas: las relaciones están en el modelo semántico.")
 + fig("datos", "Vista previa de los datos de hecho_ordenes", "Los datos de `hecho_ordenes`. Una orden sin pago tiene `medio_pago` y `monto_pagado` vacíos.")),
("tablas-wh", "Columnas de la estrella", "".join(h(f"`{t}`") + p(q) + tb(["Columna", "Tipo", "Qué guarda"], c) for t, q, c in [
 ("hecho_ordenes", "Centro del análisis. Aquí nacen el ticket, la aprobación y las horas de ciclo.", [["`orden_id`", "int", "Número de la orden"], ["`vehiculo_id`", "int", "Auto. Se une a `dim_vehiculo`"], ["`asesor_id`", "int", "Asesor. Se une a `dim_asesor`"], ["`fecha`", "date", "Fecha del pago. Si no hay pago, la del ingreso"], ["`estado`", "varchar", "Estado de la orden"], ["`medio_pago`", "varchar", "Yape, tarjeta u otro. Vacío si no pagó"], ["`monto_cotizado`", "decimal(38,6)", "Suma de los servicios cotizados"], ["`monto_pagado`", "decimal(38,6)", "Lo que pagó el cliente"], ["`pagada`", "int", "1 si tiene pago; 0 si no"], ["`respondida`", "int", "1 si el cliente ya contestó la cotización"], ["`aprobada`", "int", "1 si la aceptó"], ["`con_adicional`", "int", "1 si lleva al menos un servicio adicional"], ["`horas_ciclo`", "decimal(10,2)", "Horas entre el ingreso y la entrega"]]),
 ("hecho_servicios", "Permite saber qué servicio genera ingreso.", [["`orden_id`", "int", "Orden a la que pertenece"], ["`servicio_id`", "int", "Servicio. Se une a `dim_servicio`"], ["`vehiculo_id`, `asesor_id`", "int", "Se toman de `hecho_ordenes`"], ["`fecha`", "date", "La misma fecha de la orden"], ["`ingreso`", "decimal(38,6)", "Precio del servicio. Cero si la orden no está pagada"]]),
 ("dim_fecha", "Calendario de 400 días desde el 1 de junio de 2026.", [["`fecha`", "date", "El día"], ["`anio`, `trimestre`", "int", "Año y trimestre"], ["`mes`", "varchar", "Año y mes, como 2026-12"], ["`dia_semana`", "varchar", "De 1 Lun a 7 Dom. El número mantiene el orden"]]),
 ("dim_asesor", "Quién atendió.", [["`asesor_id`", "int", "Número del asesor"], ["`asesor`", "varchar", "Nombre"]]),
 ("dim_servicio", "Qué se vendió.", [["`servicio_id`", "int", "Número del servicio"], ["`servicio`", "varchar", "Nombre"], ["`precio_lista`", "decimal(38,6)", "Precio del catálogo"], ["`tipo`", "varchar", "Principal o Adicional"]]),
 ("dim_vehiculo", "Qué auto se atendió y de quién es.", [["`vehiculo_id`", "int", "Número del auto"], ["`placa`, `marca`, `modelo`", "varchar", "Datos del auto"], ["`anio_auto`", "int", "Año de fabricación"], ["`cliente`", "varchar", "Nombre del dueño"]])])),
("procedimientos", "Procedimientos de carga", p("Los dos borran y crean de nuevo sus tablas en cada ejecución. Deben correr en este orden:") + cod("EXEC dbo.sp_cargar_dimensiones;\nEXEC dbo.sp_cargar_hechos;")
 + fig("procedimientos", "Los dos procedimientos almacenados en el explorador del warehouse", "Los procedimientos en el explorador de `TALLER_WH`.")
 + h("`sp_cargar_dimensiones`") + ol("Crea `dim_asesor` sin repetidos.", "Crea `dim_servicio` y traduce `es_adicional` a Principal o Adicional.", "Crea `dim_vehiculo`, uniendo cada auto con su cliente.", "Crea `dim_fecha`. Usa los números de `orden_eventos` como contador para generar los días.") + plegado("Ver el código de `sp_cargar_dimensiones`", DIMS)
 + h("`sp_cargar_hechos`") + ol("Toma cada orden y le agrega su pago, si existe.", "Suma los servicios para obtener el monto cotizado.", "Marca con 1 o 0 si fue pagada, respondida, aprobada y si tuvo un adicional.", "Calcula las horas entre el ingreso y la entrega.", "Crea `hecho_servicios` con el ingreso de cada servicio.") + plegado("Ver el código de `sp_cargar_hechos`", HECHOS)
 + h("Cómo comprobar la carga") + p("Estos valores deben coincidir con los de Azure SQL. En la aplicación están en **Modelo de datos**.") + cod("SELECT COUNT(*) AS ordenes, SUM(pagada) AS pagadas, SUM(monto_pagado) AS monto\nFROM dbo.hecho_ordenes;")),
("modelo-semantico", "Modelo semántico TALLER_MODELO", p("Une las tablas y guarda las fórmulas. Usa Direct Lake: lee el warehouse directamente, sin copiar los datos a Power BI.")
 + fig("modelo", "Diagrama del modelo semántico con seis tablas y siete relaciones", "Seis tablas y siete relaciones. El 1 está en la dimensión y el asterisco, en los hechos.")
 + tb(["Relación", "Desde (muchos)", "Hacia (uno)"], [["orden_fecha", "`hecho_ordenes.fecha`", "`dim_fecha.fecha`"], ["orden_asesor", "`hecho_ordenes.asesor_id`", "`dim_asesor.asesor_id`"], ["orden_vehiculo", "`hecho_ordenes.vehiculo_id`", "`dim_vehiculo.vehiculo_id`"], ["servicio_fecha", "`hecho_servicios.fecha`", "`dim_fecha.fecha`"], ["servicio_asesor", "`hecho_servicios.asesor_id`", "`dim_asesor.asesor_id`"], ["servicio_vehiculo", "`hecho_servicios.vehiculo_id`", "`dim_vehiculo.vehiculo_id`"], ["servicio_tipo", "`hecho_servicios.servicio_id`", "`dim_servicio.servicio_id`"]])
 + p("`dim_servicio` solo filtra `hecho_servicios`. Por eso el ingreso por servicio usa su propia medida.")),
("medidas-dax", "Medidas DAX", p("El modelo tiene 68 medidas, todas en la tabla `hecho_ordenes`. Se dividen en tres grupos: 14 base, 40 de las preguntas y 14 de los textos del informe.")
 + fig("medidas", "La medida Ticket promedio y su fórmula en Fabric", "La medida Ticket promedio, con su fórmula arriba y la lista de medidas a la derecha.")
 + h("Medidas base") + tb(["Medida", "Fórmula", "Para qué sirve"], [[f"**{a}**", f"`{b}`", c] for a, b, c in BASE])
 + p("Las otras tres base, **Qué pasa**, **Por qué** y **Cuánto cuesta**, son frases de la primera versión del informe. El diseño actual usa las del grupo Historia.")
 + h("Medidas de las diez preguntas") + p("Cada pregunta tiene cuatro medidas. Así, la respuesta escrita y la barra naranja cambian solas con los filtros.")
 + tb(["Medida", "Qué devuelve"], [["**Respuesta 1 a 10**", "La frase completa que responde la pregunta"], ["**Ganador 1 a 10**", "El nombre que destaca"], ["**Valor 1 a 10**", "El número que logró"], ["**Color 1 a 10**", "Naranja para la barra ganadora y gris para las demás"]])
 + p(f"Ejemplo con la pregunta 1: {PREGUNTAS[0][1]}") + cod("\n\n".join(f"{k} 1 =\n" + NUEVAS[f"{k} 1"].replace(" RETURN ", "\nRETURN ") for k in ("Respuesta", "Ganador", "Valor", "Color")))
 + plegado("Ver las 40 medidas de las preguntas", "\n\n".join(f"{k} =\n{v}" for k, v in NUEVAS.items()))
 + h("Medidas de los textos y el semáforo") + tb(["Medida", "Dónde se usa"], [[f"**{k}**", USO[k]] for k in HISTORIA]) + plegado("Ver las 14 fórmulas", "\n\n".join(f"{k} =\n{v}" for k, v in HISTORIA.items()))),
("notebooks", "Notebooks", h("`NB_TALLER_INFORME`") + p(f"Crea el informe con código. Lee [crear_informe.py]({GIT}app/fabric/crear_informe.py) del repositorio y hace tres pasos:") + ol("Lee la definición de `TALLER_MODELO` y agrega las medidas de las preguntas y de los textos.", "Arma las 22 páginas: posiciones, colores, menú, botones y filtros.", "Actualiza el informe `Taller Andino`. El enlace público no cambia.")
 + fig("notebook-informe", "Notebook NB_TALLER_INFORME con sus celdas", "El notebook descarga el código del repositorio y lo ejecuta.")
 + p("Para repetirlo, ejecute esta celda en un notebook de PySpark del mismo workspace:") + cod("import urllib.request\nexec(urllib.request.urlopen('https://raw.githubusercontent.com/alanferrandiz/taller-andino-pucp/main/app/fabric/crear_informe.py').read().decode())")
 + h("`NB_TALLER_CORREOS`") + p("Envía las bienvenidas, los comprobantes y el reporte a la gerencia. Está explicado paso a paso en [Correos automáticos](@@CORREOS@@#notebook).")
 + fig("notebook-correos", "Notebook NB_TALLER_CORREOS con motor Python 3.11", "Usa el motor **Python 3.11**. Con PySpark, la consulta al warehouse no funciona.")),
("informe", "Informe de Power BI", p("Tiene 15 páginas visibles, con un menú a la izquierda, y siete de detalle. Todas las páginas visibles llevan al detalle de las órdenes.")
 + tb(["Página", "Qué contiene"], [["**Inicio**", "El velocímetro, el ticket por mes y una guía de las demás páginas"], ["**Caso de negocio**", "Objetivo, estrategia, costo y beneficio"], ["**Indicador**", "Definición, fórmula, unidad, frecuencia, impacto económico y rangos"], ["**Dashboard**", "Filtros por asesor, mes y marca, indicadores y tres gráficos"], ["**Reporte**", "La historia en tres pasos: qué pasa, por qué importa y qué hacer"]] + [[f"**Pregunta {x[0]}**", x[1]] for x in PREGUNTAS] + [["**Siete de detalle**", "Las órdenes de un asesor, servicio, marca, modelo, mes, día o medio de pago"]])
 + h("Cómo ver el detalle") + ol("Haga clic en una barra.", "Pulse **Ver detalle de la barra**. El botón se activa al elegirla.", "Revise las órdenes y vuelva con la flecha.")),
("limites", "Límites y mantenimiento", ul("La carga es manual. Los datos del informe son los de la última carga, no los del momento.", "El dataflow agrega filas. Antes de automatizarlo, cambie a **Replace**.", "El calendario termina 400 días después del 1 de junio de 2026. Para ampliarlo, cambie el número en `sp_cargar_dimensiones`.", "La capacidad de Fabric es de prueba. Cuando venza, hará falta otra capacidad para seguir usando el warehouse, los notebooks y el informe."))]

# ---------- Página 2: correos
sys.path.insert(0, str(R / "app")); import proceso
A = {a["evento"]: a for a in proceso.AUTOMATIZACIONES}
def correo_(n, ev, img, pantalla, archivo_fn, datos, pasos, textos, prueba, codigo, canal):
    a = A[ev]
    return (f"correo-{n}", f"{n}. {a['nombre']}", p(a["beneficio"]) + tb(["Dato", "Detalle"], [["Evento", f"`{ev}`"], ["Qué lo dispara", a["dispara"]], ["Pantalla", pantalla], ["Función de la app", archivo_fn], ["Herramienta", a["herramienta"]], ["Cuándo sale", a["cuando"]], ["Destinatario", a["para"]], ["Datos que usa", datos], ["Asunto", textos]])
      + h("Paso a paso") + ol(*pasos) + h("Reglas del negocio") + ul(*a["reglas"]) + fig(img, f"Correo de ejemplo: {a['nombre']}", "Así lo recibe el destinatario.", "620px") + h("Cómo probarlo") + p(prueba) + plegado(f"Ver la plantilla en `plantillas.py`", funcion("app/plantillas.py", codigo)))
FLUJO = json.loads(leer("app/logic_app/flujo.json"))["properties"]["definition"]
NB = ["".join(c["source"]) for c in json.loads(leer("app/fabric/NB_TALLER_CORREOS.ipynb"))["cells"] if c["cell_type"] == "code"]
cola = ["La app guarda el aviso en `taller.notificaciones` con canal `PYTHON` y estado `PENDIENTE`.", "El aviso se guarda en la misma transacción que la orden: se guardan los dos o ninguno.", "Al ejecutarse, el notebook busca los avisos pendientes.", "Lee en Azure SQL la orden, el cliente, el auto, los servicios y el pago.", "Arma el correo con la plantilla y lo entrega al flujo de Logic Apps.", "Cambia el estado a `ENVIADO`, `SIMULADO` o `ERROR`."]
directo = ["La app guarda el aviso en `taller.notificaciones` con canal `LOGIC_APP`.", "Confirma la transacción. La orden ya está segura.", "Arma el correo con la plantilla.", "Envía los datos en JSON a la URL del flujo, con un POST.", "El flujo los recibe y envía el correo con Outlook.", "La app anota el resultado: `ENVIADO`, `SIMULADO` o `ERROR`."]
correos = [
("vista", "Cómo funcionan los correos", p("Cinco notificaciones salen solas: cuatro para el cliente y una para la gerencia. Cada una nace en un paso del proceso. Nadie tiene que escribirlas.")
 + tb(["N.º", "Correo", "Evento", "Herramienta", "Sale"], [[str(i), f"[{A[k]['nombre']}](#correo-{i})", f"`{k}`", A[k]["herramienta"], s] for i, (k, s) in enumerate([("REGISTRO", "Al ejecutar el notebook"), ("COTIZADA", "Al momento"), ("LISTA", "Al momento"), ("PAGADA", "Al ejecutar el notebook"), ("GERENCIA", "Al ejecutar el notebook")], 1)])
 + h("Por qué hay dos herramientas") + ul("**Logic Apps** envía lo urgente. El cliente espera la cotización o quiere recoger su auto.", "**El notebook** envía lo que puede esperar, y además calcula el reporte con los datos del warehouse.", "El notebook también entrega por Logic Apps, porque ahí está conectada la cuenta de correo.")
 + h("Los estados de un correo") + tb(["Estado", "Qué significa", "Qué hacer"], [["`PENDIENTE`", "Espera la próxima ejecución del notebook", "Ejecutar el notebook"], ["`ENVIADO`", "El flujo aceptó el correo", "Nada. El flujo confirma que lo recibió, no que el cliente lo leyó"], ["`SIMULADO`", "La dirección termina en example.com, o falta configurar", "Normal en los datos de muestra"], ["`ERROR`", "El flujo no respondió o rechazó los datos", "Reenviar desde **Automatizaciones**"]])
 + p("Una falla de correo nunca detiene una orden: el estado cambia, pero el proceso sigue.")),
correo_(1, "REGISTRO", "correo-bienvenida", "Nueva orden", "`crear()` llama a `avisar(oid, \"REGISTRO\")` si es la primera orden del cliente", "Cliente, asesor, auto y placa", cola, "Le damos la bienvenida a Taller Andino", "Registre una orden con un documento nuevo y un correo suyo. El aviso aparece en **Automatizaciones** como pendiente. Ejecute el notebook para enviarlo.", "bienvenida", "PYTHON"),
correo_(2, "COTIZADA", "correo-cotizacion", "Nueva orden, y Detalle de la orden al cambiar un servicio", "`llegar_a()` al crear; `agregar_linea()` y `quitar_linea()` al corregir", "Cliente, auto, servicios con su precio, total y notas", directo, "Cotización de su, seguido de la marca y el modelo", "Registre una orden con su correo. Debe llegar al momento. Luego agregue un servicio: llegará la cotización corregida.", "cotizacion", "LOGIC_APP"),
correo_(3, "LISTA", "correo-auto-listo", "Detalle de la orden, botón **Trabajos terminados**", "`avanzar()` llama a `llegar_a(i, \"LISTA\")`", "Cliente, auto, servicios y total por pagar", directo, "Su auto está listo", "Apruebe una orden y pulse **Trabajos terminados**.", "auto_listo", "LOGIC_APP"),
correo_(4, "PAGADA", "correo-comprobante", "Detalle de la orden, botón **Registrar pago**", "`avanzar()` guarda el pago y llama a `llegar_a(i, \"PAGADA\")`", "Cliente, auto, servicios, monto, medio y fecha de pago", cola, "Recibimos su pago", "Registre el pago de una orden lista y ejecute el notebook.", "comprobante", "PYTHON"),
correo_(5, "GERENCIA", "correo-gerencia", "Ninguna. No depende de una orden", "Sección 3 del notebook", "Órdenes, monto y ticket por asesor, desde `TALLER_WH`", ["El notebook suma lo cobrado en los últimos 30 días, por asesor, en el warehouse.", "Calcula el ticket promedio.", "Asigna el semáforo según la meta de S/ 500 y el mínimo de S/ 400.", "Convierte el total a dólares con el tipo de cambio público.", "Arma el reporte y lo entrega por Logic Apps al correo de la gerencia."], "Ticket promedio: semáforo, seguido del color", "Ejecute el notebook completo y escriba su correo cuando lo pida.", "reporte_gerencia", "PYTHON"),
("logic-apps", "El flujo de Logic Apps, por dentro", p("El flujo `taller-andino-correos` tiene dos piezas. Sirve para los cinco correos, porque el contenido llega ya armado.")
 + tb(["Pieza", "Nombre", "Qué hace"], [["Disparador", "`La_app_avisa`", "Espera un POST con los datos en JSON"], ["Acción", "`Enviar_correo`", "Envía el correo con la conexión de Outlook"]])
 + fig("logic-app", "Diseñador de Logic Apps con el disparador La app avisa y la acción Enviar correo", "El flujo en el diseñador. A la derecha, los tres datos que usa el correo: `para`, `asunto` y `html`.")
 + h("Los datos que recibe") + tb(["Campo", "Tipo", "Obligatorio", "Uso"], [["`para`", "texto", "Sí", "Dirección del destinatario"], ["`asunto`", "texto", "Sí", "Asunto"], ["`html`", "texto", "Sí", "Cuerpo con diseño"], ["`mensaje`", "texto", "No", "La versión en texto simple"], ["`orden`", "número", "No", "Número de orden, para rastrear"], ["`evento`", "texto", "No", "Paso del proceso que lo originó"]])
 + cod('{\n  "para": "cliente@correo.com",\n  "asunto": "Su auto está listo",\n  "mensaje": "Hola. Terminamos los trabajos de su auto.",\n  "html": "<h1>Su auto está listo</h1>",\n  "orden": 318,\n  "evento": "LISTA"\n}')
 + h("Lo que hace la acción") + cod(json.dumps({"method": FLUJO["actions"]["Enviar_correo"]["inputs"]["method"], "path": FLUJO["actions"]["Enviar_correo"]["inputs"]["path"], "body": FLUJO["actions"]["Enviar_correo"]["inputs"]["body"]}, indent=2, ensure_ascii=False))
 + h("Cómo crearlo en el portal de Azure") + ol("Cree una **Logic App** de tipo Consumption.", "En el diseñador, elija el disparador **When a HTTP request is received**.", f"Pegue el esquema de [esquema_del_disparador.json]({GIT}app/logic_app/esquema_del_disparador.json).", "Agregue la acción **Outlook.com, Send an email (V2)** e inicie sesión con la cuenta que enviará.", "En To, Subject y Body, elija `para`, `asunto` y `html`.", "Guarde y copie la URL del disparador.", "En la aplicación de Azure, póngala en la variable `LOGIC_APP_URL` y reinicie.")
 + aviso("La URL funciona como una clave: quien la tenga puede enviar correos con su cuenta. No la suba a GitHub ni la muestre en clase.")
 + h("Cómo probar el flujo") + p(f"[probar_correos.py]({GIT}herramientas/probar_correos.py) envía los cinco correos, con datos ficticios, a una dirección suya. Ejecútelo en Azure Cloud Shell, desde la raíz del repositorio:") + cod("python3 herramientas/probar_correos.py su-correo@dominio.com")
 + fig("logic-app-pruebas", "Historial de ejecuciones del flujo, con cinco ejecuciones correctas", "Prueba del 20 de diciembre de 2026: una ejecución por correo, las cinco correctas. Se ve en **Run history**.")
 + aviso("En la aplicación publicada, la variable `LOGIC_APP_URL` no está configurada. Por eso los correos que nacen de una orden quedan como `SIMULADO` y no salen.")
 + h("Cómo la llama la aplicación") + cod(funcion("app/correo.py", "por_logic_app") + "\n\n\n" + funcion("app/correo.py", "enviar")) + plegado("Ver el flujo completo, `flujo.json`", leer("app/logic_app/flujo.json"))),
("notebook", "El notebook de Python, por dentro", p("`NB_TALLER_CORREOS` corre en Fabric con el motor Python 3.11.") + fig("notebook-correos", "Notebook NB_TALLER_CORREOS en Fabric", "Las primeras celdas: la explicación, la configuración y la función que envía. Se ocultó el nombre del servidor.")
 + h("Paso 0. Configuración") + p("Pide la contraseña de Azure SQL, la URL de Logic Apps y el correo de la gerencia. No las guarda.") + cod(NB[0])
 + h("Función que entrega un correo") + p("Igual que la aplicación: si la dirección es de ejemplo, no envía nada.") + cod(NB[1])
 + h("Paso 1. Enviar los pendientes") + p("Lee hasta 50 avisos por ejecución. El cambio de estado se guarda uno por uno: si algo falla a la mitad, los ya enviados no se repiten.") + cod(NB[3])
 + h("Paso 2. Traer el tipo de cambio") + p("Es un dato externo y gratuito. Si el servicio no responde, el reporte sale sin dólares.") + cod(NB[4])
 + h("Paso 3. Calcular el indicador y enviar el reporte") + cod(NB[5])
 + h("Cómo ejecutarlo") + ol("Abra `NB_TALLER_CORREOS` en el workspace.", "Confirme que arriba diga **Python**, no PySpark.", "Pulse **Run all** y responda las tres preguntas.", "Revise el resultado de cada celda: muestra el número de aviso y su estado.")
 + p("Para programarlo sin nadie delante, guarde las claves en Azure Key Vault y reemplace `getpass` por `notebookutils.credentials.getSecret`.")),
("conectar", "Cómo se conecta con el proceso", p("El vínculo entre cada paso y su correo está en un solo lugar, `proceso.py`:") + cod("CORREOS = {\n" + "\n".join(f'    "{k}": {v!r},' for k, v in proceso.CORREOS.items()) + "\n}")
 + p("Cuando una orden cambia de estado, la aplicación anota el paso y prepara su correo:") + cod(funcion("app/app.py", "avisar") + "\n\n\n" + funcion("app/app.py", "llegar_a"))
 + h("Cómo agregar un correo nuevo") + ol("Escriba su plantilla en `plantillas.py` y agréguela a `POR_EVENTO`.", "Agregue el evento en `CORREOS`, con su canal.", "Describa la automatización en `AUTOMATIZACIONES`.", "Si usa el canal `PYTHON`, copie la plantilla también al notebook."))]

# ---------- Página 3: scripts SQL
S = leer("app/sql/00_taller_completo.sql")
def ddl(t): return re.search(rf"CREATE TABLE taller\.{t} \(.*?\n\);", S, re.S).group(0)
def carga(t):
    b = S[S.index(f"SET IDENTITY_INSERT taller.{t} ON"):S.index(f"SET IDENTITY_INSERT taller.{t} OFF")]
    return len(re.findall(r"(?m)^\(\d+,", b)), b.count("INSERT INTO"), b
TABLAS = [("clientes", "Maestra", "Cliente", "`documento` no se repite"), ("vehiculos", "Maestra", "Auto", "`placa` no se repite y el año va de 1980 a 2100"), ("asesores", "Maestra", "Asesor", "Ninguna adicional"), ("servicios", "Maestra", "Servicio del catálogo", "El precio es mayor que cero"), ("ordenes", "Transacción", "Orden", "Solo acepta seis estados"), ("orden_detalle", "Transacción", "Servicio de una orden", "Un servicio no se repite en la misma orden"), ("pagos", "Transacción", "Pago", "Una orden tiene un solo pago"), ("orden_eventos", "Transacción", "Cambio de estado", "Guarda quién y cuándo"), ("notificaciones", "Transacción", "Correo", "Solo acepta dos canales y cuatro estados")]
total = sum(carga(t[0])[0] for t in TABLAS)
def muestra(t, n=3):
    L = carga(t)[2].splitlines(); f = [x for x in L if re.match(r"\(\d+,", x)][:n]; i = next(x for x in L if x.startswith("INSERT"))
    return f"SET IDENTITY_INSERT taller.{t} ON;\n{i}\n" + "\n".join(f).rstrip(",") + ";\n-- sigue hasta completar las filas\n" + f"SET IDENTITY_INSERT taller.{t} OFF;"
sql = [
("archivos", "Los scripts y su orden", p("Los scripts están en la carpeta [app/sql]" + f"({GIT.replace('/blob/', '/tree/')}app/sql). Para crear todo desde cero bastan tres: 00, 05 y 03.")
 + tb(["Orden", "Archivo", "Qué hace", "Cuándo usarlo"], [["1", f"[00_taller_completo.sql]({GIT}app/sql/00_taller_completo.sql)", "Crea el esquema, nueve tablas y los datos", "Instalación desde cero"], ["2", f"[05_usuarios_azure.sql]({GIT}app/sql/05_usuarios_azure.sql)", "Crea `taller.usuarios`", "Siempre, después del 00"], ["3", f"[03_usuario_de_la_app.sql]({GIT}app/sql/03_usuario_de_la_app.sql)", "Crea el usuario `taller_app` y sus permisos", "Siempre, después del 05"], ["Opcional", f"[01_tablas_azure_sql.sql]({GIT}app/sql/01_tablas_azure_sql.sql)", "Crea solo las tablas, sin esquema ni datos", "Para empezar con una base vacía"], ["Opcional", f"[04_usuarios.sql]({GIT}app/sql/04_usuarios.sql)", "Crea `usuarios` sin esquema", "Junto con el 01"], ["Opcional", f"[02_kpi_ticket_promedio.sql]({GIT}app/sql/02_kpi_ticket_promedio.sql)", "Calcula el ticket promedio por mes", "Para validar el indicador"], ["En Fabric", f"[estrella_TALLER_WH.sql]({GIT}app/fabric/estrella_TALLER_WH.sql)", "Crea los dos procedimientos del warehouse", "En `TALLER_WH`, no en Azure SQL"]])
 + h("Cómo ejecutarlos") + ol("Abra su base en el portal de Azure y entre a **Query editor**. También sirve SQL Server Management Studio.", "Pegue el contenido de `00_taller_completo.sql` y ejecútelo una sola vez.", "Ejecute `05_usuarios_azure.sql`.", "En `03_usuario_de_la_app.sql`, cambie `CAMBIAR_ESTA_CLAVE` por una contraseña propia. Ejecútelo, pero no guarde el archivo con esa contraseña.", "Use ese usuario en la cadena de conexión de la aplicación.")),
("esquema", "Crear el esquema", p("Un esquema agrupa las tablas de un proyecto. Así, Taller Andino comparte la base con otros grupos sin tocar sus tablas.") + cod(S[S.index("SET NOCOUNT"):S.index("-- Maestras")])
 + tb(["Línea", "Para qué sirve"], [["`SET NOCOUNT ON`", "No muestra un mensaje por cada inserción"], ["`SET XACT_ABORT ON`", "Si algo falla, deshace todo"], ["`IF SCHEMA_ID … THROW`", "Si el esquema ya existe, se detiene. Nunca pisa datos"], ["`BEGIN TRANSACTION`", "Todo se guarda junto, al llegar a `COMMIT`"], ["`EXEC('CREATE SCHEMA …')`", "`CREATE SCHEMA` debe ir solo en su lote; `EXEC` lo permite"]])),
("tablas", "Crear las tablas", p("Son nueve. Primero van las maestras, porque las transacciones apuntan a ellas.") + tb(["Tabla", "Tipo", "Una fila por", "Regla propia"], [[f"`{a}`", b, c, d] for a, b, c, d in TABLAS])
 + p("Todas usan `id INT IDENTITY(1,1) PRIMARY KEY`: SQL Server asigna el número. Las columnas con `REFERENCES` son claves foráneas.") + h("Tablas maestras") + "".join(h(f"`taller.{t[0]}`") + cod(ddl(t[0])) for t in TABLAS[:4]) + h("Tablas de transacciones") + "".join(h(f"`taller.{t[0]}`") + cod(ddl(t[0])) for t in TABLAS[4:]) + h("`taller.usuarios`") + p("Está en otro archivo porque se agregó con el ingreso de Microsoft. No guarda contraseñas.") + cod(leer("app/sql/05_usuarios_azure.sql"))),
("datos", "Insertar los datos", p(f"El mismo script `00_taller_completo.sql` inserta {total:,} filas. Todas son ficticias: los correos terminan en example.com, así que nunca se envían.")
 + tb(["Orden", "Tabla", "Filas", "Instrucciones INSERT"], [[str(i), f"`{t[0]}`", f"{carga(t[0])[0]:,}", str(carga(t[0])[1])] for i, t in enumerate(TABLAS, 1)])
 + p("Las tablas grandes usan varios `INSERT` porque SQL Server acepta hasta 1,000 filas en cada uno. El script usa bloques de 500.")
 + h("Cómo es cada carga") + ol("`SET IDENTITY_INSERT … ON` permite escribir el `id` a mano. Así las relaciones quedan intactas.", "`INSERT INTO … VALUES` agrega las filas.", "`SET IDENTITY_INSERT … OFF` devuelve la numeración automática. Solo una tabla puede tenerlo activo.")
 + p("Ejemplo con los servicios:") + cod(muestra("servicios")) + p("Ejemplo con las órdenes:") + cod(muestra("ordenes")) + p("Ejemplo con los pagos:") + cod(muestra("pagos"))
 + h("El cierre") + cod(S[S.rindex("COMMIT;"):]) + p("`COMMIT` guarda todo. Después se cuentan las órdenes y los pagos, para confirmar.")
 + h("Insertar una orden a mano") + p("La aplicación hace esto por usted. Sirve para entender el orden de las inserciones:")
 + cod("BEGIN TRANSACTION;\nDECLARE @cliente INT, @auto INT, @orden INT;\n\nINSERT INTO taller.clientes (documento, nombre, correo, telefono, creado)\nVALUES ('70000001', N'Cliente de prueba', 'prueba@example.com', '999000111', SYSDATETIME());\nSET @cliente = SCOPE_IDENTITY();\n\nINSERT INTO taller.vehiculos (cliente_id, placa, marca, modelo, anio)\nVALUES (@cliente, 'TST-001', N'Toyota', N'Yaris', 2022);\nSET @auto = SCOPE_IDENTITY();\n\nINSERT INTO taller.ordenes (vehiculo_id, asesor_id, estado, ingreso)\nVALUES (@auto, 1, 'COTIZADA', SYSDATETIME());\nSET @orden = SCOPE_IDENTITY();\n\nINSERT INTO taller.orden_detalle (orden_id, servicio_id, precio)\nSELECT @orden, id, precio FROM taller.servicios WHERE id IN (1, 7);\n\nINSERT INTO taller.orden_eventos (orden_id, estado, quien, fecha)\nVALUES (@orden, 'COTIZADA', N'Prueba', SYSDATETIME());\n\nROLLBACK;   -- deshace la prueba; use COMMIT para guardarla")),
("permisos", "Dar permisos a la aplicación", p("La aplicación no usa la cuenta de administrador. Tiene un usuario que solo puede leer y escribir en el esquema `taller`. No puede crear ni borrar tablas, ni ver los datos de otros grupos.") + cod(leer("app/sql/03_usuario_de_la_app.sql"))),
("validar", "Validar los datos", p("Cuántas filas tiene cada tabla:") + cod("SELECT t.name AS tabla, SUM(p.rows) AS filas\nFROM sys.tables t JOIN sys.partitions p ON p.object_id = t.object_id AND p.index_id IN (0, 1)\nWHERE SCHEMA_NAME(t.schema_id) = 'taller'\nGROUP BY t.name ORDER BY t.name;")
 + p("Órdenes pagadas cuyo pago no coincide con sus servicios. Debe salir vacío:") + cod("SELECT p.orden_id, p.monto, SUM(d.precio) AS servicios\nFROM taller.pagos p JOIN taller.orden_detalle d ON d.orden_id = p.orden_id\nGROUP BY p.orden_id, p.monto\nHAVING p.monto <> SUM(d.precio);")
 + p("El ticket promedio por mes, del archivo 02:") + cod(leer("app/sql/02_kpi_ticket_promedio.sql"))),
("warehouse-sql", "Los scripts del warehouse", p("En Fabric hay otros dos: los procedimientos que arman la estrella. Su código está explicado en [Fabric](@@FABRIC@@#procedimientos)."))]

PAGINAS = [("fabric", "doc_fabric", "Microsoft Fabric, objeto por objeto", "Dataflow, pipeline, data warehouse, tablas, procedimientos, modelo semántico, medidas, notebooks e informe.", fabric),
           ("correos", "doc_correos", "Correos automáticos, uno por uno", "Qué dispara cada notificación, qué datos usa, por dónde sale y cómo probarla. Incluye Logic Apps y el notebook de Python.", correos),
           ("scripts-sql", "doc_sql", "Scripts SQL para crear y llenar la base", "El esquema, las tablas, los datos, los permisos y las consultas para validar.", sql)]
def enlaces(t, web):
    for k, a, b in [("@@FABRIC@@", "fabric.html", "/documentacion/fabric"), ("@@CORREOS@@", "correos.html", "/documentacion/correos")]: t = t.replace(k, a if web else b)
    return t
def portafolio():
    plantilla = leer("docs/tecnica.html"); estilo = plantilla[plantilla.index("<style>"):plantilla.index("</style>")] + "\n.cod{margin:14px 0}.cod summary{cursor:pointer;color:#1f41c8;font-weight:650}.ojo{background:#fff3d4;border-radius:12px;padding:14px 18px}pre{max-height:620px;overflow:auto}</style>"
    marca = re.search(r'<div class="marca">.*?</div>', plantilla, re.S).group(0)
    otros = [("index.html", "Portafolio"), ("pantallas.html", "Guía de pantallas"), ("documentacion.html", "Documentación"), ("fabric.html", "Fabric"), ("correos.html", "Correos automáticos"), ("scripts-sql.html", "Scripts SQL"), ("tecnica.html", "Guía técnica")]
    for archivo, _, titulo, resumen, secciones in PAGINAS:
        nav = "".join(f'<a href="#{i}">{md(t)}</a>' for i, t, _ in secciones); cuerpo = "".join(f'<section id="{i}"><h2>{md(t)}</h2>{c}</section>' for i, t, c in secciones)
        links = " &nbsp; ".join(f'<a href="{a}">{t}</a>' for a, t in otros if a != archivo + ".html")
        s = f'<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{titulo}. Taller Andino</title><meta name="description" content="{e(resumen)}">{estilo}</head><body><header class="hero">{marca}<h1>{titulo}</h1><p>{resumen}</p><p style="margin:0;font-size:17px">{links}</p></header><div class="cuerpo"><nav aria-label="Secciones"><details class="ir"><summary>Ir a una sección</summary><div>{nav}</div></details></nav><main>{cuerpo}</main></div><footer>Taller Andino es una empresa ficticia. Proyecto de muestra para el curso de la PUCP.</footer></body></html>\n'
        s = re.sub(IMG + r"(correo-[\w-]+)", r"img/\1", s).replace(IMG, "img/fabric/"); (R / f"docs/{archivo}.html").write_text(enlaces(s, True), encoding="utf-8")
def aplicacion():
    (R / "app/static/fabric").mkdir(exist_ok=True)
    for f in [*(R / "docs/img/fabric").glob("*.png"), *(R / "docs/img").glob("correo-*.png")]: shutil.copy(f, R / "app/static/fabric" / f.name)
    for archivo, plantilla, titulo, resumen, secciones in PAGINAS:
        nav = "".join(f'<a href="#{i}">{md(t)}</a>' for i, t, _ in secciones); cuerpo = "".join(f'<section class="panel" id="{i}"><h2>{md(t)}</h2>{c}</section>' for i, t, c in secciones)
        s = f"{{% extends 'base.html' %}}{{% block t %}}{titulo}{{% endblock %}}{{% block c %}}{{% raw %}}<div class=\"doc\"><h1>{titulo}</h1><p class=\"sub\">{resumen}</p><div class=\"tabs\">{nav}</div>{cuerpo}</div>{{% endraw %}}{{% endblock %}}\n"
        (R / f"app/templates/{plantilla}.html").write_text(enlaces(s.replace(IMG, "/static/fabric/"), False), encoding="utf-8")
if __name__ == "__main__": portafolio(); aplicacion(); print("listo:", ", ".join(x[0] for x in PAGINAS), f"{total:,} filas en el script")
