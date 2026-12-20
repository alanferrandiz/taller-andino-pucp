"""Crea el presupuesto mensual de Taller Andino: 10 dólares para todo lo que usa en Azure.

Se ejecuta en Azure Cloud Shell, desde la raíz del repositorio:
    python3 herramientas/presupuesto.py su-correo@dominio.com
Cubre los grupos pucpdemo (aplicación, correos) y pucp (base de datos Azure SQL).
Azure avisa por correo al 50 % y al 80 % de lo gastado, y cuando el pronóstico del mes pasa de 10 dólares.
Un presupuesto de Azure avisa, pero no apaga nada: el tope real viene de los planes elegidos (ver la documentación).
"""
import datetime, json, subprocess, sys, tempfile

MONTO, GRUPOS, NOMBRE = 10, ["pucpdemo", "pucp"], "taller-andino-10-usd"
correo = sys.argv[1]
sub = json.loads(subprocess.check_output(["az", "account", "show", "-o", "json"]))["id"]
inicio = datetime.date.today().replace(day=1).isoformat()
aviso = lambda tipo, pct: {"enabled": True, "operator": "GreaterThan", "threshold": pct, "thresholdType": tipo, "contactEmails": [correo]}
cuerpo = {"properties": {"category": "Cost", "amount": MONTO, "timeGrain": "Monthly", "timePeriod": {"startDate": inicio, "endDate": "2036-12-01"},
    "filter": {"dimensions": {"name": "ResourceGroupName", "operator": "In", "values": GRUPOS}},
    "notifications": {"real50": aviso("Actual", 50), "real80": aviso("Actual", 80), "pronostico100": aviso("Forecasted", 100)}}}
with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f: json.dump(cuerpo, f)
url = f"https://management.azure.com/subscriptions/{sub}/providers/Microsoft.Consumption/budgets/{NOMBRE}?api-version=2023-05-01"
r = json.loads(subprocess.check_output(["az", "rest", "--method", "put", "--url", url, "--body", "@" + f.name, "-o", "json"]))
print("presupuesto:", r["name"], r["properties"]["amount"], "USD al mes, desde", r["properties"]["timePeriod"]["startDate"][:10])
