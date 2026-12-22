"""Baja la historia: pronósticos pasados de cada modelo y mediciones reales.

Uso: python src/fetch_history.py [--hasta AAAA-MM-DD]
Guarda en data/historia/.
"""
import argparse
import csv
import gzip
import io
import json
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import config as C

OUT = Path(__file__).resolve().parent.parent / "data" / "historia"
UA = {"User-Agent": "clima-cordoba/1.0 (github.com/Iggarcia2/clima-cordoba)"}


def get(url, tries=4, timeout=120):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:
            if i == tries - 1:
                raise
            time.sleep(5 * (i + 1))


# ---------- Open-Meteo: pronósticos pasados con su anticipación ----------
OM_VARS = ["temperature_2m", "precipitation", "wind_speed_10m"]


def fetch_openmeteo(hasta, only=None):
    for model in C.MODELS:
        if only and model not in only:
            continue
        path = OUT / f"openmeteo_{model}.csv.gz"
        cols = [f"{v}_previous_day{l}" for v in OM_VARS for l in C.LEADS]
        if model == "gfs_seamless":
            cols += [f"cape_previous_day{l}" for l in C.LEADS]
        rows = {}
        start = C.HIST_START
        while start <= hasta:
            qm = ((start.month - 1) // 3 + 1) * 3  # último mes del trimestre
            nxt = date(start.year + (qm == 12), qm % 12 + 1, 1)
            end = min(nxt - timedelta(days=1), hasta)
            url = ("https://previous-runs-api.open-meteo.com/v1/forecast"
                   f"?latitude={C.LAT}&longitude={C.LON}&start_date={start}&end_date={end}"
                   f"&hourly={','.join(cols)}&models={model}&wind_speed_unit=ms&timezone=GMT")
            d = None
            for attempt in range(8):
                try:
                    d = json.loads(get(url))
                    break
                except Exception as e:
                    print(f"  {model} {start}: reintento {attempt+1} ({e})", flush=True)
                    time.sleep(20 * (attempt + 1))
            try:
                hr = d["hourly"]
                keys = [k for k in hr if k != "time"]
                for i, t in enumerate(hr["time"]):
                    rows.setdefault(t, {})
                    for k in keys:
                        base = k.replace(f"_{model}", "")
                        rows[t][base] = hr[k][i]
            except Exception as e:
                print(f"  {model} {start}..{end}: error {e}", flush=True)
            start = end + timedelta(days=1)
            time.sleep(2)
        with gzip.open(path, "wt", newline="") as f:
            w = csv.writer(f)
            w.writerow(["time_utc"] + cols)
            for t in sorted(rows):
                w.writerow([t] + ["" if rows[t].get(c) is None else rows[t].get(c) for c in cols])
        n = sum(1 for t in rows if rows[t].get(cols[0]) is not None)
        print(f"Open-Meteo {model}: {len(rows)} horas, {n} con dato", flush=True)


# ---------- SMN: datos horarios de estaciones ----------
def parse_datohorario(text):
    out = []
    for line in text.splitlines():
        if len(line) < 20 or not line[:8].isdigit():
            continue
        name = line[43:].strip() if len(line) > 43 else ""
        toks = line.split()
        vals = None
        if len(toks) >= 8:
            try:
                vals = [toks[0], int(toks[1])] + [float(x) for x in toks[2:7]]
                name = " ".join(toks[7:])
            except ValueError:
                vals = None
        if vals is None:  # algún dato faltante: cortar por columnas fijas
            def num(a, b):
                s = line[a:b].strip()
                try:
                    return float(s)
                except ValueError:
                    return None
            try:
                vals = [line[0:8], int(line[8:14]), num(14, 20), num(20, 25), num(25, 33), num(33, 38), num(38, 43)]
            except ValueError:
                continue
        if not any(k in name.upper() for k in C.SMN_KEYWORDS):
            continue
        f = vals[0]
        out.append({"fecha": f"{f[4:8]}-{f[2:4]}-{f[0:2]}", "hora_local": vals[1], "estacion": name.upper(),
                    "temp": vals[2], "hum": vals[3], "pnm": vals[4], "dir": vals[5], "vel_kmh": vals[6]})
    return out


def fetch_smn_day(d):
    url = f"https://ssl.smn.gob.ar/dpd/descarga_opendata.php?file=observaciones/datohorario{d:%Y%m%d}.txt"
    try:
        raw = get(url, tries=3, timeout=60)
        return parse_datohorario(raw.decode("latin-1"))
    except Exception as e:
        print(f"  SMN {d}: {e}", flush=True)
        return []


def fetch_smn(hasta):
    days = [C.HIST_START + timedelta(days=i) for i in range((hasta - C.HIST_START).days + 1)]
    allrows, names = [], set()
    with ThreadPoolExecutor(4) as ex:
        for rows in ex.map(fetch_smn_day, days):
            allrows += rows
    for r in allrows:
        names.add(r["estacion"])
    with gzip.open(OUT / "smn_horario.csv.gz", "wt", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(allrows[0].keys()))
        w.writeheader()
        w.writerows(allrows)
    print(f"SMN: {len(allrows)} registros horarios, estaciones: {sorted(names)}", flush=True)


# ---------- GHCNh (NOAA): observaciones horarias con lluvia medida ----------
def fetch_ghcnh(hasta):
    for sid in ["ARI0000SACO"]:
        parts = []
        for y in range(C.HIST_START.year, hasta.year + 1):
            url = ("https://www.ncei.noaa.gov/oa/global-historical-climatology-network/hourly/access/"
                   f"by-year/{y}/psv/GHCNh_{sid}_{y}.psv")
            try:
                txt = get(url).decode("utf-8", "replace")
                parts.append(txt if not parts else txt.split("\n", 1)[1])
                print(f"GHCNh {sid} {y}: {txt.count(chr(10))} filas", flush=True)
            except Exception as e:
                print(f"  GHCNh {sid} {y}: {e}", flush=True)
        if parts:
            with gzip.open(OUT / f"ghcnh_{sid}.psv.gz", "wt") as f:
                f.write("".join(parts))


# ---------- METAR (archivo de Iowa State, IEM): tiempo presente hora por hora ----------
def fetch_metar(hasta):
    for icao in C.METAR_IDS:
        a, b = C.HIST_START, hasta + timedelta(days=1)
        url = ("https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?"
               f"station={icao}&data=tmpc&data=relh&data=sknt&data=gust&data=wxcodes"
               f"&year1={a.year}&month1={a.month}&day1={a.day}&year2={b.year}&month2={b.month}&day2={b.day}"
               "&tz=Etc/UTC&format=onlycomma&missing=empty&trace=T")
        try:
            txt = get(url, timeout=600).decode()
            with gzip.open(OUT / f"metar_{icao}.csv.gz", "wt") as f:
                f.write(txt)
            print(f"METAR {icao}: {txt.count(chr(10))} reportes", flush=True)
        except Exception as e:
            print(f"  METAR {icao}: {e}", flush=True)
        time.sleep(5)


# ---------- Meteostat: lluvia medida y tiempo presente (METAR/SYNOP) ----------
def fetch_meteostat(hasta):
    for st in ["87344", "87345", "87328", "87453", "87467", "87534", "87349"]:
        parts = []
        for y in range(C.HIST_START.year, hasta.year + 1):
            try:
                raw = gzip.decompress(get(f"https://data.meteostat.net/hourly/{y}/{st}.csv.gz"))
                txt = raw.decode()
                parts.append(txt if not parts else txt.split("\n", 1)[1])
            except Exception as e:
                print(f"  Meteostat {st} {y}: {e}", flush=True)
        if parts:
            with gzip.open(OUT / f"meteostat_{st}.csv.gz", "wt") as f:
                f.write("".join(parts))
            print(f"Meteostat {st}: ok", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--hasta", default=str(date.today() - timedelta(days=2)))
    ap.add_argument("--solo", default="openmeteo,smn,ghcnh,metar")
    ap.add_argument("--modelos", default="", help="lista separada por comas; vacío = todos")
    a = ap.parse_args()
    hasta = date.fromisoformat(a.hasta)
    OUT.mkdir(parents=True, exist_ok=True)
    if "meteostat" in a.solo:
        fetch_meteostat(hasta)
    if "ghcnh" in a.solo:
        fetch_ghcnh(hasta)
    if "metar" in a.solo:
        fetch_metar(hasta)
    if "smn" in a.solo:
        fetch_smn(hasta)
    if "openmeteo" in a.solo:
        fetch_openmeteo(hasta, [m for m in a.modelos.split(",") if m] or None)
