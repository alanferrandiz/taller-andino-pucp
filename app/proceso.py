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

# Automatizaciones: evento del proceso -> (canal, asunto, mensaje)
# canal PYTHON: queda PENDIENTE en Azure SQL y lo envía un notebook de Fabric.
# canal LOGIC_APP: la app llama al flujo de Azure en el momento.
CORREOS = {
    "REGISTRO": ("PYTHON", "Bienvenido a Taller Andino", "Hola {cliente}. Ya está registrado como cliente. Le avisaremos por correo cada avance de su auto {placa}."),
    "COTIZADA": ("LOGIC_APP", "Cotización de su servicio", "Hola {cliente}. Generamos la orden {orden} para su auto {placa}, por S/ {total}. Por favor, confirme si desea continuar."),
    "LISTA":    ("LOGIC_APP", "Su auto está listo", "Hola {cliente}. Terminamos los trabajos de su auto {placa}. El total es S/ {total}."),
    "PAGADA":   ("PYTHON", "Comprobante de pago", "Hola {cliente}. Recibimos su pago de S/ {total} por el auto {placa}. Ya puede recogerlo."),
}

META_TICKET = 500  # soles por orden pagada: desde aquí, verde
MINIMO_TICKET = 400  # por debajo, rojo; entre ambos, amarillo


def transicion(estado, accion):
    """Devuelve la flecha del diagrama, o None si el proceso no la permite."""
    return next((t for t in TRANSICIONES.get(estado, []) if t["accion"] == accion), None)
