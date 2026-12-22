# Fuentes y sus formatos

Cada fuente llega en un formato distinto. `src/fetch_history.py` la baja tal cual (o casi) a `data/historia/`,
y `src/normalize.py` la pasa al formato común de `data/normalizado/`. Todo se calcula con código; nada a mano.

## Pronósticos

**Open-Meteo, Previous Runs API** (`openmeteo_<modelo>.csv.gz`)
- Pedido: `https://previous-runs-api.open-meteo.com/v1/forecast?latitude=-31.31&longitude=-64.21&hourly=temperature_2m_previous_day1,...&models=<modelo>&wind_speed_unit=ms&timezone=GMT`
- Respuesta JSON: `hourly.time` (horas UTC) y una lista por variable. `temperature_2m_previous_dayN` es la temperatura
  de esa hora según la corrida del modelo de N días antes, o sea, un pronóstico hecho con N días de anticipación.
- Variables: temperatura a 2 m (°C), lluvia de la hora anterior (mm), viento a 10 m (m/s), CAPE (J/kg, sólo GFS,
  para reconocer días de tormenta).
- Modelos: ECMWF IFS, ECMWF AIFS, GFS, ICON, GEM, JMA, UKMO, Météo-France ARPEGE, CMA GRAPES. La mayoría tiene
  historia desde mediados de 2024; AIFS desde más tarde.
- Licencia: CC BY 4.0.

**Open-Meteo, Forecast API** (en vivo, `src/live.py`): mismo formato, con los pronósticos actuales.

**WRF-SMN** (`s3://smn-ar-wrf`, AWS Open Data): netCDF por hora de pronóstico, grilla de 4 km (1249 × 999),
variables `T2`, `PP` (acumulada), `magViento10`, `HR2`. Córdoba Aero es la celda y=727, x=518.
`src/rangefile.py` lee sólo esa celda por partes (unos 16 MB de 36 MB por archivo). Todavía no entra en la
comparación: bajar un año de corridas son decenas de GB. Queda como próximo paso.

## Observaciones

**SMN, datos horarios** (`smn_horario.csv.gz`)
- Pedido: `https://ssl.smn.gob.ar/dpd/descarga_opendata.php?file=observaciones/datohorarioAAAAMMDD.txt`
- Texto de ancho fijo, una fila por estación y hora: `FECHA (DDMMAAAA) HORA (hora oficial, UTC-3) TEMP (°C)
  HUM (%) PNM (hPa) DD (dirección, grados) FF (km/h) NOMBRE`. No trae lluvia.
- Hay archivos desde por lo menos 2024. Se guardan sólo las estaciones de la provincia de Córdoba.
- Licencia: CC BY 2.5 AR (citar al SMN).

**SMN, estado del tiempo** (en vivo, `src/live.py`)
- Pedido: `https://ssl.smn.gob.ar/dpd/zipopendata.php?dato=tiepre` (zip con un .txt).
- Una fila por estación, separada por `;`: `nombre;fecha;hora;estado (texto, p. ej. "Nublado con lluvia");visibilidad;temperatura;sensación;humedad;viento;presión`.
- Se actualiza cada hora y sirve para saber si está lloviendo ahora en 9 estaciones de la provincia.
  El archivo horario (`datohorario`) llega con atraso, así que para "ahora" se usa éste y el METAR.

**METAR, archivo de Iowa Environmental Mesonet** (`metar_<OACI>.csv.gz`)
- Pedido: `https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=SACO&data=tmpc&data=relh&data=sknt&data=gust&data=wxcodes&...`
- CSV: `station,valid (UTC),tmpc,relh,sknt (nudos),gust,wxcodes`. `wxcodes` es el tiempo presente del parte:
  `RA` lluvia, `DZ` llovizna, `SH` chaparrón, `TS` tormenta, `VC` en las inmediaciones, `RE` reciente.
- Es la única fuente abierta con "está lloviendo / no está lloviendo" hora por hora y con historia.
- Aeropuertos: SACO Córdoba, SAOC Río Cuarto, SAOD Villa Dolores, SAOL Laboulaye, SAOM Marcos Juárez.
- En vivo se usa `https://aviationweather.gov/api/data/metar` (JSON con `rawOb`).

**GHCNh (NOAA)** (`ghcnh_ARI0000SACO.psv.gz`): horario, separado por `|`, con columna `precipitation` (mm).
Se usa para lluvia en milímetros donde existe.

## Lo que no se pudo usar

- **Red Meteorológica de Córdoba / OHMC** (~380 estaciones): el visor público no ofrece descarga ni una API abierta
  (la API de su visor responde 403 a pedidos de afuera). Habría que pedir acceso al OHMC.
- **Meteostat**: para Córdoba Aero casi toda la lluvia que publica sale de un modelo (MOSMIX), no de una medición,
  así que no sirve como verdad.
- **GHCN-Daily**: Córdoba Aero tiene muy pocos días con lluvia cargada desde 2024.
