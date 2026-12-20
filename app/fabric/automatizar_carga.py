"""Deja automática la carga diaria de Taller Andino. Se ejecuta en un notebook de Fabric.

1. Cambia DF_TALLER de Append a Replace: cada carga reemplaza las ocho tablas y no duplica órdenes.
2. Completa PL_REFRESH_TABLAS: dataflow, dimensiones y hechos, en ese orden. Conserva su horario diario.
"""
import base64, json, sempy.fabric as fabric

c, ws = fabric.FabricRestClient(), fabric.get_workspace_id()
items = {(i["type"], i["displayName"]): i["id"] for i in c.get(f"/v1/workspaces/{ws}/items").json()["value"]}
DF, PL, WH = items["Dataflow", "DF_TALLER"], items["DataPipeline", "PL_REFRESH_TABLAS"], items["Warehouse", "TALLER_WH"]


def leer(id_): return c.post(f"/v1/workspaces/{ws}/items/{id_}/getDefinition", lro_wait=True).json()["definition"]["parts"]


def guardar(id_, partes):
    r = c.post(f"/v1/workspaces/{ws}/items/{id_}/updateDefinition", json={"definition": {"parts": [p for p in partes if p["path"] != ".platform"]}}, lro_wait=True)
    r.raise_for_status(); return r.status_code


def cambiar(partes, archivo, f):
    for p in partes:
        if p["path"] == archivo: p["payload"] = base64.b64encode(f(base64.b64decode(p["payload"]).decode()).encode()).decode()
    return partes


# 1. Dataflow: el destino predeterminado vale para las ocho consultas
def a_replace(m):
    nuevo = m.replace('UpdateMethod = [Kind = "Append"]', 'UpdateMethod = [Kind = "Replace"]')
    assert 'UpdateMethod = [Kind = "Replace"]' in nuevo and "Append" not in nuevo
    return nuevo


print("dataflow", guardar(DF, cambiar(leer(DF), "mashup.pq", a_replace)))

# 2. Pipeline: cada actividad empieza solo si la anterior terminó bien
servidor = c.get(f"/v1/workspaces/{ws}/warehouses/{WH}").json()["properties"]["connectionString"]
politica = {"timeout": "0.01:00:00", "retry": 1, "retryIntervalInSeconds": 60, "secureOutput": False, "secureInput": False}


def actividad(nombre, tipo, propiedades, antes=None, **otros):
    return {"name": nombre, "type": tipo, "dependsOn": [{"activity": antes, "dependencyConditions": ["Succeeded"]}] if antes else [],
            "policy": politica, "typeProperties": propiedades, **otros}


almacen = {"linkedService": {"name": "TALLER_WH", "properties": {"annotations": [], "type": "DataWarehouse",
           "typeProperties": {"endpoint": servidor, "artifactId": WH, "workspaceId": ws}}}}
actividades = [
    actividad("Copiar tablas", "RefreshDataflow", {"dataflowId": DF, "workspaceId": ws, "notifyOption": "NoNotification", "dataflowType": "DataflowFabric"}),
    actividad("Cargar dimensiones", "SqlServerStoredProcedure", {"storedProcedureName": "[dbo].[sp_cargar_dimensiones]"}, "Copiar tablas", **almacen),
    actividad("Cargar hechos", "SqlServerStoredProcedure", {"storedProcedureName": "[dbo].[sp_cargar_hechos]"}, "Cargar dimensiones", **almacen),
]
print("pipeline", guardar(PL, cambiar(leer(PL), "pipeline-content.json", lambda _: json.dumps({"properties": {"activities": actividades}}, indent=2))))
print([x["enabled"] for x in c.get(f"/v1/workspaces/{ws}/items/{PL}/jobs/Pipeline/schedules").json()["value"]], "horario diario")
