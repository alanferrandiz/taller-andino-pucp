"""Crea el remitente propio del taller y lo conecta con el flujo de Logic Apps.

Se ejecuta en Azure Cloud Shell, desde la raíz del repositorio:
    python3 app/logic_app/crear_remitente.py
Usa Azure Communication Services: los correos salen de DoNotReply@....azurecomm.net y no de una cuenta personal.
No hay contraseñas ni claves: el flujo se identifica con su identidad administrada. Se puede ejecutar más de una vez.
"""
import json, os, subprocess, tempfile, time

GRUPO, FLUJO, NOMBRE, VERSION = "pucpdemo", "taller-andino-correos", "taller-andino-correo", "2023-04-01"
ROL = "Communication and Email Service Owner"
AQUI = os.path.dirname(os.path.abspath(__file__))


def az(*a):
    r = subprocess.run(["az", *a, "-o", "json"], capture_output=True, text=True)
    if r.returncode: raise SystemExit(r.stderr)
    return json.loads(r.stdout) if r.stdout.strip() else None


def poner(ruta, cuerpo):
    """Crea o actualiza un recurso y espera a que esté listo."""
    url = "https://management.azure.com" + ruta
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f: json.dump(cuerpo, f)
    az("rest", "--method", "put", "--url", url, "--body", "@" + f.name, "--headers", "Content-Type=application/json"); os.remove(f.name)
    for _ in range(60):
        r = az("rest", "--method", "get", "--url", url); e = r["properties"].get("provisioningState", "Succeeded")
        if e == "Succeeded": print("listo:", r["name"]); return r
        if e in ("Failed", "Canceled"): raise SystemExit(f"{r['name']}: {e}")
        time.sleep(5)
    raise SystemExit("Azure tardó demasiado. Vuelva a ejecutar.")


sub = az("account", "show")["id"]; base = f"/subscriptions/{sub}/resourceGroups/{GRUPO}/providers"
az("provider", "register", "--namespace", "Microsoft.Communication", "--wait")

# 1. El servicio de correo y su dominio. Azure administra el dominio: no hay que configurar DNS
correo = f"{base}/Microsoft.Communication/emailServices/{NOMBRE}"
poner(f"{correo}?api-version={VERSION}", {"location": "global", "properties": {"dataLocation": "United States"}})
dominio = poner(f"{correo}/domains/AzureManagedDomain?api-version={VERSION}", {"location": "global", "properties": {"domainManagement": "AzureManaged"}})
remitente = "DoNotReply@" + dominio["properties"]["mailFromSenderDomain"]

# 2. El servicio que recibe las solicitudes de envío
com = poner(f"{base}/Microsoft.Communication/communicationServices/{NOMBRE}-envio?api-version={VERSION}",
            {"location": "global", "properties": {"dataLocation": "United States", "linkedDomains": [dominio["id"]]}})

# 3. El flujo, con su identidad. La URL del disparador no cambia
t = open(os.path.join(AQUI, "flujo.json"), encoding="utf-8").read().replace("@@SERVICIO@@", com["properties"]["hostName"]).replace("@@REMITENTE@@", remitente)
flujo = poner(f"{base}/Microsoft.Logic/workflows/{FLUJO}?api-version=2019-05-01", json.loads(t))

# 4. Permiso para enviar, solo sobre este servicio
quien = flujo["identity"]["principalId"]
for _ in range(12):      # una identidad nueva tarda unos segundos en aparecer en el directorio
    r = subprocess.run(["az", "role", "assignment", "create", "--assignee-object-id", quien, "--assignee-principal-type", "ServicePrincipal", "--role", ROL, "--scope", com["id"], "-o", "none"], capture_output=True, text=True)
    if not r.returncode: break
    time.sleep(10)
else: raise SystemExit(r.stderr)
print("permiso: listo\nremitente:", remitente)
