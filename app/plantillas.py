"""Los cuatro correos del diagrama de proceso.

Funciones puras: reciben los datos de la orden y devuelven (asunto, texto, html).
Las usan la app, para Azure Logic Apps, y el notebook de Fabric.
El HTML usa tablas y estilos en línea porque Outlook no entiende otra cosa.
"""
from html import escape as _e

_F = "font-family:Segoe UI,Arial,sans-serif;"


def _s(v): return f"S/ {float(v or 0):,.2f}"


def _filas(pares):
    return '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:0 0 20px">' + "".join(
        f'<tr><td style="{_F}font-size:15px;color:#59617f;padding:7px 12px 7px 0;width:38%">{_e(a)}</td><td style="{_F}font-size:15px;color:#141b3c;padding:7px 0">{_e(str(b))}</td></tr>' for a, b in pares) + "</table>"


def _servicios(o, rotulo):
    c = f"{_F}font-size:15px;color:#141b3c;padding:10px 0;border-bottom:1px solid #e1e5f2;"
    return ('<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:0 0 20px">' + "".join(
        f'<tr><td style="{c}">{_e(s["nombre"])}</td><td align="right" style="{c}white-space:nowrap">{_s(s["precio"])}</td></tr>' for s in o["servicios"])
        + f'<tr><td style="{_F}font-size:18px;font-weight:bold;color:#121a42;padding:14px 0">{rotulo}</td><td align="right" style="{_F}font-size:18px;font-weight:bold;color:#121a42;padding:14px 0;white-space:nowrap">{_s(o["total"])}</td></tr></table>')


def _p(t): return f'<p style="{_F}font-size:16px;line-height:1.55;color:#141b3c;margin:0 0 18px">{t}</p>'


def _aviso(t, fondo="#fff4d6"):
    return f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:0 0 20px"><tr><td style="background:{fondo};padding:16px 18px;{_F}font-size:16px;line-height:1.5;color:#141b3c">{t}</td></tr></table>'


def _marco(titulo, cuerpo, resumen):
    return f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{_e(titulo)}</title></head><body style="margin:0;background:#f3f5fe">
<div style="display:none;max-height:0;overflow:hidden">{_e(resumen)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f3f5fe"><tr><td align="center" style="padding:28px 12px">
<table role="presentation" width="560" cellpadding="0" cellspacing="0" style="width:100%;max-width:560px;background:#ffffff">
<tr><td style="background:#121a42;padding:20px 30px;{_F}font-size:18px;font-weight:bold;color:#ffb81f">Taller Andino</td></tr>
<tr><td style="padding:30px 30px 12px"><h1 style="{_F}font-size:25px;line-height:1.25;color:#121a42;margin:0 0 18px">{_e(titulo)}</h1>{cuerpo}</td></tr>
<tr><td style="padding:16px 30px 24px;border-top:1px solid #e1e5f2;{_F}font-size:13px;line-height:1.5;color:#59617f">Correo automático de una empresa ficticia, creado para un curso. No necesita responderlo.</td></tr>
</table></td></tr></table></body></html>'''


def _placa(o): return f'<span style="white-space:nowrap">{_e(o["placa"])}</span>'


def _nombre(o): return (o["cliente"].split() or [""])[0]


def bienvenida(o):
    t = "Le damos la bienvenida a Taller Andino"
    m = f"Hola {o['cliente']}. {o['asesor']} hizo su registro como cliente, con su auto {o['placa']}. Le avisaremos por correo cada avance."
    return t, m, _marco(t, _p(f"Hola {_e(_nombre(o))}: {_e(o['asesor'])} completó su registro como cliente del taller.")
        + _filas([("Su asesor", o["asesor"]), ("Su auto", f"{o['marca']} {o['modelo']} {o['anio']}"), ("Placa", o["placa"])])
        + _p("<b>Qué sigue</b><br>1. Recibirá la cotización en otro correo.<br>2. Le avisaremos cuando su auto esté listo.<br>3. Al pagar, recibirá el comprobante."), m)


def cotizacion(o):
    t = f"Cotización de su {o['marca']} {o['modelo']}"
    m = f"Hola {o['cliente']}. La orden {o['orden']} para su auto {o['placa']} suma {_s(o['total'])}. Confirme con {o['asesor']} si desea continuar."
    return t, m, _marco(t, _p(f"Hola {_e(_nombre(o))}: esta es la cotización de la orden {o['orden']}, para el auto de placa {_placa(o)}.")
        + _servicios(o, "Total") + (_filas([("Notas", o["notas"])]) if o.get("notas") else "")
        + _aviso(f"<b>Su decisión:</b> dígale a {_e(o['asesor'])}, en el taller, si aprueba o rechaza la cotización. Empezamos a trabajar cuando usted apruebe."), m)


def auto_listo(o):
    t = "Su auto está listo"
    m = f"Hola {o['cliente']}. Terminamos los trabajos de su auto {o['placa']}. El total por pagar es {_s(o['total'])}."
    return t, m, _marco(t, _p(f"Hola {_e(_nombre(o))}: terminamos los trabajos de su {_e(o['marca'])} {_e(o['modelo'])}, de placa {_placa(o)}.")
        + _servicios(o, "Total por pagar")
        + _aviso(f"<b>Para recogerlo:</b> acérquese al taller y pague la orden {o['orden']}. {_e(o['asesor'])} le entregará el auto.", "#e3f6ef"), m)


def comprobante(o):
    t = "Recibimos su pago"
    m = f"Hola {o['cliente']}. Recibimos su pago de {_s(o['pagado'])} por la orden {o['orden']}, auto {o['placa']}. Ya puede recogerlo."
    return t, m, _marco(t, _p(f"Hola {_e(_nombre(o))}: gracias por su pago. {_e(o['asesor'])} ya puede entregarle el auto.")
        + _filas([("Orden", o["orden"]), ("Auto", f"{o['marca']} {o['modelo']}, {o['placa']}"), ("Fecha de pago", o["fecha_pago"]), ("Medio de pago", o["medio"])])
        + _servicios(o, "Total pagado") + _p('<span style="font-size:14px;color:#59617f">Este correo es una constancia de demostración. No es un comprobante tributario.</span>'), m)


def reporte_gerencia(k):
    """El reporte del indicador. k: ticket, meta, minimo, ordenes, monto, dolares (o None) y asesores [(nombre, órdenes, ticket)]."""
    luz, fondo = ("VERDE", "#d9f5ea") if k["ticket"] >= k["meta"] else ("AMARILLO", "#fff4d6") if k["ticket"] >= k["minimo"] else ("ROJO", "#fde3e7")
    falta = k["meta"] - k["ticket"]; c = f"{_F}font-size:15px;color:#141b3c;padding:10px 0;border-bottom:1px solid #e1e5f2;"
    filas = "".join(f'<tr><td style="{c}">{_e(n)}</td><td align="right" style="{c}">{int(o)} órdenes</td><td align="right" style="{c}">{_s(t)}</td></tr>' for n, o, t in k["asesores"])
    frase = f"Semáforo {luz}. " + (f"Faltan {_s(falta)} por orden para llegar a la meta de {_s(k['meta'])}." if falta > 0 else f"Se cumple la meta de {_s(k['meta'])}.")
    cobro = f"En 30 días se cobró {_s(k['monto'])} en {k['ordenes']} órdenes." + (f" Equivale a US$ {k['dolares']:,.0f}." if k.get("dolares") else "")
    html = _marco(f"Ticket promedio: {_s(k['ticket'])}", _aviso(f"<b>{frase}</b>", fondo) + _p(cobro)
        + f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:0 0 20px">{filas}</table>' + _p("Acción propuesta: ofrecer un servicio adicional en cada ingreso."), frase)
    return f"Ticket promedio: semáforo {luz}", f"{frase} {cobro}", html


POR_EVENTO = {"REGISTRO": bienvenida, "COTIZADA": cotizacion, "LISTA": auto_listo, "PAGADA": comprobante}
