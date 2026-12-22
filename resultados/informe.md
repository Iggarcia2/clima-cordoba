# Qué modelo acierta más en Córdoba

Pronósticos pasados de 9 modelos (Open-Meteo) contra lo medido en Córdoba Aero (SMN). Los pesos se ajustan con los días anteriores al 01/01/2026 y los resultados de abajo se miden en los días posteriores, que el ajuste nunca vio.

Error medio = cuántos grados (o m/s) se equivoca en promedio. Menos es mejor.


## Temperatura máxima (°C)

| Anticipación | Mejor modelo solo | Error | Promedio simple | Mezcla general | Mezcla por situación | Mejora vs mejor modelo |
|---|---|---|---|---|---|---|
| 1 día | ECMWF AIFS (IA europea) | 1.16 | 1.18 | 1.07 | 1.05 | 9% |
| 2 días | ECMWF AIFS (IA europea) | 1.26 | 1.32 | 1.20 | 1.19 | 6% |
| 3 días | ECMWF AIFS (IA europea) | 1.32 | 1.41 | 1.28 | 1.28 | 3% |
| 4 días | ECMWF AIFS (IA europea) | 1.46 | 1.54 | 1.37 | 1.43 | 3% |
| 5 días | ECMWF AIFS (IA europea) | 1.70 | 1.72 | 1.69 | 1.66 | 2% |

Error de cada modelo a 1 día: ECMWF AIFS (IA europea) 1.16, ECMWF IFS (Europa) 1.42, GEM (Canadá) 1.51, UKMO (Reino Unido) 1.54, ICON (Alemania) 1.55, Météo-France ARPEGE 1.77, CMA GRAPES (China) 1.86, GFS (EE.UU.) 1.98, JMA (Japón) 2.22

| Situación (1 día) | Días de prueba | Mejor modelo | Su error | Error de la mezcla |
|---|---|---|---|---|
| Tormenta de verano (oct-mar, lluvia + mucha energía para tormentas) | 16 | Météo-France ARPEGE | 1.67 | 1.72 |
| Día de lluvia (la mayoría de los modelos da 2 mm o más) | 63 | ECMWF AIFS (IA europea) | 1.05 | 1.11 |
| Entrada de frente frío (la máxima baja 5 °C o más) | 14 | ICON (Alemania) | 1.66 | 1.39 |
| Frío o helada (mínima de 3 °C o menos) | 10 | ECMWF AIFS (IA europea) | 0.61 | 0.80 |
| Día común de la época cálida (oct-mar) | 100 | ECMWF AIFS (IA europea) | 1.06 | 0.82 |
| Día común de la época fría (abr-sep) | 139 | ECMWF AIFS (IA europea) | 1.06 | 1.07 |

## Temperatura mínima (°C)

| Anticipación | Mejor modelo solo | Error | Promedio simple | Mezcla general | Mezcla por situación | Mejora vs mejor modelo |
|---|---|---|---|---|---|---|
| 1 día | GEM (Canadá) | 1.52 | 2.43 | 1.22 | 1.22 | 20% |
| 2 días | GEM (Canadá) | 1.59 | 2.51 | 1.25 | 1.25 | 22% |
| 3 días | GEM (Canadá) | 1.68 | 2.58 | 1.33 | 1.36 | 19% |
| 4 días | GEM (Canadá) | 1.82 | 2.55 | 1.41 | 1.44 | 21% |
| 5 días | GEM (Canadá) | 1.87 | 2.52 | 1.50 | 1.53 | 18% |

Error de cada modelo a 1 día: GEM (Canadá) 1.52, ICON (Alemania) 1.78, UKMO (Reino Unido) 1.92, ECMWF IFS (Europa) 2.25, ECMWF AIFS (IA europea) 2.41, CMA GRAPES (China) 3.17, Météo-France ARPEGE 3.23, JMA (Japón) 3.73, GFS (EE.UU.) 4.05

| Situación (1 día) | Días de prueba | Mejor modelo | Su error | Error de la mezcla |
|---|---|---|---|---|
| Tormenta de verano (oct-mar, lluvia + mucha energía para tormentas) | 16 | GEM (Canadá) | 1.29 | 0.96 |
| Día de lluvia (la mayoría de los modelos da 2 mm o más) | 63 | GEM (Canadá) | 1.32 | 0.93 |
| Entrada de frente frío (la máxima baja 5 °C o más) | 14 | GEM (Canadá) | 1.41 | 1.03 |
| Frío o helada (mínima de 3 °C o menos) | 10 | GEM (Canadá) | 1.91 | 1.74 |
| Día común de la época cálida (oct-mar) | 100 | ICON (Alemania) | 1.50 | 0.99 |
| Día común de la época fría (abr-sep) | 139 | GEM (Canadá) | 1.58 | 1.52 |

## Viento medio del día (m/s)

| Anticipación | Mejor modelo solo | Error | Promedio simple | Mezcla general | Mezcla por situación | Mejora vs mejor modelo |
|---|---|---|---|---|---|---|
| 1 día | UKMO (Reino Unido) | 0.53 | 0.67 | 0.45 | 0.44 | 16% |
| 2 días | UKMO (Reino Unido) | 0.58 | 0.69 | 0.48 | 0.47 | 19% |
| 3 días | GEM (Canadá) | 0.62 | 0.72 | 0.51 | 0.50 | 20% |
| 4 días | GEM (Canadá) | 0.67 | 0.75 | 0.54 | 0.54 | 20% |
| 5 días | GEM (Canadá) | 0.77 | 0.87 | 0.62 | 0.61 | 21% |

Error de cada modelo a 1 día: UKMO (Reino Unido) 0.53, GEM (Canadá) 0.53, GFS (EE.UU.) 0.62, CMA GRAPES (China) 0.65, ICON (Alemania) 0.80, ECMWF IFS (Europa) 0.88, Météo-France ARPEGE 1.11, JMA (Japón) 1.16, ECMWF AIFS (IA europea) 1.23

| Situación (1 día) | Días de prueba | Mejor modelo | Su error | Error de la mezcla |
|---|---|---|---|---|
| Tormenta de verano (oct-mar, lluvia + mucha energía para tormentas) | 16 | UKMO (Reino Unido) | 0.68 | 0.59 |
| Día de lluvia (la mayoría de los modelos da 2 mm o más) | 63 | UKMO (Reino Unido) | 0.53 | 0.45 |
| Entrada de frente frío (la máxima baja 5 °C o más) | 14 | GFS (EE.UU.) | 0.55 | 0.48 |
| Frío o helada (mínima de 3 °C o menos) | 10 | UKMO (Reino Unido) | 0.33 | 0.33 |
| Día común de la época cálida (oct-mar) | 100 | UKMO (Reino Unido) | 0.55 | 0.50 |
| Día común de la época fría (abr-sep) | 139 | GEM (Canadá) | 0.45 | 0.39 |

## ¿Llueve o no llueve? (lluvia observada en el METAR de Córdoba Aero)

| Anticipación | Mejor modelo solo | Aciertos | Lluvias detectadas | Falsas alarmas | Mezcla por situación: aciertos / detectadas / falsas alarmas |
|---|---|---|---|---|---|
| 1 día | ECMWF AIFS (IA europea) | 86% | 89% | 24% | 86% / 80% / 19% |
| 2 días | ECMWF AIFS (IA europea) | 84% | 89% | 26% | 84% / 88% / 27% |
| 3 días | ECMWF AIFS (IA europea) | 84% | 91% | 28% | 80% / 79% / 29% |
| 4 días | ECMWF AIFS (IA europea) | 81% | 88% | 30% | 80% / 76% / 29% |
| 5 días | ECMWF AIFS (IA europea) | 79% | 89% | 34% | 79% / 73% / 30% |

## Situaciones definidas

Cada día se clasifica con lo que dicen los propios pronósticos (la mediana de los modelos), así que se puede saber antes de que pase.

| Situación | Días en la historia |
|---|---|
| Tormenta de verano (oct-mar, lluvia + mucha energía para tormentas) | 58 |
| Día de lluvia (la mayoría de los modelos da 2 mm o más) | 163 |
| Entrada de frente frío (la máxima baja 5 °C o más) | 54 |
| Calor fuerte (máxima de 34 °C o más) | 47 |
| Frío o helada (mínima de 3 °C o menos) | 48 |
| Día ventoso (viento medio de 4,5 m/s o más, unos 16 km/h) | 22 |
| Día común de la época cálida (oct-mar) | 293 |
| Día común de la época fría (abr-sep) | 399 |

## Qué modelo tuvo razón más veces (a 1 día, toda la historia)


**Temperatura máxima (°C)** (% de días que fue el que menos se equivocó)
- Tormenta de verano (oct-mar, lluvia + mucha energía para tormentas): Météo-France ARPEGE 22%, ICON (Alemania) 19%, JMA (Japón) 16%
- Día de lluvia (la mayoría de los modelos da 2 mm o más): ECMWF AIFS (IA europea) 19%, Météo-France ARPEGE 15%, ECMWF IFS (Europa) 14%
- Entrada de frente frío (la máxima baja 5 °C o más): GFS (EE.UU.) 17%, ICON (Alemania) 15%, GEM (Canadá) 13%
- Calor fuerte (máxima de 34 °C o más): CMA GRAPES (China) 22%, ECMWF IFS (Europa) 22%, ICON (Alemania) 15%
- Frío o helada (mínima de 3 °C o menos): GFS (EE.UU.) 31%, Météo-France ARPEGE 29%, ECMWF AIFS (IA europea) 19%
- Día ventoso (viento medio de 4,5 m/s o más, unos 16 km/h): GFS (EE.UU.) 36%, Météo-France ARPEGE 23%, GEM (Canadá) 14%
- Día común de la época cálida (oct-mar): GEM (Canadá) 18%, ICON (Alemania) 18%, CMA GRAPES (China) 13%
- Día común de la época fría (abr-sep): ICON (Alemania) 18%, Météo-France ARPEGE 18%, GFS (EE.UU.) 17%

**Temperatura mínima (°C)** (% de días que fue el que menos se equivocó)
- Tormenta de verano (oct-mar, lluvia + mucha energía para tormentas): GEM (Canadá) 36%, GFS (EE.UU.) 14%, ICON (Alemania) 14%
- Día de lluvia (la mayoría de los modelos da 2 mm o más): GEM (Canadá) 36%, ICON (Alemania) 16%, UKMO (Reino Unido) 11%
- Entrada de frente frío (la máxima baja 5 °C o más): GEM (Canadá) 53%, CMA GRAPES (China) 13%, ICON (Alemania) 11%
- Calor fuerte (máxima de 34 °C o más): GEM (Canadá) 35%, ICON (Alemania) 28%, ECMWF IFS (Europa) 17%
- Frío o helada (mínima de 3 °C o menos): GEM (Canadá) 60%, ICON (Alemania) 10%, JMA (Japón) 8%
- Día ventoso (viento medio de 4,5 m/s o más, unos 16 km/h): GEM (Canadá) 55%, ICON (Alemania) 23%, ECMWF AIFS (IA europea) 14%
- Día común de la época cálida (oct-mar): GEM (Canadá) 40%, ICON (Alemania) 22%, UKMO (Reino Unido) 14%
- Día común de la época fría (abr-sep): GEM (Canadá) 42%, ICON (Alemania) 22%, JMA (Japón) 10%

**Viento medio del día (m/s)** (% de días que fue el que menos se equivocó)
- Tormenta de verano (oct-mar, lluvia + mucha energía para tormentas): CMA GRAPES (China) 34%, GEM (Canadá) 24%, GFS (EE.UU.) 16%
- Día de lluvia (la mayoría de los modelos da 2 mm o más): GEM (Canadá) 19%, ICON (Alemania) 18%, CMA GRAPES (China) 15%
- Entrada de frente frío (la máxima baja 5 °C o más): GEM (Canadá) 40%, GFS (EE.UU.) 23%, CMA GRAPES (China) 15%
- Calor fuerte (máxima de 34 °C o más): CMA GRAPES (China) 30%, GEM (Canadá) 20%, GFS (EE.UU.) 15%
- Frío o helada (mínima de 3 °C o menos): GEM (Canadá) 46%, ICON (Alemania) 23%, CMA GRAPES (China) 17%
- Día ventoso (viento medio de 4,5 m/s o más, unos 16 km/h): GEM (Canadá) 64%, GFS (EE.UU.) 14%, CMA GRAPES (China) 9%
- Día común de la época cálida (oct-mar): GEM (Canadá) 24%, CMA GRAPES (China) 23%, ICON (Alemania) 19%
- Día común de la época fría (abr-sep): GEM (Canadá) 32%, CMA GRAPES (China) 21%, ICON (Alemania) 14%

**Lluvia del día (mm)** (% de días que acertó si llovía o no)
- Tormenta de verano (oct-mar, lluvia + mucha energía para tormentas): GFS (EE.UU.) 83%, JMA (Japón) 83%, ICON (Alemania) 81%
- Día de lluvia (la mayoría de los modelos da 2 mm o más): ECMWF IFS (Europa) 83%, GEM (Canadá) 79%, JMA (Japón) 75%
- Entrada de frente frío (la máxima baja 5 °C o más): ECMWF IFS (Europa) 80%, GFS (EE.UU.) 78%, ICON (Alemania) 76%
- Calor fuerte (máxima de 34 °C o más): GFS (EE.UU.) 89%, JMA (Japón) 85%, Météo-France ARPEGE 85%
- Frío o helada (mínima de 3 °C o menos): GEM (Canadá) 98%, GFS (EE.UU.) 98%, JMA (Japón) 98%
- Día ventoso (viento medio de 4,5 m/s o más, unos 16 km/h): ECMWF IFS (Europa) 95%, GFS (EE.UU.) 95%, ICON (Alemania) 95%
- Día común de la época cálida (oct-mar): JMA (Japón) 81%, ICON (Alemania) 79%, GEM (Canadá) 78%
- Día común de la época fría (abr-sep): GEM (Canadá) 87%, ECMWF IFS (Europa) 85%, GFS (EE.UU.) 85%

## ¿Está lloviendo ahora? Usando sólo temperatura y humedad de las estaciones

Se probaron todas las combinaciones de baja de temperatura, suba de humedad y humedad mínima, con 2024-2025, y se midió la mejor en 2026 contra el tiempo presente del METAR. La mejor regla quedó así: la humedad está en 95% o más.

- En el aeropuerto: cuando la regla dice lluvia, llueve el 34% de las veces; detecta el 58% de las horas con lluvia.
- Lluvia en el aeropuerto o tormenta cerca, mirando 2 estaciones de la ciudad: acierta el 34% de las veces que avisa y detecta el 56%.
- Por eso el control en vivo usa primero el tiempo presente del METAR (lo informa una persona o un sensor de lluvia) y la regla de temperatura y humedad sólo como apoyo.

## Fuentes

- Pronósticos pasados: [Open-Meteo](https://open-meteo.com/) Previous Runs API (CC BY 4.0).
- Mediciones horarias: Servicio Meteorológico Nacional, datos abiertos (CC BY 2.5 AR).
- Lluvia observada y tiempo presente: METAR de Córdoba Aero, archivo de Iowa Environmental Mesonet.

<details><summary>Registro del cálculo</summary>

```
ECMWF IFS (Europa): 1050 días con pronóstico a 1 día (desde 2024-02-04)
ECMWF AIFS (IA europea): 670 días con pronóstico a 1 día (desde 2025-02-18)
GFS (EE.UU.): 1065 días con pronóstico a 1 día (desde 2024-01-20)
ICON (Alemania): 1061 días con pronóstico a 1 día (desde 2024-01-20)
GEM (Canadá): 1060 días con pronóstico a 1 día (desde 2024-01-20)
JMA (Japón): 1084 días con pronóstico a 1 día (desde 2024-01-01)
UKMO (Reino Unido): 666 días con pronóstico a 1 día (desde 2024-08-09)
Météo-France ARPEGE: 1061 días con pronóstico a 1 día (desde 2024-01-20)
CMA GRAPES (China): 989 días con pronóstico a 1 día (desde 2024-01-20)
Observaciones SMN Córdoba Aero: 1079 días
METAR Córdoba Aero: 1085 días, llovió en 334
GHCNh: 241 días con lluvia medida en mm
```
</details>
