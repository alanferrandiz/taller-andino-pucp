"""El diagrama de proceso, escrito como datos.

La app no decide nada por su cuenta: las pantallas, los botones y las
validaciones salen de este archivo. Si cambia el proceso, se cambia aquí.
"""

ESTADOS = {
    "COTIZADA":  "Cotizada, espera al cliente",
    "EN_TALLER": "En taller",
    "LISTA":     "Lista para pago",
    "PAGADA":    "Pagada, por entregar",
    "ENTREGADA": "Entregada",
    "RECHAZADA": "Rechazada por el cliente",
}

# Camino principal, en orden (para la barra de avance)
CAMINO = ["COTIZADA", "EN_TALLER", "LISTA", "PAGADA", "ENTREGADA"]

# Cada flecha del diagrama: estado actual -> acciones permitidas
TRANSICIONES = {
    "COTIZADA": [
        {"accion": "aprobar", "texto": "El cliente aprueba", "quien": "Cliente", "destino": "EN_TALLER"},
        {"accion": "rechazar", "texto": "El cliente rechaza", "quien": "Cliente", "destino": "RECHAZADA"},
    ],
    "EN_TALLER": [
        {"accion": "terminar", "texto": "Trabajos terminados", "quien": "Taller", "destino": "LISTA"},
    ],
    "LISTA": [
        {"accion": "pagar", "texto": "Registrar pago", "quien": "Cliente", "destino": "PAGADA"},
    ],
    "PAGADA": [
        {"accion": "entregar", "texto": "Entregar el auto", "quien": "Asesor", "destino": "ENTREGADA"},
    ],
    "ENTREGADA": [],
    "RECHAZADA": [],
}

# Automatizaciones: evento del proceso -> (canal, nombre). El texto está en plantillas.py
# canal PYTHON: queda PENDIENTE en Azure SQL y lo envía un notebook de Fabric.
# canal LOGIC_APP: la app llama al flujo de Azure en el momento.
CORREOS = {
    "REGISTRO": ("PYTHON", "Bienvenida"),
    "COTIZADA": ("LOGIC_APP", "Cotización"),
    "LISTA":    ("LOGIC_APP", "Auto listo"),
    "PAGADA":   ("PYTHON", "Comprobante"),
}

META_TICKET = 500  # soles por orden pagada: desde aquí, verde
MINIMO_TICKET = 400  # por debajo, rojo; entre ambos, amarillo


# Los indicadores del proceso. Cambie aquí sus metas: el semáforo, la ficha y el dashboard se ajustan solos.
# meta: desde aquí, verde. limite: desde aquí hasta la meta, amarillo. mejor: si conviene que suba o que baje.
INDICADORES = {
    "ticket": dict(nombre="Ticket promedio", corto="Ticket promedio", unidad="soles", meta=META_TICKET, limite=MINIMO_TICKET, tope=700, mejor="sube",
        mide="Cuánto paga en promedio un cliente por cada orden atendida.", arriba="Monto pagado", abajo="Órdenes pagadas",
        paso="Paga el servicio", tabla="pagos", responsable="Jefe de taller",
        accion="Ofrecer al menos un servicio adicional en cada ingreso."),
    "adicional": dict(nombre="Órdenes con servicio adicional", corto="Con servicio adicional", unidad="%", meta=60, limite=40, tope=100, mejor="sube",
        mide="Qué parte de las órdenes pagadas incluye un servicio además del principal.", arriba="Órdenes pagadas con adicional", abajo="Órdenes pagadas",
        paso="Registrar requerimiento", tabla="orden_detalle", responsable="Cada asesor",
        accion="Compartir la forma de ofrecer del asesor con mejor resultado."),
    "aprobacion": dict(nombre="Cotizaciones aprobadas", corto="Cotizaciones aprobadas", unidad="%", meta=90, limite=80, tope=100, mejor="sube",
        mide="Qué parte de las cotizaciones respondidas acepta el cliente.", arriba="Cotizaciones aprobadas", abajo="Cotizaciones con respuesta",
        paso="¿Aprueba la cotización?", tabla="orden_eventos", responsable="Cada asesor",
        accion="Llamar dentro de 24 horas a quien rechazó y anotar el motivo."),
    "ciclo": dict(nombre="Horas de ciclo", corto="Ingreso a entrega", unidad="horas", meta=24, limite=36, tope=48, mejor="baja",
        mide="Cuántas horas pasan desde que el auto ingresa hasta que se entrega.", arriba="Suma de horas entre ingreso y entrega", abajo="Órdenes entregadas",
        paso="Entregar el auto", tabla="ordenes", responsable="Jefe de taller",
        accion="Revisar cada mañana los autos que llevan más de un día en el taller."),
}


def semaforo(clave, valor):
    """verde, amarillo o rojo. Sin datos, gris."""
    i = INDICADORES[clave]
    if valor is None: return "gris"
    if i["mejor"] == "sube": return "verde" if valor >= i["meta"] else "amarillo" if valor >= i["limite"] else "rojo"
    return "verde" if valor <= i["meta"] else "amarillo" if valor <= i["limite"] else "rojo"


# Qué hace cada automatización y con qué herramienta. La pantalla Automatizaciones se arma con estos datos.
AUTOMATIZACIONES = [
    dict(evento="REGISTRO", nombre="Bienvenida", herramienta="Notebook de Fabric", hecha="Python. Lee Azure SQL y entrega por Logic Apps.",
         dispara="El asesor registra la primera orden de un cliente.", cuando="En la próxima ejecución del notebook. No es urgente.",
         reglas=["Solo se envía una vez: en la primera orden del cliente.", "Toma el nombre, el auto y el asesor de la orden.", "Explica qué sigue: cotización, aprobación y entrega."],
         para="Cliente", beneficio="El cliente sabe quién lo atiende y qué esperar."),
    dict(evento="COTIZADA", nombre="Cotización", herramienta="Azure Logic Apps", hecha="Flujo visual: recibe los datos por HTTP y los envía con Azure Communication Services.",
         dispara="El asesor registra el requerimiento, o agrega o quita un servicio.", cuando="Al momento. El cliente debe decidir.",
         reglas=["Lista cada servicio con su precio y suma el total.", "Si cambia un servicio, se envía la cotización corregida.", "La orden queda en espera: no pasa al taller hasta que el asesor registre la aprobación."],
         para="Cliente", beneficio="Nadie repara un auto sin un precio aceptado."),
    dict(evento="LISTA", nombre="Auto listo", herramienta="Azure Logic Apps", hecha="El mismo flujo, con otro mensaje.",
         dispara="El taller marca la reparación como terminada.", cuando="Al momento. Cada hora de espera ocupa espacio.",
         reglas=["Solo sale si la cotización fue aprobada.", "Indica cuánto falta pagar y cómo recoger el auto.", "No permite la entrega: antes debe registrarse el pago."],
         para="Cliente", beneficio="El auto se recoge antes y bajan las horas de ciclo."),
    dict(evento="PAGADA", nombre="Comprobante", herramienta="Notebook de Fabric", hecha="Python. Lee Azure SQL y entrega por Logic Apps.",
         dispara="El asesor registra el pago.", cuando="En la próxima ejecución del notebook.",
         reglas=["Cada orden tiene un solo pago, así que tiene un solo comprobante.", "Muestra el monto, la fecha, el medio de pago y los servicios.", "Este pago alimenta el ticket promedio."],
         para="Cliente", beneficio="El cliente tiene constancia de lo que pagó."),
    dict(evento="GERENCIA", nombre="Reporte del indicador", herramienta="Notebook de Fabric", hecha="Python. Consulta el data warehouse y un tipo de cambio público.",
         dispara="Se ejecuta el notebook. Se puede programar cada mañana.", cuando="Con la frecuencia que elija la gerencia.",
         reglas=["Calcula el ticket promedio de los últimos 30 días.", "Asigna el color: verde desde S/ 500, amarillo desde S/ 400, rojo por debajo.", "Si el tipo de cambio no responde, el reporte sale igual, sin dólares."],
         para="Gerencia", beneficio="La gerencia se entera del desvío sin abrir el tablero."),
    dict(evento=None, nombre="Carga al data warehouse", herramienta="Dataflow de Fabric", hecha="Power Query, sin código, más dos procedimientos SQL.",
         dispara="Un pipeline ejecuta el dataflow DF_TALLER y luego los procedimientos.", cuando="Cada día, a las 4:00 a. m. (hora de Lima).",
         reglas=["Copia ocho tablas de Azure SQL sin frenar la operación.", "Quita duplicados: si se cargan dos veces los mismos datos, los totales no cambian.", "Arma las tablas de hechos y dimensiones que lee Power BI."],
         para="Power BI", beneficio="El informe muestra los mismos totales que la operación."),
]


def transicion(estado, accion):
    """Devuelve la flecha del diagrama, o None si el proceso no la permite."""
    return next((t for t in TRANSICIONES.get(estado, []) if t["accion"] == accion), None)
