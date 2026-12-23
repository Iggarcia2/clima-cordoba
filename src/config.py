"""Configuración común: lugar, modelos, estaciones y fechas."""
from datetime import date

# Punto de referencia: estación SMN Córdoba Aero (Taravella)
LAT, LON = -31.31, -64.21
TZ = "America/Argentina/Cordoba"  # UTC-3, sin horario de verano
UTC_OFFSET_H = -3

# Período histórico a analizar
HIST_START = date(2024, 1, 1)
# Se entrena con todo lo anterior a esta fecha y se evalúa (sin trampa) desde acá
TEST_START = date(2026, 1, 1)

# Modelos de Open-Meteo con pronósticos pasados guardados (Previous Runs API)
MODELS = {
    "ecmwf_ifs025": "ECMWF IFS (Europa)",
    "ecmwf_aifs025_single": "ECMWF AIFS (IA europea)",
    "gfs_seamless": "GFS (EE.UU.)",
    "icon_seamless": "ICON (Alemania)",
    "gem_seamless": "GEM (Canadá)",
    "jma_seamless": "JMA (Japón)",
    "ukmo_seamless": "UKMO (Reino Unido)",
    "meteofrance_seamless": "Météo-France ARPEGE",
    "cma_grapes_global": "CMA GRAPES (China)",
}
LEADS = [1, 2, 3, 4, 5]  # días de anticipación

# Estaciones del SMN en la provincia (coordenadas aproximadas)
SMN_STATIONS = {
    "CORDOBA AERO": (-31.32, -64.21),
    "CORDOBA OBSERVATORIO": (-31.42, -64.20),
    "ESCUELA DE AVIACION MILITAR AERO": (-31.44, -64.28),
    "PILAR OBS.": (-31.67, -63.88),
    "RIO CUARTO AERO": (-33.12, -64.26),
    "VILLA DOLORES AERO": (-31.95, -65.13),
    "LABOULAYE": (-34.13, -63.37),
    "MARCOS JUAREZ AERO": (-32.70, -62.15),
    "VILLA MARIA DEL RIO SECO": (-29.90, -63.68),
    "VILLA DE MARIA DEL RIO SECO": (-29.90, -63.68),
}
REF_STATION = "CORDOBA AERO"
# Palabras para reconocer las estaciones de la provincia en el archivo del SMN
SMN_KEYWORDS = ["CORDOBA", "PILAR", "RIO CUARTO", "VILLA DOLORES", "LABOULAYE", "MARCOS JUAREZ",
                "VILLA MARIA", "AVIACION", "RIO TERCERO", "SAN FRANCISCO", "LA CUMBRE"]

# Aeropuertos con METAR (tiempo presente: lluvia, tormenta)
METAR_IDS = {"SACO": "Córdoba Aero", "SAOC": "Río Cuarto", "SAOD": "Villa Dolores",
             "SAOL": "Laboulaye", "SAOM": "Marcos Juárez"}

# Meteostat (WMO): 87344 Córdoba Aero
METEOSTAT_REF = "87344"

# Coordenadas aproximadas de las estaciones del "estado del tiempo" del SMN (para buscar la más cercana a cada lugar)
SMN_ESTADO_COORDS = {
    "CORDOBA": (-31.32, -64.21), "CORDOBA AERO": (-31.32, -64.21), "CORDOBA OBSERVATORIO": (-31.42, -64.20),
    "ESC. AVIACION MILITAR": (-31.44, -64.28), "PILAR OBS.": (-31.67, -63.88), "RIO CUARTO": (-33.12, -64.26),
    "VILLA DOLORES": (-31.95, -65.13), "LABOULAYE": (-34.13, -63.37), "MARCOS JUAREZ": (-32.70, -62.15),
    "VILLA MARIA DEL RIO SECO": (-29.90, -63.68), "RIO TERCERO": (-32.18, -64.11), "SAN FRANCISCO": (-31.43, -62.08),
    "LA CUMBRE": (-30.97, -64.49), "VILLA MARIA": (-32.41, -63.24),
}
METAR_COORDS = {"SACO": (-31.32, -64.21), "SAOC": (-33.09, -64.26), "SAOD": (-31.95, -65.14),
                "SAOL": (-34.14, -63.36), "SAOM": (-32.68, -62.16)}
