# Informe Final — BIODIVERSITY-GUARD-Predict

**Curso:** 1ACC0057 Machine Learning · **NRC:** 16623 · **Grupo:** 01
**Ciclo:** 2026-20 · **Hito 4 (Trabajo Final)**

> ⚠️ **Nota de uso:** este documento es el esqueleto del informe final. Todas las
> métricas y cifras ya incluidas son **reales**, calculadas sobre el proyecto
> (`models/final/metricas_finales.json`, `src/entrenar_modelos_finales.py` y los
> notebooks). Los bloques marcados con **⚠️ COMPLETAR** requieren una decisión o
> redacción del equipo y **no deben inventarse**.

---

## I. Resumen Ejecutivo

BIODIVERSITY-GUARD-Predict es el motor analítico que apoya a SERNANP en el
monitoreo de Áreas Naturales Protegidas (ANP) de la Amazonía peruana, en el marco
del escalamiento de 2 a 10 reservas. El sistema aborda dos frentes de Machine
Learning sobre datos mensuales de 2019–2023:

- **Frente 1 — Regresión:** predice las **hectáreas deforestadas del mes siguiente**
  por ANP. Modelo final: **Random Forest**. Desempeño en el conjunto de prueba 2023:
  **MAE ≈ 4.16 ha**, **RMSE ≈ 6.10 ha**, **R² ≈ 0.56**.
- **Frente 2 — Clasificación:** clasifica el **nivel de riesgo de incursión ilegal**
  (BAJO / MODERADO / ALTO / CRÍTICO). Modelo final: **CatBoost** (con balanceo
  SMOTENC). Desempeño en el conjunto de prueba 2023: **Accuracy ≈ 0.93**,
  **F1 macro ≈ 0.84**, **recall de la clase CRÍTICO = 1.00**.

El valor predictivo principal es la **detección temprana**: el clasificador no dejó
escapar ningún caso CRÍTICO en el año de prueba (recall 1.00), lo que permite
priorizar la vigilancia de las zonas de mayor amenaza.

> ⚠️ COMPLETAR: 2–3 líneas de cierre sobre el impacto esperado para la operación
> de BIODIVERSITY-GUARD (sin cifras inventadas; ver sección IV).

---

## II. Marco Metodológico: CRISP-DM Aplicado

### 1. Business Understanding

**Problema de negocio.** El volumen de telemetría (sensores, cámaras trampa,
satélite, clima) superó la capacidad de análisis manual de los guardabosques. Se
busca anticipar la degradación forestal y las incursiones ilegales para priorizar
la intervención.

**Variables objetivo (target).**
- Frente 1: `AREA_DEFO_MES_SIGUIENTE` — hectáreas deforestadas el mes siguiente.
- Frente 2: `NIVEL_RIESGO` — nivel de riesgo (BAJO / MODERADO / ALTO / CRÍTICO).

**Formulación.**
- Regresión: se busca una función `f` tal que `ŷ = f(x)` minimice el error absoluto
  medio `MAE = (1/n) Σ |yᵢ − ŷᵢ|`, donde `x` son las variables del mes actual.
- Clasificación: se busca `ĉ = argmax_c P(c | x)` sobre las 4 clases de riesgo.

**Criterios de éxito técnico.**
> ⚠️ COMPLETAR: umbral acordado por el equipo (p. ej., "MAE objetivo ≤ X ha" y
> "recall de CRÍTICO ≥ Y"). Los valores alcanzados (MAE 4.16 ha; recall CRÍTICO
> 1.00) ya están medidos; aquí va el criterio que el equipo definió como meta.

**Alineación ODS:** ODS 13 (Acción por el Clima) y ODS 15 (Vida de Ecosistemas
Terrestres). Ver sección IV.

### 2. Data Understanding & EDA

Fuente: `data/raw/Master_Dataset_ANP_Final_ML.csv`. **1298 registros**, **25
variables**, **31 ANP**, periodo **2019-01 a 2023-12**. Unidad de observación: una
ANP en un mes. Sin valores faltantes ni duplicados ANP-mes.

Para el modelado se usó el **panel de 20 ANP con los 60 meses completos**
(1200 registros); las 11 ANP con series incompletas se excluyeron.

Distribución real de `NIVEL_RIESGO` (dataset completo): ALTO 446 (34.4%),
MODERADO 422 (32.5%), CRÍTICO 357 (27.5%), **BAJO 73 (5.6%)** → clase minoritaria,
que motiva el balanceo con SMOTENC en el Frente 2.

El análisis exploratorio completo (estadísticas, correlaciones, estacionalidad) está
en `notebooks/01_EDA_Biodiversity_Guard.ipynb`. El detalle de cada variable está en
[`DICCIONARIO_DATOS.md`](DICCIONARIO_DATOS.md).

> ⚠️ COMPLETAR: insertar 2–3 gráficos clave del EDA (distribuciones, correlaciones,
> estacionalidad) exportados desde el notebook 01.

### 3. Data Preparation & Feature Engineering

- **Limpieza:** normalización de nombres de columnas y de texto; `FECHA` a formato
  fecha; verificación de 0 nulos / 0 duplicados.
- **Variables derivadas** (ver diccionario): `ILEGAL_HA` (minería + tala ilegal),
  `AREA_MES_ANTERIOR`, `AREA_PROM_3M`, `SECA_MES_ACTUAL`, `SECA_MES_SIGUIENTE`
  (temporada seca mayo–octubre) y el objetivo `AREA_DEFO_MES_SIGUIENTE`.
- **Preprocesamiento:** imputación por mediana / moda; One-Hot (F1) y Ordinal (F2)
  para `CATEGORIA`; estandarización en el Frente 2.
- **Desbalanceo:** **SMOTENC** aplicado solo al conjunto de desarrollo del Frente 2
  (balancea las 4 clases, incluida BAJO), evitando fuga de información hacia el test.
- **Partición temporal:** desarrollo = hasta 2022; **prueba = año 2023**
  (F1: 900/240 · F2: 940/240). Se usa validación temporal por bloques, sin mezclar
  el futuro con el pasado.

### 4. Modeling

**Frente 1 (regresión).** Comparación con validación temporal por bloques
(MAE promedio, ha):

| Modelo | MAE prom. | Observación |
|---|---|---|
| Random Forest | **4.573** | Mejor MAE promedio → seleccionado |
| Regresión lineal | 4.588 | Muy competitivo |
| XGBoost | 4.793 | Error superior |
| Referencia estacional | (peor) | Línea base ingenua |

Tras ajuste de hiperparámetros, Random Forest final (300 árboles, `max_depth=2`,
`min_samples_leaf=20`).

**Frente 2 (clasificación).** Comparación con SMOTENC (promedio 4 bloques):

| Modelo | Accuracy | F1 CRÍTICO | F1 macro |
|---|---|---|---|
| CatBoost | 0.8938 | **0.9724** | 0.8371 |
| Random Forest | 0.8938 | 0.9577 | 0.8520 |
| Extra Trees | 0.8104 | 0.9309 | 0.7685 |

**Justificación del modelo seleccionado (F2):** se eligió **CatBoost** porque, con
una exactitud equivalente a Random Forest, obtiene el **mejor F1 en la clase CRÍTICO**
—la de mayor valor operativo para la alerta temprana— (configuración final:
`iterations=300, depth=6, learning_rate=0.05, loss=MultiClass`).

### 5. Evaluation

**Frente 1 — Random Forest (test 2023):** MAE **4.1564 ha**, RMSE **6.0974 ha**,
R² **0.5621**.

![Frente 1 — Predicho vs. Observado](img/f1_pred_vs_real.png)

![Frente 1 — Importancia de variables](img/f1_importancia_variables.png)

**Interpretabilidad F1 (dato real):** la variable más influyente es
`SECA_MES_SIGUIENTE` (importancia 0.96), es decir, el modelo predice la deforestación
del mes siguiente apoyándose sobre todo en si ese mes es de **temporada seca**. Esto
es coherente con el patrón estacional observado en el EDA, pero también indica que el
modelo es simple y explica una parte moderada de la varianza (R² 0.56).

**Frente 2 — CatBoost (test 2023):** Accuracy **0.9292**, Balanced Accuracy
**0.9161**, F1 macro **0.8442**.

| Clase | Precision | Recall | F1 | Soporte |
|---|---|---|---|---|
| BAJO | 0.375 | 0.857 | 0.522 | 7 |
| MODERADO | 0.950 | 0.864 | 0.905 | 88 |
| ALTO | 0.971 | 0.944 | 0.957 | 71 |
| CRÍTICO | **0.987** | **1.000** | **0.993** | 74 |

![Frente 2 — Matriz de confusión](img/f2_matriz_confusion.png)

![Frente 2 — Importancia de variables](img/f2_importancia_variables.png)

**Interpretabilidad F2 (dato real):** las variables que más influyen en el riesgo son
`ILEGAL_HA` (47.9%), `NUM_EVENTOS` (12.3%) y `PRECIPITACION_MENSUAL` (6.9%).

**Análisis de errores:** el único punto débil es la clase **BAJO** (precision 0.375),
por ser minoritaria (solo 7 casos en el test); los errores se concentran en confundir
BAJO/MODERADO. La clase CRÍTICA se clasifica sin omisiones (recall 1.00), que es el
objetivo operativo prioritario.

---

## III. Implementación y Despliegue (MLOps)

**Arquitectura del pipeline de datos.**
`data/raw` → preparación y feature engineering (`notebooks` / `src`) → modelos
finales (`models/final`) → predicciones (`data/predictions`) → **base de datos común
PostgreSQL (Railway)** → **API REST (FastAPI, `api/main.py`)** → **Dashboard
(Streamlit, `dashboard/app.py`)**. El despliegue en Railway sirve el proyecto ya
entrenado (ver `DESPLIEGUE_RAILWAY.md`); el entrenamiento se hace en local.

- **Base de datos:** esquema en `database/` (6 tablas del modelo: `anp`,
  `datos_historicos`, `datos_frente1`, `datos_frente2`, `predicciones_frente1`,
  `predicciones_frente2`) + vista `vista_alertas_dashboard`, más 2 tablas de
  servicio al dashboard (`monitoreo_dashboard`, `maestro_ml`). Carga en
  `notebooks/05_Integracion_con_Railway.ipynb` (o `python src/cargar_bd.py`).
  Conteos verificados tras la carga: `anp` 31, `datos_historicos` 1298,
  `datos_frente1` 1140, `datos_frente2` 1180, `predicciones_frente1` 240,
  `predicciones_frente2` 240, `monitoreo_dashboard` 240, `maestro_ml` 1298,
  `vista_alertas_dashboard` 240.
- **API REST:** expone catálogo, históricos, *feature store* y predicciones de ambos
  frentes, un endpoint consolidado de alertas, los datos del dashboard
  (`/api/monitoreo`, `/api/maestro`) y un diagnóstico de infraestructura
  (`/api/estado`). Documentación interactiva en `/docs`.
- **Reproducibilidad:** `python src/entrenar_modelos_finales.py` regenera modelos y
  predicciones desde los datos locales (sin depender de Google Colab).
- **Umbral de alerta reproducible:** el umbral de cada ANP y temporada es el
  percentil 75 de su pérdida mensual histórica; `src/calcular_umbrales.py` lo
  calcula de forma reproducible (reproduce los umbrales validados de 2023 en las
  40 combinaciones ANP × temporada, error ~1e-15 ha; `--verificar`) y el dashboard
  lo recalcula en vivo. Metodología completa en [`UMBRAL_ALERTA.md`](UMBRAL_ALERTA.md).

**URLs de producción (Railway).**
- Dashboard: https://dashboard-production-98aa0e6e.up.railway.app
- API: https://api-production-21512ca8.up.railway.app (ver `/docs`)

**Dashboard de visualización.** Herramienta en Streamlit organizada en **nueve
secciones** (Inicio, Mapa y monitoreo, ¿Qué hacer?, Indicadores, Confianza del
modelo, Datos y carga, Reportes, Ayuda, Estado del sistema), con mapa geográfico de
las ANP por nivel de riesgo y carga de archivos desde la interfaz (barra lateral)
para evaluar nuevos datos. **Consume los datos en vivo desde la API** (PostgreSQL en
Railway), con respaldo en CSV local si la API no responde; al subir un CSV recalcula
el umbral, el exceso y las alertas desde el histórico. La sección "Estado del
sistema" verifica en tiempo real la conectividad, el inventario de tablas y la
integridad de los datos. Guía de uso en [`MANUAL_USUARIO.md`](MANUAL_USUARIO.md).

> ⚠️ COMPLETAR: insertar **capturas** del dashboard en funcionamiento (las URLs de
> producción de arriba permiten tomarlas en vivo).

---

## IV. Análisis de Impacto ODS y Ética de Datos

**ODS 13 y 15.** La solución apoya la prevención temprana de la deforestación
(ODS 13) y la protección de ecosistemas frente a la tala y minería ilegal (ODS 15),
al priorizar las ANP de mayor riesgo para la vigilancia.

> ⚠️ COMPLETAR: cuantificación del impacto (p. ej., % de incremento en cobertura de
> vigilancia o reducción esperada). **No inventar cifras**: si no hay una base para
> calcularlas, expresarlo de forma cualitativa o con un supuesto claramente declarado.

**Sesgos y ética.** Puntos reales a discutir:
- La clase **BAJO** está subrepresentada (5.6%); el balanceo con SMOTENC la fortalece,
  pero su precisión sigue siendo baja. Debe advertirse que una etiqueta BAJO del modelo
  no debe interpretarse como "sin riesgo".
- Las 11 ANP con series incompletas quedaron fuera del modelado; conviene aclarar que
  las predicciones aplican a las 20 ANP con historia completa.
- El modelo del Frente 1 depende fuertemente de la estacionalidad (temporada seca),
  lo que puede introducir sesgo si cambian los patrones climáticos.

> ⚠️ COMPLETAR: postura del equipo sobre el uso responsable de las alertas (apoyo a la
> decisión humana, no sustitución del guardabosque).

---

## V. Confluencia con el Ecosistema "BIODIVERSITY-GUARD Core AI"

> ⚠️ COMPLETAR: describir cómo el modelo consume los datos procesados por el curso
> hermano de IA (OCR / visión / audio) a través de la base de datos común, y el
> contrato de datos acordado. Incluir lecciones aprendidas de la integración.

---

## VI. Anexos

- **Repositorio:** https://github.com/Pamela3103/biodiversity-guard
  *(⚠️ COMPLETAR: confirmar el repositorio oficial de entrega del grupo).*
- **Diccionario de datos:** [`docs/DICCIONARIO_DATOS.md`](DICCIONARIO_DATOS.md)
- **Modelos finales y métricas:** `models/final/` (`metricas_finales.json`)
- **Script reproducible:** `src/entrenar_modelos_finales.py`

### Roles del equipo

| Rol | Integrante | Responsabilidad |
|---|---|---|
| Data Scientist | ⚠️ COMPLETAR | EDA y preprocesamiento |
| ML Engineer | ⚠️ COMPLETAR | Entrenamiento y optimización de modelos |
| Data Architect | ⚠️ COMPLETAR | Base de datos común e integración |
| MLOps / Developer | ⚠️ COMPLETAR | Despliegue y dashboard |

> ⚠️ COMPLETAR: completar con los nombres reales de los integrantes del grupo.
