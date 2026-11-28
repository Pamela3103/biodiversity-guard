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
└── src/                  # Script reproducible de entrenamiento de los modelos finales
```

## Orden de trabajo de los notebooks

1. `01_EDA_Biodiversity_Guard.ipynb`: análisis exploratorio.
2. `02_Preparacion_y_Modelado.ipynb`: limpieza, preparación y modelos baseline (Hito 2).
3. `03_Experimentacion_Modelos.ipynb`: comparación de algoritmos y ajuste de hiperparámetros
   con validación temporal por bloques (Frente 1 y Frente 2).
4. `04_Entrenamiento_Modelos_Finales.ipynb`: entrenamiento de los modelos finales
   (Random Forest para el Frente 1, CatBoost + SMOTENC para el Frente 2) y evaluación
   sobre el conjunto de prueba 2023.
5. `05_Integracion_con_Supabase.ipynb`: migración de datos y consulta de la base.

El entrenamiento final también está disponible como script reproducible fuera de Colab:
`python src/entrenar_modelos_finales.py` (dependencias en `src/requirements.txt`). Lee
`data/raw/` y regenera `models/final/` y `data/predictions/`.

El notebook de integración requiere configurar `DATABASE_URL` como secreto
de Google Colab o variable de entorno local. No escribas credenciales
directamente en el notebook.

Los archivos CSV de `data/` deben estar disponibles en el directorio de
trabajo al ejecutar los notebooks; revisa las rutas de carga si trabajas
fuera de Google Colab.

## Dashboard preliminar

El dashboard actual utiliza `dashboard/datos_dashboard.csv` y los modelos
baseline para mostrar alertas, detalle por ANP y métricas de evaluación.
**Todavía no consume la API FastAPI**; la integración queda como trabajo
posterior.

Para ejecutarlo:

```bash
cd dashboard
pip install -r requirements.txt
streamlit run app.py
```

## API REST

La API está en `api/` y utiliza FastAPI, SQLAlchemy y PostgreSQL en Supabase.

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

La API se desplegó originalmente en Render desde un repositorio
independiente. Antes de modificar el repositorio o el servicio en Render,
revisar su configuración de despliegue y variables de entorno.

## Base de datos

La carpeta `database/` contiene:

- `schema.sql`: creación de tablas y relaciones.
- `views.sql`: creación de `vista_alertas_dashboard`.
- `policies.sql`: estado y habilitación de RLS.
- `README.md`: descripción de la base de datos.

Para una instancia nueva, revisar y ejecutar los scripts en el orden
indicado en `database/README.md`. No ejecutar scripts de creación sobre
la base de producción sin respaldo y revisión.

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
  `.env`, y en Render mediante Environment Variables).
- Si una credencial real fue publicada previamente, rotarla en el
  proveedor y actualizar los entornos que la utilizan.
