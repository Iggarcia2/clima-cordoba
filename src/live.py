"""Pronóstico en vivo: baja sólo lo que hace falta hoy, clasifica la situación de cada día
y combina los modelos con los pesos aprendidos de la historia (resultados/pesos.json).
También dice si está lloviendo ahora en cada estación.

Escribe salida/pronostico.json y salida/lluvia_ahora.json (se reemplazan en cada corrida).
"""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import config as C
from common import SITUACIONES, classify, consensus, daily_from_hourly
from fetch_history import get, parse_datohorario

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "salida"
PESOS = json.loads((ROOT / "resultados" / "pesos.json").read_text())
AR = timezone(timedelta(hours=-3))


def fetch_models(con_horas=False):
    url = ("https://api.open-meteo.com/v1/forecast"
           f"?latitude={C.LAT}&longitude={C.LON}&hourly=temperature_2m,precipitation,wind_speed_10m,cape"
           f"&models={','.join(C.MODELS)}&wind_speed_unit=ms&timezone=GMT&past_days=1&forecast_days=7")
    d = json.loads(get(url))
    hr = d["hourly"]
    idx = pd.to_datetime(hr["time"])
    daily, hourly = {}, {}
    for m in C.MODELS:
        cols = {v: hr.get(f"{v}_{m}") for v in ["temperature_2m", "precipitation", "wind_speed_10m", "cape"]}
        if not cols["temperature_2m"] or all(x is None for x in cols["temperature_2m"]):
            continue
        df = pd.DataFrame({k: pd.to_numeric(pd.Series(v, index=idx), errors="coerce") for k, v in cols.items() if v})
        dd = daily_from_hourly(df, "temperature_2m", "precipitation", "wind_speed_10m",
                               "cape" if m == "gfs_seamless" else None).dropna(subset=["tmax"])
        if len(dd):
            daily[m] = dd
            hourly[m] = df
    return (daily, hourly) if con_horas else daily


def hourly_blend(hourly, dias, horas=48):
    """Pronóstico por hora para las próximas `horas`.
    Temperatura: la forma del día sale del promedio pesado de los modelos y se estira para que la
    máxima y la mínima de cada día coincidan con las del pronóstico combinado diario (`dias`).
    Viento: promedio pesado. Lluvia: probabilidad = peso de los modelos que dan 0,2 mm o más en esa hora."""
    def tabla(var):
        return PESOS["pesos"].get(var, {}).get("1", {}).get("todas", {})
    tt, vto_t, llu_t = tabla("tmax"), tabla("viento"), tabla("lluvia")

    def serie(var, tab):
        num = den = None
        for m, df in hourly.items():
            if m not in tab or tab[m]["peso"] <= 0 or var not in df:
                continue
            v = df[var]
            w = v.notna() * tab[m]["peso"]
            num = v.fillna(0) * w if num is None else num.add(v.fillna(0) * w, fill_value=0)
            den = w if den is None else den.add(w, fill_value=0)
        return None if num is None else (num / den.where(den > 0))

    temp = serie("temperature_2m", tt)
    viento = serie("wind_speed_10m", vto_t)
    llueve = {m: (df["precipitation"] >= 0.2).astype(float).where(df["precipitation"].notna())
              for m, df in hourly.items() if "precipitation" in df}
    num = den = None
    mm = []
    for m, v in llueve.items():
        if m not in llu_t or llu_t[m]["peso"] <= 0:
            continue
        w = v.notna() * llu_t[m]["peso"]
        num = v.fillna(0) * w if num is None else num.add(v.fillna(0) * w, fill_value=0)
        den = w if den is None else den.add(w, fill_value=0)
        mm.append(hourly[m]["precipitation"])
    prob = None if num is None else 100 * num / den.where(den > 0)
    mm = pd.concat(mm, axis=1).mean(axis=1) if mm else None

    # estirar la temperatura de cada día local a la máxima y mínima combinadas
    if temp is not None:
        fechas = (temp.index - pd.Timedelta(hours=3)).date
        objetivo = {d["fecha"]: (d["tmin"], d["tmax"]) for d in dias if d.get("tmin") is not None and d.get("tmax") is not None}
        ajustada = temp.copy()
        for f in set(fechas):
            sel = fechas == f
            lo_hi = objetivo.get(str(f))
            x = temp[sel]
            if lo_hi is None or x.notna().sum() < 20 or x.max() - x.min() < 0.5:
                continue
            lo, hi = lo_hi
            ajustada[sel] = lo + (x - x.min()) / (x.max() - x.min()) * (hi - lo)
        temp = ajustada

    ahora = pd.Timestamp.now(tz="UTC").tz_localize(None).floor("h")
    out = []
    for t in pd.date_range(ahora, periods=horas, freq="h"):
        g = lambda s: None if s is None or t not in s.index or pd.isna(s.at[t]) else float(s.at[t])
        tv, vv, pv, mv = g(temp), g(viento), g(prob), g(mm)
        out.append({"hora": (t - pd.Timedelta(hours=3)).strftime("%Y-%m-%dT%H:00"),
                    "temp": None if tv is None else round(tv, 1),
                    "viento": None if vv is None else round(max(vv, 0), 1),
                    "prob_lluvia": None if pv is None else round(pv),
                    "lluvia_mm": None if mv is None else round(mv, 1)})
    return out


def weighted(values, var, lead, situ, rain=False):
    p = PESOS["pesos"].get(var, {}).get(str(lead), {})
    t = p.get(situ) or p.get("todas") or {}
    num = den = 0.0
    used = []
    for m, v in values.items():
        if m not in t or t[m]["peso"] <= 0 or v is None or np.isnan(v):
            continue
        x = (1.0 if v >= PESOS["umbral_lluvia_mm"] else 0.0) if rain else v - t[m]["sesgo"]
        num += t[m]["peso"] * x
        den += t[m]["peso"]
        used.append(m)
    if den == 0:
        vals = [v for v in values.values() if v is not None and not np.isnan(v)]
        return (float(np.mean(vals)) if vals else None), "promedio"
    return num / den, used


def forecast():
    daily, hourly = fetch_models(con_horas=True)
    cons = consensus(daily)
    situ = classify(cons)
    hoy = datetime.now(AR).date()
    dias = []
    for fecha in cons.index:
        lead = (fecha.date() - hoy).days
        if lead < 0:
            continue
        L = min(max(lead, 1), max(C.LEADS))
        s = situ.loc[fecha]
        row = {"fecha": str(fecha.date()), "dias_de_anticipacion": lead, "situacion": s,
               "situacion_texto": SITUACIONES.get(s, s)}
        for var in ["tmax", "tmin", "viento"]:
            vals = {m: d[var].get(fecha, np.nan) for m, d in daily.items()}
            v, used = weighted(vals, var, L, s)
            row[var] = None if v is None else round(v, 1)
            row[f"{var}_modelos"] = used
        vals = {m: d["lluvia"].get(fecha, np.nan) for m, d in daily.items()}
        p, used = weighted(vals, "lluvia", L, s, rain=True)
        row["prob_lluvia"] = None if p is None else round(100 * p)
        umbral = PESOS["pesos"].get("lluvia", {}).get(str(L), {}).get("umbral_prob", 0.5)
        row["va_a_llover"] = None if p is None else bool(p >= umbral)
        amounts = [vals[m] for m in (used if isinstance(used, list) else vals) if not np.isnan(vals[m])]
        row["lluvia_mm"] = round(float(np.mean(amounts)), 1) if amounts else None
        row["lluvia_modelos"] = used
        dias.append(row)
    try:
        horas = hourly_blend(hourly, dias)
    except Exception as e:  # el pronóstico diario sigue sirviendo aunque falle el horario
        horas, _ = [], print("horas:", e)
    return {"lugar": "Córdoba (Aeropuerto)", "generado": datetime.now(AR).isoformat(timespec="minutes"),
            "dias": dias, "horas": horas, "fuente": "Modelos vía Open-Meteo (CC BY 4.0), pesos según historia vs SMN"}


def rain_now():
    regla = (PESOS.get("lluvia_ahora") or {}).get("regla") or {"baja_temp_1h_max": -2, "sube_humedad_1h_min": 5, "humedad_min": 85}
    est = {}
    # 1) METAR: tiempo presente informado en los aeropuertos
    try:
        ms = json.loads(get("https://aviationweather.gov/api/data/metar?ids=" + ",".join(C.METAR_IDS) + "&format=json&hours=2"))
        for m in sorted(ms, key=lambda x: x.get("obsTime", 0)):
            raw = m.get("rawOb", "")
            toks = raw.split()
            wx = " ".join(t for t in toks if any(c in t for c in ["RA", "DZ", "TS", "SH"]) and not t.startswith("Q"))
            est[m["icaoId"]] = {"nombre": C.METAR_IDS.get(m["icaoId"], m["icaoId"]), "fuente": "METAR",
                                "hora_utc": m.get("reportTime"), "temp": m.get("temp"),
                                "lloviendo": any(x in wx for x in ["RA", "DZ"]) and "RE" not in wx.replace("TSRA", ""),
                                "tormenta_o_lluvia_cerca": any(x in wx for x in ["TS", "VC", "RE"]),
                                "tiempo_presente": wx or "sin fenómenos", "reporte": raw,
                                "lat": m.get("lat") or C.METAR_COORDS.get(m["icaoId"], (None, None))[0],
                                "lon": m.get("lon") or C.METAR_COORDS.get(m["icaoId"], (None, None))[1]}
    except Exception as e:
        est["_error_metar"] = str(e)
    # 2) Estaciones SMN: regla de temperatura y humedad (validada contra METAR en la historia)
    hoy = datetime.now(AR).date()
    rows = []
    for d in [hoy - timedelta(days=1), hoy]:
        try:
            rows += parse_datohorario(get(f"https://ssl.smn.gob.ar/dpd/descarga_opendata.php?file=observaciones/datohorario{d:%Y%m%d}.txt").decode("latin-1"))
        except Exception:
            pass
    if rows:
        df = pd.DataFrame(rows)
        df["ts"] = pd.to_datetime(df["fecha"]) + pd.to_timedelta(df["hora_local"], unit="h")
        for st, g in df.sort_values("ts").groupby("estacion"):
            if len(g) < 2:
                continue
            a, b = g.iloc[-2], g.iloc[-1]
            if (b["ts"] - a["ts"]) != pd.Timedelta(hours=1) or b["temp"] is None or a["temp"] is None:
                continue
            edad_h = (datetime.now(AR).replace(tzinfo=None) - b["ts"].to_pydatetime()).total_seconds() / 3600
            dt, dh = b["temp"] - a["temp"], (b["hum"] or 0) - (a["hum"] or 0)
            senal = dt <= regla["baja_temp_1h_max"] and dh >= regla["sube_humedad_1h_min"] and (b["hum"] or 0) >= regla["humedad_min"]
            lat, lon = C.SMN_STATIONS.get(st, (None, None))
            est[st] = {"nombre": st.title(), "fuente": "SMN", "hora_local": str(b["ts"]), "temp": b["temp"],
                       "hum": b["hum"], "cambio_temp_1h": round(dt, 1), "cambio_hum_1h": dh,
                       "posible_lluvia": bool(senal) if edad_h <= 3 else None,
                       "antiguedad_horas": round(edad_h, 1), "lat": lat, "lon": lon}
    # 3) SMN "estado del tiempo": tiempo presente en texto, se actualiza cada hora
    try:
        import io, unicodedata, zipfile
        z = zipfile.ZipFile(io.BytesIO(get("https://ssl.smn.gob.ar/dpd/zipopendata.php?dato=tiepre")))
        txt = z.read(z.namelist()[0]).decode("latin-1")
        plain = lambda x: unicodedata.normalize("NFKD", x).encode("ascii", "ignore").decode().upper().strip()
        for line in txt.splitlines():
            f = [x.strip() for x in line.split(";")]
            if len(f) < 4 or not any(k in plain(f[0]) for k in C.SMN_KEYWORDS):
                continue
            estado = f[3]
            e = plain(estado)
            est[f"SMN_ESTADO {plain(f[0])}"] = {
                "nombre": f[0], "fuente": "SMN estado del tiempo", "hora_local": f"{f[1]} {f[2]}",
                "tiempo_presente": estado, "temp": f[5] if len(f) > 5 else None,
                "lloviendo": any(k in e for k in ["LLUVIA", "LLOVIZNA", "CHAPARRON"]) and "HORA ANTERIOR" not in e,
                "llovio_hace_poco": "HORA ANTERIOR" in e,
                "tormenta_o_lluvia_cerca": any(k in e for k in ["TORMENTA", "PRECIPITACION A LA VISTA"]),
                "lat": C.SMN_ESTADO_COORDS.get(plain(f[0]), (None, None))[0],
                "lon": C.SMN_ESTADO_COORDS.get(plain(f[0]), (None, None))[1]}
    except Exception as e:
        est["_error_estado_smn"] = str(e)
    v = PESOS.get("lluvia_ahora") or {}
    return {"generado": datetime.now(AR).isoformat(timespec="minutes"), "estaciones": est,
            "confiabilidad_regla_smn": v.get("aqui"), "regla_smn": regla,
            "nota": ("METAR y SMN estado del tiempo = lo informa la estación (lo más confiable). "
                     "SMN horario = deducido de temperatura y humedad; el SMN publica ese archivo con atraso, "
                     "así que sólo se usa si el dato tiene 3 horas o menos."),
            "fuentes": "METAR (aviationweather.gov), SMN datos abiertos (CC BY 2.5 AR)"}


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    (OUT / "pronostico.json").write_text(json.dumps(forecast(), ensure_ascii=False, indent=1))
    (OUT / "lluvia_ahora.json").write_text(json.dumps(rain_now(), ensure_ascii=False, indent=1, default=str))
    print((OUT / "pronostico.json").read_text()[:3000])
    print((OUT / "lluvia_ahora.json").read_text()[:3000])
