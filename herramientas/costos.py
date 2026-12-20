"""Muestra lo que cuesta Taller Andino en Azure y el estado del presupuesto mensual.

Se ejecuta en Azure Cloud Shell, desde la raíz del repositorio:
    python3 herramientas/costos.py
Solo lee. No cambia nada.
"""
import json, subprocess

def az(*a):
    r = subprocess.run(["az", *a, "-o", "json"], capture_output=True, text=True)
    return json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip() else None

sub = az("account", "show")["id"]
print("Recursos")
for g in ("pucpdemo", "pucp"):
    for x in az("resource", "list", "-g", g) or []: print(f"  {g:9} {x['name'][:40]:40} {x['type'][:45]:45} {(x.get('sku') or {}).get('name') or ''}")
for s in az("sql", "server", "list") or []:
    for d in az("sql", "db", "list", "-g", s["resourceGroup"], "-s", s["name"]) or []:
        print(f"Base {d['name']}: {d.get('currentServiceObjectiveName')} {d.get('edition')}, oferta gratuita: {d.get('useFreeLimit')}, al agotarla: {d.get('freeLimitExhaustionBehavior')}, pausa: {d.get('autoPauseDelay')}")
q = {"type": "ActualCost", "timeframe": "MonthToDate", "dataset": {"granularity": "None", "aggregation": {"c": {"name": "Cost", "function": "Sum"}}, "grouping": [{"type": "Dimension", "name": "ResourceGroupName"}, {"type": "Dimension", "name": "ServiceName"}]}}
r = az("rest", "--method", "post", "--url", f"https://management.azure.com/subscriptions/{sub}/providers/Microsoft.CostManagement/query?api-version=2023-03-01", "--body", json.dumps(q))
print("\nGasto del mes, por grupo y servicio")
if r:
    for f in sorted(r["properties"]["rows"], key=lambda f: -f[0]): print(f"  {f[0]:8.2f} {f[-1]:4}  {f[1]:12} {f[2]}")
else: print("  Azure no devolvió el gasto todavía.")
print("\nPresupuestos")
for b in az("consumption", "budget", "list") or []: print(f"  {b['name']}: {b['amount']} al mes; gastado {b.get('currentSpend', {}).get('amount')}")
