"""Envía los cinco correos, con datos ficticios, por el flujo real de Logic Apps.

Se ejecuta en Azure Cloud Shell, desde la raíz del repositorio:
    python3 herramientas/probar_correos.py su-correo@dominio.com
Para enviar uno solo, agregue su evento: REGISTRO, COTIZADA, LISTA, PAGADA o GERENCIA. El remitente de Azure admite 10 correos por hora.
La URL del flujo se pide a Azure en el momento. No se muestra ni se guarda, porque funciona como una clave.
"""
import json, os, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app"))
import correo, plantillas

GRUPO, FLUJO = "pucpdemo", "taller-andino-correos"


def az(*a): return json.loads(subprocess.check_output(["az", *a, "-o", "json"]))


def url_del_flujo():
    sub = az("account", "show")["id"]
    ruta = f"https://management.azure.com/subscriptions/{sub}/resourceGroups/{GRUPO}/providers/Microsoft.Logic/workflows/{FLUJO}/triggers/La_app_avisa/listCallbackUrl?api-version=2016-06-01"
    return az("rest", "--method", "post", "--url", ruta)["value"]


ORDEN = dict(orden=9999, cliente="Cliente De Prueba", asesor="Asesor de prueba", marca="Toyota", modelo="Yaris", anio=2021, placa="ABC-123",
             servicios=[dict(nombre="Cambio de aceite", precio=180), dict(nombre="Alineamiento", precio=120)], total=300, pagado=300,
             notas="Datos ficticios", fecha_pago="20/12/2026", medio="Yape")
KPI = dict(ticket=450, meta=500, minimo=400, ordenes=20, monto=9000, dolares=None, asesores=[("Asesor A", 12, 475), ("Asesor B", 8, 412.5)])

if __name__ == "__main__":
    para, solo = sys.argv[1], sys.argv[2:3]
    if not correo.valido(para): sys.exit("Escriba un solo correo válido.")
    os.environ["LOGIC_APP_URL"] = url_del_flujo()
    fallas = 0
    for evento, arma in [*plantillas.POR_EVENTO.items(), ("GERENCIA", plantillas.reporte_gerencia)]:
        if solo and evento != solo[0]: continue
        asunto, texto, html = arma(KPI if evento == "GERENCIA" else ORDEN)
        estado, detalle = correo.enviar("LOGIC_APP", para, "[Prueba] " + asunto, texto, html, orden=9999, evento=evento)
        fallas += estado != "ENVIADO"; print(f"{evento:10} {estado:10} {detalle}")
    sys.exit(fallas)
