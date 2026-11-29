# Diccionario de datos — Biodiversity Guard

Fuente: `data/raw/Master_Dataset_ANP_Final_ML.csv` · **1298 registros**, **25 variables**, **31 ANP**, periodo 2019-01 a 2023-12.

Unidad de observación: **una ANP en un mes determinado**. Estadísticas calculadas sobre el dataset real (sin valores faltantes ni duplicados).

## 1. Variables del dataset original

| Variable | Tipo | No nulos | % nulos | Rango / valores | Descripción |
|---|---|---|---|---|---|
| `anp_codi` | object | 1298 | 0.0% | 31 valores: BP01, BP02, BP04, PN01, PN02… | Código único del Área Natural Protegida (ej. BP01). |
| `ANP` | object | 1298 | 0.0% | 31 valores: AIRO PAI, ALLPAHUAYO MISHANA, ALTO MAYO, ALTO PURÚS, AMARAKAERI… | Nombre del Área Natural Protegida. |
| `CATEGORIA` | object | 1298 | 0.0% | 6 valores: BOSQUE DE PROTECCIÓN, PARQUE NACIONAL, RESERVA COMUNAL, RESERVA NACIONAL, SANTUARIO HISTÓRICO… | Categoría del ANP (Parque Nacional, Reserva Comunal, etc.). |
| `FECHA` | object | 1298 | 0.0% | 60 valores: 2019-01-01, 2019-02-01, 2019-03-01, 2019-04-01, 2019-05-01… | Mes de observación (primer día del mes). |
| `ANIO_REPORTE` | int64 | 1298 | 0.0% | 2019.00 – 2023.00 (media 2021.03) | Año del reporte. |
| `MES_IMAG` | int64 | 1298 | 0.0% | 1.00 – 12.00 (media 6.55) | Mes de la observación satelital (1–12). |
| `AREA_DEFO_TOTAL` | float64 | 1298 | 0.0% | 0.11 – 39.43 (media 9.72) | Hectáreas deforestadas totales detectadas en el mes. |
| `NUM_EVENTOS` | int64 | 1298 | 0.0% | 1.00 – 3.00 (media 1.94) | Número de eventos de deforestación detectados en el mes. |
| `CAUSA_PREDOMINANTE` | object | 1298 | 0.0% | 4 valores: AGRICULTURA, INFRAESTRUCTURA, MINERIA ILEGAL, TALA ILEGAL | Causa principal de la deforestación del mes. |
| `AGRICULTURA_HA` | float64 | 1298 | 0.0% | 0.00 – 29.70 (media 2.39) | Hectáreas deforestadas atribuidas a agricultura. |
| `INFRAESTRUCTURA_HA` | float64 | 1298 | 0.0% | 0.00 – 25.23 (media 2.47) | Hectáreas deforestadas atribuidas a infraestructura. |
| `MINERIA ILEGAL_HA` | float64 | 1298 | 0.0% | 0.00 – 27.88 (media 2.33) | Hectáreas deforestadas atribuidas a minería ilegal. |
| `TALA ILEGAL_HA` | float64 | 1298 | 0.0% | 0.00 – 30.35 (media 2.53) | Hectáreas deforestadas atribuidas a tala ilegal. |
| `TEMP_MEDIA` | float64 | 1298 | 0.0% | 23.59 – 33.35 (media 28.25) | Temperatura media mensual (°C). |
| `HR_MEDIA` | float64 | 1298 | 0.0% | 63.53 – 97.90 (media 80.47) | Humedad relativa media mensual (%). |
| `PRECIPITACION_MENSUAL` | float64 | 1298 | 0.0% | 21.87 – 487.68 (media 195.89) | Precipitación acumulada del mes (mm). |
| `COBERTURA_BOSQUE_HA` | float64 | 1298 | 0.0% | 4326.89 – 2509995.19 (media 487859.28) | Hectáreas de cobertura de bosque del ANP. |
| `PERDIDA_BOSQUE_MES_ANTERIOR_HA` | float64 | 1298 | 0.0% | 0.20 – 17.99 (media 6.27) | Pérdida de bosque registrada el mes anterior (ha). |
| `PERDIDA_ACUMULADA_12M_HA` | float64 | 1298 | 0.0% | 20.27 – 109.94 (media 69.29) | Pérdida de bosque acumulada en los últimos 12 meses (ha). |
| `PCT_BOSQUE_RESTANTE` | float64 | 1298 | 0.0% | 92.06 – 100.00 (media 99.81) | Porcentaje de bosque restante respecto a la cobertura base. |
| `POBLACION_CERCANA` | int64 | 1298 | 0.0% | 5266.00 – 521819.00 (media 61335.95) | Población cercana al ANP (habitantes). |
| `DENSIDAD_POBLACIONAL_HAB_KM2` | float64 | 1298 | 0.0% | 0.67 – 66.44 (media 7.81) | Densidad poblacional (hab/km²). |
| `DISTANCIA_VIAS_ACCESO_KM` | float64 | 1298 | 0.0% | 0.66 – 104.87 (media 32.93) | Distancia a las vías de acceso más cercanas (km). |
| `DISTANCIA_CENTRO_POBLADO_KM` | float64 | 1298 | 0.0% | 3.00 – 120.00 (media 36.48) | Distancia al centro poblado más cercano (km). |
| `NIVEL_RIESGO` | object | 1298 | 0.0% | 4 valores: ALTO, BAJO, CRÍTICO, MODERADO | Nivel de riesgo de incursión ilegal. **Variable objetivo del Frente 2** (BAJO / MODERADO / ALTO / CRÍTICO). |

## 2. Variables derivadas (feature engineering)

Construidas en los notebooks de modelado y en `src/entrenar_modelos_finales.py` sobre el panel de 20 ANP con 60 meses completos.

| Variable | Definición | Usada en |
|---|---|---|
| `ILEGAL_HA` | Suma de `MINERIA ILEGAL_HA` + `TALA ILEGAL_HA` del mes. | F1 y F2 |
| `AREA_MES_ANTERIOR` | `AREA_DEFO_TOTAL` del mes anterior consecutivo de la misma ANP. | F1 y F2 |
| `AREA_PROM_3M` | Promedio de `AREA_DEFO_TOTAL` del mes y los 2 meses previos consecutivos. | F1 |
| `SECA_MES_ACTUAL` | 1 si el mes actual pertenece a la temporada seca (mayo–octubre); 0 si no. | F1 y F2 |
| `SECA_MES_SIGUIENTE` | 1 si el mes siguiente pertenece a la temporada seca; 0 si no. | F1 |
| `AREA_DEFO_MES_SIGUIENTE` | Deforestación (ha) del mes siguiente. **Variable objetivo del Frente 1.** | F1 |
| `FECHA_OBJETIVO_F1` | Mes calendario al que corresponde la predicción del Frente 1. | F1 (seguimiento) |

## 3. Variables objetivo

- **Frente 1 (regresión):** `AREA_DEFO_MES_SIGUIENTE` — hectáreas deforestadas el mes siguiente.
- **Frente 2 (clasificación):** `NIVEL_RIESGO` — nivel de riesgo de incursión ilegal (BAJO / MODERADO / ALTO / CRÍTICO).

Distribución real de `NIVEL_RIESGO` en el dataset completo:

| Nivel | Registros | % |
|---|---|---|
| BAJO | 73 | 5.6% |
| MODERADO | 422 | 32.5% |
| ALTO | 446 | 34.4% |
| CRÍTICO | 357 | 27.5% |
