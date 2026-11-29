# Biodiversity Guard

Proyecto de análisis y predicción para apoyar el monitoreo de Áreas
Naturales Protegidas (ANP), mediante dos frentes de Machine Learning:

1. **Frente 1 — Regresión:** estimación de pérdida forestal.
2. **Frente 2 — Clasificación:** estimación del nivel de riesgo.

El proyecto incluye notebooks de análisis y modelado, datos, artefactos
baseline, un dashboard preliminar, una API REST y scripts de base de datos.

## Estructura del repositorio

```text
biodiversity-guard/
├── api/                  # API REST con FastAPI
├── dashboard/            # Dashboard preliminar con Streamlit
├── data/
│   ├── raw/              # Dataset original
│   ├── processed/        # Datos preparados
│   └── predictions/      # Predicciones exportadas
├── database/             # Esquema, vista y seguridad de PostgreSQL
├── docs/                 # Informe del proyecto
├── models/
│   ├── baseline/         # Modelos baseline (Hito 2: lineal y logística)
│   └── final/            # Modelos finales (RF y CatBoost) + preprocesadores + métricas
├── notebooks/            # EDA, preparación, experimentación, entrenamiento e integración
├── src/                  # Scripts reproducibles: entrenamiento, datos del dashboard y umbrales
└── tests/                # Pruebas automatizadas (pytest) del umbral y la carga de datos
```

## Pruebas

```bash
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest tests/ -q          # suite de pruebas
python src/calcular_umbrales.py --verificar   # el umbral p75 reproduce lo validado
```

## Orden de trabajo de los notebooks

1. `01_EDA_Biodiversity_Guard.ipynb`: análisis exploratorio.
2. `02_Preparacion_y_Modelado.ipynb`: limpieza, preparación y modelos baseline (Hito 2).
3. `03_Experimentacion_Modelos.ipynb`: comparación de algoritmos y ajuste de hiperparámetros
   con validación temporal por bloques (Frente 1 y Frente 2).
4. `04_Entrenamiento_Modelos_Finales.ipynb`: entrenamiento de los modelos finales
   (Random Forest para el Frente 1, CatBoost + SMOTENC para el Frente 2) y evaluación
   sobre el conjunto de prueba 2023.
5. `05_Integracion_con_Railway.ipynb`: migración de datos y consulta de la base.

El entrenamiento final también está disponible como script reproducible fuera de Colab:
`python src/entrenar_modelos_finales.py` (dependencias en `src/requirements.txt`). Lee
`data/raw/` y regenera `models/final/` y `data/predictions/`.

El notebook de integración requiere configurar `DATABASE_URL` como secreto
de Google Colab o variable de entorno local. No escribas credenciales
directamente en el notebook.

Los archivos CSV de `data/` deben estar disponibles en el directorio de
trabajo al ejecutar los notebooks; revisa las rutas de carga si trabajas
fuera de Google Colab.

## Dashboard

El dashboard (Streamlit + Plotly) está organizado en **nueve secciones**:
Inicio, Mapa y monitoreo, ¿Qué hacer?, Indicadores, Confianza del modelo,
Datos y carga, Reportes, Ayuda y detalle técnico, y Estado del sistema.
Guía de uso: [`docs/MANUAL_USUARIO.md`](docs/MANUAL_USUARIO.md).

Fuentes de datos (todas reales):

- `dashboard/datos_dashboard.csv`: monitoreo 2023 con las predicciones de los
  **modelos finales** (Random Forest y CatBoost) y las alertas. Se regenera con
  `python src/generar_datos_dashboard.py`.
- `data/raw/Master_Dataset_ANP_Final_ML.csv`: histórico 2019–2023 para los
  indicadores (deforestación, actividades ilegales, variables ambientales).
- `dashboard/coordenadas_anp.csv`: coordenadas de las ANP para el mapa, con su
  fuente y nivel de confianza.
- `models/final/metricas_finales.json`: métricas mostradas en «Confianza».

Permite **subir un CSV de monitoreo** desde la barra lateral (se valida antes
de usarse). Al subir datos, el **umbral de alerta se recalcula desde el
histórico** (percentil 75 por ANP y temporada; ver
[`docs/UMBRAL_ALERTA.md`](docs/UMBRAL_ALERTA.md)) junto con el exceso y las
alertas. El dashboard **consume los datos en vivo desde la API FastAPI**
(PostgreSQL en Railway), con respaldo en el CSV local si la API no responde; el
guardado permanente de lo subido requeriría escritura en la base (hoy solo lee).

Para ejecutarlo:

```bash
cd dashboard
pip install -r requirements.txt
streamlit run app.py
```

## API REST

La API está en `api/` y utiliza FastAPI, SQLAlchemy y PostgreSQL en Railway.

```bash
cd api
pip install -r requirements.txt
```

Crea un archivo `.env` a partir de `.env.example` y configura `DATABASE_URL`
con una cadena de conexión válida. El archivo `.env` nunca debe subirse
a GitHub.

Ejecuta localmente:

```bash
uvicorn main:app --reload
```

La documentación interactiva se encuentra en `/docs`.

## Despliegue en Railway

El proyecto se aloja en Railway (base de datos PostgreSQL, API y dashboard),
sirviendo los modelos **ya entrenados**; Railway no entrena. Los pasos
completos (crear la base, cargar datos con `src/cargar_bd.py`, y los comandos de
arranque de cada servicio) están en [`DESPLIEGUE_RAILWAY.md`](DESPLIEGUE_RAILWAY.md).

## Base de datos

La carpeta `database/` contiene:

- `schema.sql`: creación de tablas y relaciones.
- `views.sql`: creación de `vista_alertas_dashboard`.
- `policies.sql`: RLS; **solo aplica a Supabase**, no se usa en Railway.
- `README.md`: descripción de la base de datos.

Para una instancia nueva en Railway: ejecutar `schema.sql` y `views.sql`, y
cargar los datos con `python src/cargar_bd.py` (ver `DESPLIEGUE_RAILWAY.md`).
No ejecutar scripts de creación sobre una base con datos sin respaldo.

## Datos y modelos

- `data/raw/`: dataset original.
- `data/processed/`: dataset limpio y datasets de ambos frentes.
- `data/predictions/`: predicciones finales exportadas (Frente 1: Random Forest;
  Frente 2: CatBoost).
- `models/baseline/`: modelos baseline del Hito 2 (regresión lineal y logística).
- `models/final/`: modelos finales y sus preprocesadores, más `metricas_finales.json`.

Métricas finales sobre el conjunto de prueba 2023:

- Frente 1 (Random Forest): MAE ≈ 4.16 ha, RMSE ≈ 6.10 ha, R² ≈ 0.56.
- Frente 2 (CatBoost): Accuracy ≈ 0.93, F1 macro ≈ 0.84, recall de la clase CRÍTICO = 1.00.

El CSV de predicciones y los artefactos de `models/final/` se regeneran con
`src/entrenar_modelos_finales.py`, por lo que su versión y procedencia quedan trazables.

## Seguridad

- No publicar contraseñas, tokens, `service_role keys` ni cadenas
  de conexión privadas.
- Configurar `DATABASE_URL` en variables de entorno (localmente mediante
  `.env`, y en Railway mediante Variables del servicio).
- Si una credencial real fue publicada previamente, rotarla en el
  proveedor y actualizar los entornos que la utilizan.
