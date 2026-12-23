"""Compara el pronóstico combinado de src/live.py con el de app/mezcla.js sobre la misma respuesta de Open-Meteo."""
import json, subprocess, sys, urllib.request
from pathlib import Path
sys.path.insert(0, "src")
import config as C
import live
lat, lon = -31.42, -64.50  # Villa Carlos Paz
url = ("https://api.open-meteo.com/v1/forecast"
       f"?latitude={lat}&longitude={lon}&hourly=temperature_2m,precipitation,wind_speed_10m,cape"
       f"&models={','.join(C.MODELS)}&wind_speed_unit=ms&timezone=GMT&past_days=1&forecast_days=7")
raw = urllib.request.urlopen(url, timeout=60).read()
Path("om.json").write_bytes(raw)
live.get = lambda u: raw
py = live.forecast()
js = json.loads(subprocess.check_output(["node", ".github/scripts/prueba_mezcla.js"]))
dif = []
for a in py["dias"]:
    b = next((d for d in js["dias"] if d["fecha"] == a["fecha"]), None)
    if not b:
        dif.append(f"{a['fecha']}: falta en JS"); continue
    for k in ["situacion", "tmax", "tmin", "viento", "prob_lluvia", "lluvia_mm"]:
        if a[k] != b[k] and not (isinstance(a[k], float) and b[k] is not None and abs(a[k] - b[k]) <= 0.11):
            dif.append(f"{a['fecha']} {k}: py={a[k]} js={b[k]}")
hp = {h["hora"]: h for h in py["horas"]}
for h in js["horas"][:48]:
    p = hp.get(h["hora"])
    if p and (abs((p["temp"] or 0) - (h["temp"] or 0)) > 0.2 or p["prob_lluvia"] != h["prob_lluvia"]):
        dif.append(f"hora {h['hora']}: py={p['temp']},{p['prob_lluvia']} js={h['temp']},{h['prob_lluvia']}")
print(f"::notice title=mezcla::dias py={len(py['dias'])} js={len(js['dias'])} horas py={len(py['horas'])} js={len(js['horas'])} diferencias={len(dif)}")
for d in dif[:30]:
    print(f"::warning title=dif::{d}")
