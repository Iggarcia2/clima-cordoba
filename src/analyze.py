"""Compara los pronósticos pasados de cada modelo contra lo que realmente pasó en Córdoba,
por situación de tiempo, y arma los pesos para combinar modelos.

Entrena con los días anteriores a config.TEST_START y mide el resultado en los días
posteriores, que el ajuste nunca vio. Escribe resultados/informe.md y resultados/pesos.json.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import config as C
from common import SITUACIONES, VARIABLES, classify, consensus

ROOT = Path(__file__).resolve().parent.parent
H = ROOT / "data" / "historia"
OUT = ROOT / "resultados"
K_SHRINK = 30  # días "virtuales" que tiran cada situación hacia el promedio general
MIN_TRAIN = 60
RAIN_MM = 1.0
LOG = []


def log(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    LOG.append(s)


# ---------------------------------------------------------------- datos normalizados
NORM = ROOT / "data" / "normalizado"


def load_normalized():
    """Lee los archivos de src/normalize.py (formato común para todas las fuentes)."""
    fd = pd.read_csv(NORM / "pronosticos_diarios.csv.gz", parse_dates=["fecha"])
    od = pd.read_csv(NORM / "observaciones_diarias.csv.gz", parse_dates=["fecha"]).set_index("fecha")
    hourly = pd.read_csv(NORM / "observaciones_horarias.csv.gz", parse_dates=["ts_utc"], low_memory=False)
    fc = {l: {} for l in C.LEADS}
    for (m, l), d in fd.groupby(["modelo", "anticipacion_dias"]):
        d = d.set_index("fecha").rename(columns={"lluvia_mm": "lluvia", "viento_ms": "viento"})
        fc[int(l)][m] = d[[c for c in ["tmax", "tmin", "lluvia", "viento", "cape"] if c in d and d[c].notna().any()]]
    for m in C.MODELS:
        if m in fc[1]:
            log(f"{C.MODELS[m]}: {len(fc[1][m])} días con pronóstico a 1 día (desde {fc[1][m].index.min().date()})")
        else:
            log(f"{C.MODELS[m]}: sin datos")
    od = od.rename(columns={"viento_ms": "viento"})
    return fc, od, hourly


# ---------------------------------------------------------------- ajuste y combinación
def fit(F, o, situ, train):
    """F: DataFrame (fecha x modelo) de pronósticos; o: observado. Devuelve pesos por situación."""
    tabla = {}
    E = F.sub(o, axis=0)
    Et = E[train]
    glob = {}
    for m in F.columns:
        e = Et[m].dropna()
        if len(e) < MIN_TRAIN:
            continue
        glob[m] = (e.mean(), ((e - e.mean()) ** 2).mean(), len(e))
    tabla["todas"] = {m: {"sesgo": float(b), "peso": float(1 / v), "n": int(n)} for m, (b, v, n) in glob.items()}
    for s in SITUACIONES:
        mask = train & (situ == s)
        t = {}
        for m, (bg, vg, _) in glob.items():
            e = E.loc[mask, m].dropna()
            n = len(e)
            b = (e.sum() + K_SHRINK * bg) / (n + K_SHRINK)
            v = ((((e - b) ** 2).sum()) + K_SHRINK * vg) / (n + K_SHRINK)
            t[m] = {"sesgo": float(b), "peso": float(1 / v), "n": int(n)}
        tabla[s] = t
    # dejar sólo los mejores modelos: los que pesan al menos 1/3 del mejor
    for s, t in tabla.items():
        if not t:
            continue
        top = max(x["peso"] for x in t.values())
        for m in list(t):
            if t[m]["peso"] < top / 3:
                t[m]["peso"] = 0.0
    return tabla


def apply(F, situ, tabla, use_situ=True, rain=False):
    out = pd.Series(np.nan, index=F.index)
    for s in (sorted(set(situ.dropna())) if use_situ else ["todas"]):
        idx = situ.index[situ == s] if use_situ else F.index
        t = tabla.get(s if use_situ else "todas") or tabla["todas"]
        t = {m: p for m, p in t.items() if isinstance(p, dict)}
        num = pd.Series(0.0, index=idx)
        den = pd.Series(0.0, index=idx)
        for m, p in t.items():
            if p["peso"] <= 0 or m not in F:
                continue
            v = F.loc[idx, m]
            ok = v.notna()
            num[ok] += p["peso"] * (v[ok] - (0 if rain else p["sesgo"]))
            den[ok] += p["peso"]
        out.loc[idx] = (num / den.replace(0, np.nan))
        if not use_situ:
            break
    return out


def fit_rain(F, o, situ, train):
    """Lluvia: peso según cuántas veces cada modelo acertó si llueve o no (puntaje de Brier)."""
    tabla = {}
    I = (F >= RAIN_MM).astype(float).where(F.notna())
    B = (I.sub(o.astype(float), axis=0)) ** 2
    glob = {}
    for m in F.columns:
        b = B.loc[train, m].dropna()
        if len(b) >= MIN_TRAIN:
            glob[m] = (b.mean(), len(b))
    tabla["todas"] = {m: {"sesgo": 0.0, "peso": float(1 / max(v, 0.02)), "n": n} for m, (v, n) in glob.items()}
    for s in SITUACIONES:
        mask = train & (situ == s)
        t = {}
        for m, (vg, _) in glob.items():
            b = B.loc[mask, m].dropna()
            v = (b.sum() + K_SHRINK * vg) / (len(b) + K_SHRINK)
            t[m] = {"sesgo": 0.0, "peso": float(1 / max(v, 0.02)), "n": int(len(b))}
        tabla[s] = t
    for s, t in tabla.items():
        if t:
            top = max(x["peso"] for x in t.values())
            for m in t:
                if t[m]["peso"] < top / 2:
                    t[m]["peso"] = 0.0
    return tabla


def rain_prob(F, situ, tabla, use_situ=True):
    I = (F >= RAIN_MM).astype(float).where(F.notna())
    return apply(I, situ, tabla, use_situ, rain=True)


def rain_scores(pred, obs):
    ok = pred.notna() & obs.notna()
    p, o = pred[ok].astype(bool), obs[ok].astype(bool)
    hits = (p & o).sum()
    return {"aciertos_%": 100 * (p == o).mean(), "lluvias_detectadas_%": 100 * hits / max(o.sum(), 1),
            "falsas_alarmas_%": 100 * (p & ~o).sum() / max(p.sum(), 1),
            "puntaje_CSI": hits / max((p | o).sum(), 1), "n": int(ok.sum())}


# ---------------------------------------------------------------- ¿está lloviendo?
def rain_check_validation(hourly):
    """¿Sirven temperatura y humedad de las estaciones para saber si llueve ahora?
    Se compara contra el tiempo presente del METAR de Córdoba Aero (un observador lo informa)."""
    smn = hourly[hourly["fuente"] == "SMN"]
    met = hourly[(hourly["fuente"] == "METAR") & (hourly["estacion"] == "SACO")]
    if met.empty:
        return None
    piv = smn.pivot_table(index="ts_utc", columns="estacion", values=["temp", "hum"]).asfreq("h")
    m = met[met["ts_utc"].dt.minute == 0].drop_duplicates("ts_utc").set_index("ts_utc")
    near = [x for x in ["CORDOBA AERO", "CORDOBA OBSERVATORIO", "ESCUELA DE AVIACION MILITAR AERO"]
            if ("temp", x) in piv.columns]

    def feats(st):
        t, h = piv[("temp", st)], piv[("hum", st)]
        return pd.DataFrame({"dt": t - t.shift(1), "dh": h - h.shift(1), "hum": h})

    f0 = feats("CORDOBA AERO")
    truth = m["lluvia"].astype(float).reindex(f0.index)
    truth_near = m["cerca"].astype(float).reindex(f0.index)
    ok = truth.notna() & f0["dt"].notna()
    train = ok & (f0.index < pd.Timestamp(C.TEST_START))
    test = ok & (f0.index >= pd.Timestamp(C.TEST_START))

    def rule(f, a, b, c):
        return (f["dt"] <= a) & (f["dh"] >= b) & (f["hum"] >= c)

    def score(pred, tr, mask):
        p, o = pred[mask].astype(bool), tr[mask].astype(bool)
        tp = (p & o).sum()
        prec = tp / max(p.sum(), 1)
        rec = tp / max(o.sum(), 1)
        return prec, rec, 2 * prec * rec / max(prec + rec, 1e-9)

    best = None
    for a in [99, 0, -1, -2, -3, -4]:
        for b in [-99, 0, 5, 10, 15]:
            for c in [0, 80, 85, 90, 95]:
                if a == 99 and b == -99 and c == 0:
                    continue
                pr = rule(f0, a, b, c)
                sc = score(pr, truth, train)
                if best is None or sc[2] > best[0][2]:
                    best = (sc, (a, b, c))
    a, b, c = best[1]
    pr = rule(f0, a, b, c)
    res = {"regla": {"baja_temp_1h_max": a, "sube_humedad_1h_min": b, "humedad_min": c},
           "aqui": dict(zip(["precision", "deteccion", "F1"], score(pr, truth, test))),
           "horas_con_lluvia_test": int(truth[test].sum()), "horas_test": int(test.sum())}
    anyst = pd.Series(False, index=f0.index)
    for st in near:
        anyst |= rule(feats(st), a, b, c).fillna(False)
    res["estaciones_cerca"] = len(near)
    res["cerca"] = dict(zip(["precision", "deteccion", "F1"], score(anyst, truth_near, test)))
    return res


# ---------------------------------------------------------------- informe
def fmt(x, d=2):
    return "–" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{d}f}"


def main():
    OUT.mkdir(exist_ok=True)
    fc, od, hourly = load_normalized()
    log(f"Observaciones SMN Córdoba Aero: {od['tmax'].notna().sum()} días")
    rain_obs = od["llovio"].dropna().astype(bool) if "llovio" in od else None
    if rain_obs is not None:
        log(f"METAR Córdoba Aero: {len(rain_obs)} días, llovió en {int(rain_obs.sum())}")
    if "lluvia_mm" in od:
        log(f"GHCNh: {od['lluvia_mm'].notna().sum()} días con lluvia medida en mm")

    test0 = pd.Timestamp(C.TEST_START)
    pesos, resumen, ganadores, situ_counts = {}, {}, {}, {}
    for l in C.LEADS:
        models = fc[l]
        if not models:
            continue
        cons = consensus(models)
        situ = classify(cons)
        if l == 1:
            situ_counts = situ.value_counts().to_dict()
        pesos_l = {}
        for var in VARIABLES:
            F = pd.concat({m: d[var] for m, d in models.items()}, axis=1)
            if var == "lluvia":
                if rain_obs is None:
                    continue
                o = rain_obs.reindex(F.index)
            else:
                o = od[var].reindex(F.index)
            ok = o.notna() & situ.reindex(F.index).notna()
            F, o, s = F[ok], o[ok], situ.reindex(F.index)[ok]
            train, test = F.index < test0, F.index >= test0
            if var == "lluvia":
                tabla = fit_rain(F, o, s, train)
                pr_s, pr_g = rain_prob(F, s, tabla, True), rain_prob(F, s, tabla, False)
                # umbral de probabilidad para decir "llueve": el que mejor anduvo en el entrenamiento
                thr = max([0.2, 0.3, 0.4, 0.5, 0.6], key=lambda t: rain_scores((pr_s >= t)[train], o[train])["puntaje_CSI"])
                tabla["umbral_prob"] = thr
                p_s, p_g = pr_s >= thr, pr_g >= thr
                singles = {m: rain_scores((F[m] >= RAIN_MM).where(F[m].notna())[test], o[test]) for m in F}
                singles = {m: v for m, v in singles.items() if v["n"] >= 100}
                mean_all = rain_scores((F.mean(axis=1) >= RAIN_MM)[test], o[test])
                res = {"modelos": singles, "promedio_simple": mean_all,
                       "mezcla_general": rain_scores(p_g[test], o[test]),
                       "mezcla_por_situacion": rain_scores(p_s[test], o[test])}
                hit = (F >= RAIN_MM).where(F.notna()).eq(o.astype(bool), axis=0)
                win = {sit: (hit[s == sit].mean() * 100).round(0).to_dict() for sit in SITUACIONES if (s == sit).sum() >= 15}
            else:
                tabla = fit(F, o, s, train)
                b_s = apply(F, s, tabla, True)
                b_g = apply(F, s, tabla, False)
                mae = lambda p: float((p[test] - o[test]).abs().mean())
                singles = {m: mae(F[m]) for m in F if F.loc[test, m].notna().sum() >= 100}
                res = {"modelos": singles, "promedio_simple": mae(F.mean(axis=1)),
                       "mezcla_general": mae(b_g), "mezcla_por_situacion": mae(b_s), "n": int(test.sum())}
                # mejor modelo y mezcla por situación (en los días de prueba)
                res["por_situacion"] = {}
                for sit in SITUACIONES:
                    mk = test & (s == sit).values
                    if mk.sum() >= 10:
                        e = {m: float((F.loc[mk, m] - o[mk]).abs().mean()) for m in singles}
                        bm = min(e, key=e.get)
                        res["por_situacion"][sit] = {"dias": int(mk.sum()), "mejor": bm, "mae_mejor": e[bm],
                                                     "mae_mezcla": float((b_s[mk] - o[mk]).abs().mean())}
                AE = F.sub(o, axis=0).abs()
                best = AE.eq(AE.min(axis=1), axis=0) & AE.notna()
                win = {sit: (best[s == sit].sum() / best[s == sit].sum(axis=1).clip(lower=1).count() * 100).round(0).to_dict()
                       for sit in SITUACIONES if (s == sit).sum() >= 15}
            pesos_l[var] = tabla
            resumen.setdefault(var, {})[l] = res
            if l == 1:
                ganadores[var] = win
        for var, t in pesos_l.items():
            pesos.setdefault(var, {})[str(l)] = t

    lluvia_ahora = None
    try:
        lluvia_ahora = rain_check_validation(hourly)
    except Exception as e:
        log("Validación de lluvia ahora falló:", e)

    json.dump({"modelos": C.MODELS, "situaciones": SITUACIONES, "umbral_lluvia_mm": RAIN_MM,
               "pesos": pesos, "lluvia_ahora": lluvia_ahora},
              open(OUT / "pesos.json", "w"), ensure_ascii=False, indent=1)
    json.dump({"resumen": resumen, "ganadores_1dia": ganadores, "dias_por_situacion": situ_counts},
              open(OUT / "resultados.json", "w"), ensure_ascii=False, indent=1, default=str)
    write_report(resumen, ganadores, situ_counts, lluvia_ahora)


def write_report(resumen, ganadores, situ_counts, lluvia_ahora):
    N = C.MODELS
    L = []
    L.append("# Qué modelo acierta más en Córdoba\n")
    L.append(f"Pronósticos pasados de {len(N)} modelos (Open-Meteo) contra lo medido en Córdoba Aero (SMN). "
             f"Los pesos se ajustan con los días anteriores al {C.TEST_START:%d/%m/%Y} y los resultados de abajo "
             "se miden en los días posteriores, que el ajuste nunca vio.\n")
    L.append("Error medio = cuántos grados (o m/s) se equivoca en promedio. Menos es mejor.\n")
    for var in ["tmax", "tmin", "viento"]:
        if var not in resumen:
            continue
        L.append(f"\n## {VARIABLES[var]}\n")
        L.append("| Anticipación | Mejor modelo solo | Error | Promedio simple | Mezcla general | Mezcla por situación | Mejora vs mejor modelo |")
        L.append("|---|---|---|---|---|---|---|")
        for l, r in sorted(resumen[var].items()):
            if not r["modelos"]:
                continue
            bm = min(r["modelos"], key=r["modelos"].get)
            gain = 100 * (1 - r["mezcla_por_situacion"] / r["modelos"][bm])
            L.append(f"| {l} día{'s' if l > 1 else ''} | {N[bm]} | {fmt(r['modelos'][bm])} | {fmt(r['promedio_simple'])} | "
                     f"{fmt(r['mezcla_general'])} | {fmt(r['mezcla_por_situacion'])} | {gain:.0f}% |")
        r1 = resumen[var].get(1)
        if r1:
            L.append("\nError de cada modelo a 1 día: " + ", ".join(f"{N[m]} {fmt(v)}" for m, v in sorted(r1["modelos"].items(), key=lambda x: x[1])))
            if r1.get("por_situacion"):
                L.append("\n| Situación (1 día) | Días de prueba | Mejor modelo | Su error | Error de la mezcla |")
                L.append("|---|---|---|---|---|")
                for sit, x in r1["por_situacion"].items():
                    L.append(f"| {SITUACIONES[sit]} | {x['dias']} | {N[x['mejor']]} | {fmt(x['mae_mejor'])} | {fmt(x['mae_mezcla'])} |")
    if "lluvia" in resumen:
        L.append(f"\n## ¿Llueve o no llueve? (lluvia observada en el METAR de Córdoba Aero)\n")
        L.append("| Anticipación | Mejor modelo solo | Aciertos | Lluvias detectadas | Falsas alarmas | Mezcla por situación: aciertos / detectadas / falsas alarmas |")
        L.append("|---|---|---|---|---|---|")
        for l, r in sorted(resumen["lluvia"].items()):
            if not r["modelos"]:
                continue
            bm = max(r["modelos"], key=lambda m: r["modelos"][m]["puntaje_CSI"])
            x, y = r["modelos"][bm], r["mezcla_por_situacion"]
            L.append(f"| {l} día{'s' if l > 1 else ''} | {N[bm]} | {x['aciertos_%']:.0f}% | {x['lluvias_detectadas_%']:.0f}% | {x['falsas_alarmas_%']:.0f}% | "
                     f"{y['aciertos_%']:.0f}% / {y['lluvias_detectadas_%']:.0f}% / {y['falsas_alarmas_%']:.0f}% |")
    L.append("\n## Situaciones definidas\n")
    L.append("Cada día se clasifica con lo que dicen los propios pronósticos (la mediana de los modelos), así que se puede saber antes de que pase.\n")
    L.append("| Situación | Días en la historia |")
    L.append("|---|---|")
    for s, d in SITUACIONES.items():
        L.append(f"| {d} | {situ_counts.get(s, 0)} |")
    L.append("\n## Qué modelo tuvo razón más veces (a 1 día, toda la historia)\n")
    for var, w in ganadores.items():
        L.append(f"\n**{VARIABLES[var]}**" + (" (% de días que acertó si llovía o no)" if var == "lluvia" else " (% de días que fue el que menos se equivocó)"))
        for sit, d in w.items():
            top = sorted(d.items(), key=lambda x: -x[1])[:3]
            L.append(f"- {SITUACIONES[sit]}: " + ", ".join(f"{N[m]} {v:.0f}%" for m, v in top))
    if lluvia_ahora:
        r = lluvia_ahora["regla"]
        partes = []
        if r["baja_temp_1h_max"] < 99:
            partes.append(f"la temperatura baja {-r['baja_temp_1h_max']} °C o más en una hora")
        if r["sube_humedad_1h_min"] > -99:
            partes.append(f"la humedad sube {r['sube_humedad_1h_min']} puntos o más")
        if r["humedad_min"] > 0:
            partes.append(f"la humedad está en {r['humedad_min']}% o más")
        L.append("\n## ¿Está lloviendo ahora? Usando sólo temperatura y humedad de las estaciones\n")
        L.append("Se probaron todas las combinaciones de baja de temperatura, suba de humedad y humedad mínima, "
                 "con 2024-2025, y se midió la mejor en 2026 contra el tiempo presente del METAR. "
                 "La mejor regla quedó así: " + " y ".join(partes) + ".\n")
        a, c = lluvia_ahora["aqui"], lluvia_ahora["cerca"]
        L.append(f"- En el aeropuerto: cuando la regla dice lluvia, llueve el {100*a['precision']:.0f}% de las veces; detecta el {100*a['deteccion']:.0f}% de las horas con lluvia.")
        L.append(f"- Lluvia en el aeropuerto o tormenta cerca, mirando {lluvia_ahora.get('estaciones_cerca', 2)} estaciones de la ciudad: acierta el {100*c['precision']:.0f}% de las veces que avisa y detecta el {100*c['deteccion']:.0f}%.")
        L.append("- Por eso el control en vivo usa primero el tiempo presente del METAR (lo informa una persona o un sensor de lluvia) y la regla de temperatura y humedad sólo como apoyo.")
    L.append("\n## Fuentes\n")
    L.append("- Pronósticos pasados: [Open-Meteo](https://open-meteo.com/) Previous Runs API (CC BY 4.0).")
    L.append("- Mediciones horarias: Servicio Meteorológico Nacional, datos abiertos (CC BY 2.5 AR).")
    L.append("- Lluvia observada y tiempo presente: METAR de Córdoba Aero, archivo de Iowa Environmental Mesonet.")
    L.append("\n<details><summary>Registro del cálculo</summary>\n\n```\n" + "\n".join(LOG) + "\n```\n</details>\n")
    (OUT / "informe.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
