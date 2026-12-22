"""Funciones compartidas entre el análisis histórico y el pronóstico en vivo."""
import numpy as np
import pandas as pd

SITUACIONES = {
    "tormenta_verano": "Tormenta de verano (oct-mar, lluvia + mucha energía para tormentas)",
    "lluvia": "Día de lluvia (la mayoría de los modelos da 2 mm o más)",
    "frente_frio": "Entrada de frente frío (la máxima baja 5 °C o más)",
    "calor": "Calor fuerte (máxima de 34 °C o más)",
    "frio": "Frío o helada (mínima de 3 °C o menos)",
    "viento": "Día ventoso (viento medio de 5,5 m/s o más, unos 20 km/h)",
    "normal_calido": "Día común de la época cálida (oct-mar)",
    "normal_frio": "Día común de la época fría (abr-sep)",
}
VARIABLES = {
    "tmax": "Temperatura máxima (°C)",
    "tmin": "Temperatura mínima (°C)",
    "viento": "Viento medio del día (m/s)",
    "lluvia": "Lluvia del día (mm)",
}


def local_date(ts_utc):
    """Día local de Córdoba (UTC-3) para cada hora UTC."""
    return (pd.to_datetime(ts_utc) - pd.Timedelta(hours=3)).dt.date


def daily_from_hourly(df, tcol, pcol, wcol, capecol=None):
    """df: índice horario UTC. Devuelve tmax, tmin, lluvia, viento (y cape máx) por día local."""
    d = pd.DataFrame({"t": df[tcol], "p": df[pcol], "w": df[wcol]})
    if capecol is not None and capecol in df:
        d["cape"] = df[capecol]
    d["fecha"] = (d.index - pd.Timedelta(hours=3)).date
    g = d.groupby("fecha")
    out = pd.DataFrame({
        "tmax": g["t"].max(), "tmin": g["t"].min(),
        "lluvia": g["p"].sum(min_count=20), "viento": g["w"].mean(),
        "n": g["t"].count(),
    })
    if "cape" in d:
        out["cape"] = g["cape"].max()
    out = out[out["n"] >= 22].drop(columns="n")
    out.index = pd.to_datetime(out.index)
    return out


def classify(cons):
    """cons: DataFrame por fecha con columnas de consenso entre modelos:
    tmax, tmin, viento, frac_lluvia (fracción de modelos con >=2 mm), dtmax (cambio de la máxima
    contra el día anterior), cape (opcional). Devuelve una serie con la situación de cada día.
    Todo esto se sabe ANTES del día, porque sale de los pronósticos."""
    m = cons.index.month
    calido = np.isin(m, [10, 11, 12, 1, 2, 3])
    cape = cons["cape"] if "cape" in cons else pd.Series(np.nan, index=cons.index)
    s = np.where(calido, "normal_calido", "normal_frio").astype(object)
    rules = [  # de menor a mayor prioridad (la última que se cumple gana)
        ("viento", cons["viento"] >= 5.5),
        ("frio", cons["tmin"] <= 3),
        ("calor", cons["tmax"] >= 34),
        ("frente_frio", cons["dtmax"] <= -5),
        ("lluvia", cons["frac_lluvia"] >= 0.5),
        ("tormenta_verano", (cons["frac_lluvia"] >= 0.5) & calido & (cape.fillna(0) >= 1000)),
    ]
    for name, cond in rules:
        s = np.where(cond.fillna(False).values, name, s)
    return pd.Series(s, index=cons.index, name="situacion")


def consensus(daily_by_model):
    """daily_by_model: dict modelo -> DataFrame diario (tmax, tmin, lluvia, viento[, cape])."""
    keys = list(daily_by_model)
    def stack(v):
        return pd.concat({k: daily_by_model[k][v] for k in keys if v in daily_by_model[k]}, axis=1)
    tmax = stack("tmax")
    cons = pd.DataFrame({
        "tmax": tmax.median(axis=1),
        "tmin": stack("tmin").median(axis=1),
        "viento": stack("viento").median(axis=1),
        "frac_lluvia": (stack("lluvia") >= 2).where(stack("lluvia").notna()).mean(axis=1),
    })
    cons["dtmax"] = cons["tmax"] - cons["tmax"].shift(1, freq="D").reindex(cons.index)
    capes = [daily_by_model[k]["cape"] for k in keys if "cape" in daily_by_model[k]]
    if capes:
        cons["cape"] = pd.concat(capes, axis=1).max(axis=1)
    return cons


def blend(values, var, lead, situacion, pesos):
    """values: dict modelo -> valor pronosticado. Aplica corrección de sesgo y pesos guardados."""
    p = pesos.get(var, {}).get(str(lead), {})
    tabla = p.get(situacion) or p.get("todas")
    if not tabla:
        vals = [v for v in values.values() if v is not None and not np.isnan(v)]
        return float(np.mean(vals)) if vals else None
    num = den = 0.0
    for m, v in values.items():
        if v is None or np.isnan(v) or m not in tabla:
            continue
        w, b = tabla[m]["peso"], tabla[m]["sesgo"]
        num += w * (v - b)
        den += w
    if den == 0:
        return None
    out = num / den
    return max(out, 0.0) if var in ("lluvia", "viento") else out
