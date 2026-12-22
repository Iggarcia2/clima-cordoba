"""Lee cada fuente en su formato original y la pasa a un formato común.

Salidas en data/normalizado/:
- pronosticos_diarios.csv.gz : fecha, modelo, anticipacion_dias, tmax, tmin, lluvia_mm, viento_ms, cape
- observaciones_diarias.csv.gz : fecha, tmax, tmin, viento_ms (SMN Córdoba Aero), llovio (METAR), lluvia_mm (GHCNh)
- observaciones_horarias.csv.gz : ts_utc, estacion, fuente, temp, hum, viento_ms, lluvia, cerca

El formato de cada fuente está descripto en docs/fuentes.md.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import config as C
from common import daily_from_hourly

ROOT = Path(__file__).resolve().parent.parent
H = ROOT / "data" / "historia"
N = ROOT / "data" / "normalizado"


# ---- SMN datohorario (ya filtrado a Córdoba por fetch_history) ----
def smn_hourly():
    df = pd.read_csv(H / "smn_horario.csv.gz")
    df["fecha"] = pd.to_datetime(df["fecha"])
    # HORA viene en hora oficial argentina (UTC-3)
    df["ts_utc"] = df["fecha"] + pd.to_timedelta(df["hora_local"] + 3, unit="h")
    return pd.DataFrame({"ts_utc": df["ts_utc"], "estacion": df["estacion"], "fuente": "SMN",
                         "temp": df["temp"], "hum": df["hum"], "viento_ms": df["vel_kmh"] / 3.6,
                         "lluvia": np.nan, "cerca": np.nan})


# ---- METAR (IEM): station,valid,tmpc,relh,sknt,gust,wxcodes ----
def metar_hourly():
    out = []
    for icao, name in C.METAR_IDS.items():
        p = H / f"metar_{icao}.csv.gz"
        if not p.exists():
            continue
        df = pd.read_csv(p, comment="#", low_memory=False)
        df = df[df["station"] == icao]
        wx = df["wxcodes"].fillna("").astype(str)
        lluvia = wx.str.contains("RA|DZ", regex=True)  # RA lluvia, DZ llovizna (incluye SHRA, TSRA, RERA)
        out.append(pd.DataFrame({
            "ts_utc": pd.to_datetime(df["valid"]), "estacion": icao, "fuente": "METAR",
            "temp": pd.to_numeric(df["tmpc"], errors="coerce"), "hum": pd.to_numeric(df.get("relh"), errors="coerce"),
            "viento_ms": pd.to_numeric(df["sknt"], errors="coerce") * 0.5144,
            "lluvia": lluvia, "cerca": lluvia | wx.str.contains("VC|TS", regex=True)}))
    return pd.concat(out) if out else None


# ---- GHCNh (NOAA) psv: Year|Month|Day|Hour|...|precipitation|... ----
def ghcnh_daily_rain():
    p = H / "ghcnh_ARI0000SACO.psv.gz"
    if not p.exists():
        return None
    df = pd.read_csv(p, sep="|", low_memory=False)
    if "precipitation" not in df.columns:
        return None
    ts = pd.to_datetime(dict(year=df["Year"], month=df["Month"], day=df["Day"], hour=df["Hour"]), errors="coerce")
    d = pd.DataFrame({"ts": ts, "p": pd.to_numeric(df["precipitation"], errors="coerce")}).dropna(subset=["ts"])
    d["fecha"] = pd.to_datetime((d["ts"] - pd.Timedelta(hours=3)).dt.date)
    return d.groupby("fecha")["p"].sum(min_count=1).rename("lluvia_mm")


# ---- Open-Meteo Previous Runs: time_utc, <variable>_previous_day<N> ----
def forecasts_daily():
    rows = []
    for m in C.MODELS:
        p = H / f"openmeteo_{m}.csv.gz"
        if not p.exists():
            continue
        df = pd.read_csv(p, parse_dates=["time_utc"]).set_index("time_utc")
        for l in C.LEADS:
            cap = f"cape_previous_day{l}" if f"cape_previous_day{l}" in df else None
            d = daily_from_hourly(df, f"temperature_2m_previous_day{l}", f"precipitation_previous_day{l}",
                                  f"wind_speed_10m_previous_day{l}", cap).dropna(subset=["tmax"])
            d = d.rename(columns={"lluvia": "lluvia_mm", "viento": "viento_ms"})
            d["modelo"], d["anticipacion_dias"] = m, l
            rows.append(d.reset_index(names="fecha"))
    return pd.concat(rows, ignore_index=True)


def main():
    N.mkdir(parents=True, exist_ok=True)
    hourly = pd.concat([x for x in [smn_hourly(), metar_hourly()] if x is not None], ignore_index=True)
    hourly.sort_values(["estacion", "ts_utc"]).to_csv(N / "observaciones_horarias.csv.gz", index=False)

    ref = hourly[(hourly["fuente"] == "SMN") & (hourly["estacion"] == C.REF_STATION)].copy()
    ref["fecha"] = pd.to_datetime((ref["ts_utc"] - pd.Timedelta(hours=3)).dt.date)
    g = ref.groupby("fecha")
    od = pd.DataFrame({"tmax": g["temp"].max(), "tmin": g["temp"].min(), "viento_ms": g["viento_ms"].mean(),
                       "n": g["temp"].count()})
    od = od[od["n"] >= 20].drop(columns="n")
    met = hourly[(hourly["fuente"] == "METAR") & (hourly["estacion"] == "SACO")].copy()
    if len(met):
        met["fecha"] = pd.to_datetime((met["ts_utc"] - pd.Timedelta(hours=3)).dt.date)
        gm = met.groupby("fecha")["lluvia"]
        llovio = gm.any()[gm.count() >= 18]
        od = od.join(llovio.rename("llovio"), how="outer")
    rain = ghcnh_daily_rain()
    if rain is not None:
        od = od.join(rain, how="left")
    od.index.name = "fecha"
    od.to_csv(N / "observaciones_diarias.csv.gz")

    fd = forecasts_daily()
    fd.to_csv(N / "pronosticos_diarios.csv.gz", index=False)
    print(f"Normalizado: {len(hourly)} obs horarias, {len(od)} días observados, "
          f"{len(fd)} pronósticos diarios ({fd['modelo'].nunique()} modelos)")


if __name__ == "__main__":
    main()
