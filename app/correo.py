"""Las dos automatizaciones de correo.

PYTHON     la app deja el aviso PENDIENTE en Azure SQL. Un notebook de Fabric (Python) lo lee y lo envía.
LOGIC_APP  la app avisa a Azure Logic Apps con un POST, y el flujo envía el correo al momento.

Sin configurar, el correo queda como SIMULADO: se guarda en la base y no sale.
"""
import json, os, re, urllib.error, urllib.request
from html import escape

CANALES = {"PYTHON": "Fabric Notebook", "LOGIC_APP": "Azure Logic Apps"}
_CORREO = re.compile(r"[^@\s,;:<>\"]+@[^@\s,;:<>\"]+\.[^@\s,;:<>\"]+")


def valido(c): return bool(_CORREO.fullmatch(c or "")) and len(c) <= 120


def configurado(canal):
    if canal == "PYTHON": return bool(os.environ.get("AZURE_SQL_CONNECTION_STRING"))   # el notebook lee la misma base
    return bool(os.environ.get("LOGIC_APP_URL"))


def html(asunto, mensaje):
    return (f'<div style="font-family:Segoe UI,Arial,sans-serif;max-width:520px;color:#141b3c"><div style="background:#121a42;color:#ffb81f;padding:16px 22px;'
            f'font-size:18px;font-weight:bold">Taller Andino</div><div style="border:1px solid #e1e5f2;padding:22px"><h2 style="margin:0 0 12px">{escape(asunto)}</h2>'
            f'<p style="line-height:1.5">{escape(mensaje)}</p><p style="color:#59617f;font-size:13px">Correo de demostración. Empresa ficticia.</p></div></div>')


def por_logic_app(para, asunto, mensaje, **extra):
    datos = json.dumps(dict(para=para, asunto=asunto, mensaje=mensaje, html=html(asunto, mensaje), **extra)).encode()
    p = urllib.request.Request(os.environ["LOGIC_APP_URL"], datos, {"Content-Type": "application/json"})
    with urllib.request.urlopen(p, timeout=20): pass


def enviar(canal, para, asunto, mensaje, **extra):
    """Devuelve (estado, detalle). Nunca lanza un error: una falla de correo no debe detener la operación."""
    if para.lower().endswith("@example.com"): return "SIMULADO", "Dirección ficticia"
    if not configurado(canal): return "SIMULADO", f"{CANALES[canal]} no está configurado"
    try:
        if canal == "PYTHON": return "PENDIENTE", "Espera la próxima ejecución del notebook"
        por_logic_app(para, asunto, mensaje, **extra); return "ENVIADO", "Aceptado por el flujo de Logic Apps"
    except urllib.error.HTTPError as e: return "ERROR", f"Logic Apps respondió {e.code}"
    except Exception as e: return "ERROR", type(e).__name__      # sin el texto, que podría incluir la URL secreta
