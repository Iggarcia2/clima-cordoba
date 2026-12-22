# clima-cordoba

Busca el mejor pronóstico posible para Córdoba combinando varios modelos gratuitos y abiertos.
En vez de confiar en un solo modelo, mira hacia atrás: compara lo que cada modelo pronosticó
con lo que realmente pasó, separado por tipo de día (calor, frente frío, tormenta de verano, etc.),
y le da más peso al que más veces acertó en esa situación.

Todo se calcula con código y se puede repetir con un solo comando.

## Cómo correrlo

```bash
pip install -r requirements.txt
python src/pipeline.py              # baja la historia, la normaliza y la analiza
python src/pipeline.py --sin-bajar  # sólo normaliza y analiza lo ya bajado
python src/live.py                  # pronóstico de hoy con los pesos aprendidos
```

En GitHub: pestaña **Actions** → **historia** → *Run workflow* (paso `todo`, `bajar` o `analizar`).
El flujo **vivo** corre solo cada 3 horas.

## Qué hace cada parte

| Archivo | Qué hace |
|---|---|
| `src/fetch_history.py` | Baja pronósticos pasados (Open-Meteo, 9 modelos, 1 a 5 días de anticipación) y observaciones (SMN horario, METAR, GHCNh) a `data/historia/` |
| `src/normalize.py` | Lee cada fuente en su formato y la pasa a un formato común en `data/normalizado/` |
| `src/analyze.py` | Clasifica cada día en una situación, mide el error de cada modelo, ajusta pesos y corrección de sesgo por situación con 2024-2025 y los prueba en 2026. Escribe `resultados/informe.md` y `resultados/pesos.json` |
| `src/live.py` | Baja los pronósticos actuales, clasifica cada día, aplica los pesos y escribe `salida/pronostico.json`; también `salida/lluvia_ahora.json` (¿está lloviendo en cada estación?, según METAR y el estado del tiempo del SMN) |
| `src/build_site.py` | Arma la página para publicar (`sitio/`) |
| `app/` | La app web (HTML, CSS y JS sin compilar, manifest e íconos) |
| `src/common.py` | Situaciones, cálculo diario y consenso entre modelos, compartido por el análisis y el vivo |
| `docs/fuentes.md` | Formato de cada fuente y lo que no se pudo usar |

## La app

`app/` es una página web que se instala en el iPhone (Safari → Compartir → Agregar a inicio) y en la compu
(Chrome o Edge → ícono de instalar en la barra de direcciones). Muestra:

- Ahora: temperatura medida en el aeropuerto, máxima y mínima combinadas, y si llueve en la ciudad
  (estaciones del SMN y METAR, y el radar si cubre Córdoba en ese momento).
- Aviso cuando el pronóstico por hora da 50% o más en las próximas 12 horas, o cuando el radar ve lluvia acercándose a menos de 40 km.
- Por hora (48 h) y próximos días, con el pronóstico combinado.
- Mapa con el radar de RainViewer (datos del SMN) de las últimas 2 horas y, si el radar de Córdoba no llega, las nubes del satélite GOES (NASA GIBS).

`python src/build_site.py` arma `sitio/` (la app + los últimos `salida/*.json` en `sitio/datos/`).
El flujo **pagina** la publica en GitHub Pages después de cada corrida de **vivo**, pero sólo si el repositorio es público.
Con el repositorio privado se puede publicar gratis en Cloudflare Pages: conectar este repositorio, comando de build
`python3 src/build_site.py`, carpeta de salida `sitio`.

## Resultados

Ver [`resultados/informe.md`](resultados/informe.md).

## Fuentes y licencias

- Pronósticos: [Open-Meteo](https://open-meteo.com/) (CC BY 4.0), que reúne ECMWF, GFS, ICON, GEM, JMA, UKMO, Météo-France y CMA.
- Observaciones: Servicio Meteorológico Nacional, datos abiertos (CC BY 2.5 AR).
- Tiempo presente: METAR vía Iowa Environmental Mesonet y aviationweather.gov.
- Lluvia en mm: NOAA GHCNh.
- Radar en la app: RainViewer (datos SMN). Satélite: NASA GIBS / NOAA GOES. Mapa: © OpenStreetMap.
