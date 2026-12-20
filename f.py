import json, base64
P = {p["path"]: base64.b64decode(p["payload"]).decode() for p in D["parts"] if p["path"].endswith("page.json")}
print([json.loads(v) for k, v in P.items() if "Page 1" in v or "detalle_asesor" in k])
