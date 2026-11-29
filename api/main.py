from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.pool import NullPool
from typing import Optional
import os
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(
    title="BIODIVERSITY-GUARD-Predict API",
    description="API REST para conectar la Base de Datos PostgreSQL (Railway) con los Modelos de IA y el Dashboard de Monitoreo.",
    version="1.0.0"
)

# CORS: configurar los orígenes permitidos mediante CORS_ORIGINS.
# Por defecto se permite cualquier origen, sin envío de credenciales.
origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "*").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["*"],
)

# La URL de conexión se configura en el entorno (Railway inyecta DATABASE_URL,
# o un archivo .env en local).
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError(
        "Falta configurar DATABASE_URL en las variables de entorno."
    )

# Fijar el driver psycopg2 de forma explícita. SQLAlchemy 2.1 resuelve
# "postgresql://" al driver psycopg (v3); este servicio instala
# psycopg2-binary (api/requirements.txt), así que lo dejamos explícito en la URL
# para no depender del driver por defecto de la versión de SQLAlchemy.
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = "postgresql+psycopg2://" + DATABASE_URL[len("postgresql://"):]
elif DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = "postgresql+psycopg2://" + DATABASE_URL[len("postgres://"):]

# NullPool: no mantiene conexiones abiertas entre peticiones. Así el servicio
# no conserva una conexión de salida a la BD y puede "dormir" (modo serverless
# de Railway) cuando no hay tráfico, evitando facturar cómputo en reposo.
# El costo es abrir una conexión por petición: despreciable para esta demo.
engine = create_engine(DATABASE_URL, poolclass=NullPool, pool_pre_ping=True)


@app.get("/", tags=["Estado del Sistema"])
def verificar_estado():
    """Verifica la conexión activa entre la API y PostgreSQL en Railway."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {
            "estado": "activo",
            "servicio": "BIODIVERSITY-GUARD-Predict API",
            "base_de_datos": "Conectada a Railway (PostgreSQL)"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error de conexión a BD: {str(e)}")


@app.get("/api/anp", tags=["Catálogo y Datos Históricos"])
def listar_anp():
    """Retorna las 31 Áreas Naturales Protegidas registradas."""
    df = pd.read_sql("SELECT * FROM anp ORDER BY anp_codi", engine)
    return df.to_dict(orient="records")


@app.get("/api/historico", tags=["Catálogo y Datos Históricos"])
def obtener_datos_historicos(
    anp_codi: Optional[str] = Query(None, description="Filtrar por código de ANP (ej. BP01)"),
    anio: Optional[int] = Query(None, description="Filtrar por año de reporte (2019-2023)")
):
    """Retorna el historial consolidado (SERNANP + SENAMHI) para gráficos de evolución en el Dashboard."""
    query = "SELECT * FROM datos_historicos WHERE 1=1"
    params = {}
    if anp_codi:
        query += " AND anp_codi = :anp_codi"
        params["anp_codi"] = anp_codi
    if anio:
        query += " AND anio_reporte = :anio"
        params["anio"] = anio
    query += " ORDER BY fecha DESC, anp_codi ASC"

    df = pd.read_sql(text(query), engine, params=params)
    return df.to_dict(orient="records")


@app.get("/api/features/frente1", tags=["Módulo de IA (Feature Store)"])
def obtener_features_frente1(anp_codi: Optional[str] = None):
    """Provee al Módulo de IA los datos preprocesados para el Frente 1 (Regresión)."""
    query = "SELECT * FROM datos_frente1"
    params = {}
    if anp_codi:
        query += " WHERE anp_codi = :anp_codi"
        params["anp_codi"] = anp_codi
    query += " ORDER BY fecha_objetivo_f1, anp_codi"

    df = pd.read_sql(text(query), engine, params=params)
    return df.to_dict(orient="records")


@app.get("/api/features/frente2", tags=["Módulo de IA (Feature Store)"])
def obtener_features_frente2(anp_codi: Optional[str] = None):
    """Provee al Módulo de IA los datos preprocesados para el Frente 2 (Clasificación)."""
    query = "SELECT * FROM datos_frente2"
    params = {}
    if anp_codi:
        query += " WHERE anp_codi = :anp_codi"
        params["anp_codi"] = anp_codi
    query += " ORDER BY fecha, anp_codi"

    df = pd.read_sql(text(query), engine, params=params)
    return df.to_dict(orient="records")


@app.get("/api/predicciones/frente1", tags=["Predicciones para Dashboard"])
def obtener_predicciones_frente1(
    anp_codi: Optional[str] = Query(None, description="Código del ANP (ej. BP01)"),
    mes: Optional[str] = Query(None, description="Fecha objetivo YYYY-MM-DD (ej. 2023-08-01)")
):
    """Entrega las hectáreas de deforestación estimadas por el modelo final Random Forest."""
    query = "SELECT * FROM predicciones_frente1 WHERE 1=1"
    params = {}
    if anp_codi:
        query += " AND anp_codi = :anp_codi"
        params["anp_codi"] = anp_codi
    if mes:
        query += " AND fecha_objetivo = :mes"
        params["mes"] = mes
    query += " ORDER BY fecha_objetivo DESC, hectareas_estimadas DESC"

    df = pd.read_sql(text(query), engine, params=params)
    return df.to_dict(orient="records")


@app.get("/api/predicciones/frente2", tags=["Predicciones para Dashboard"])
def obtener_predicciones_frente2(
    anp_codi: Optional[str] = Query(None, description="Código del ANP (ej. BP01)"),
    nivel_riesgo: Optional[str] = Query(None, description="Filtrar por nivel (BAJO, MODERADO, ALTO, CRÍTICO)")
):
    """Entrega la clasificación de nivel de riesgo de incursión ilegal estimada por el modelo final CatBoost."""
    query = "SELECT * FROM predicciones_frente2 WHERE 1=1"
    params = {}
    if anp_codi:
        query += " AND anp_codi = :anp_codi"
        params["anp_codi"] = anp_codi
    if nivel_riesgo:
        query += " AND nivel_riesgo_estimado = :nivel_riesgo"
        params["nivel_riesgo"] = nivel_riesgo.upper()
    query += " ORDER BY fecha_observacion DESC, anp_codi ASC"

    df = pd.read_sql(text(query), engine, params=params)
    return df.to_dict(orient="records")


@app.get("/api/dashboard/alertas", tags=["Predicciones para Dashboard"])
def obtener_alertas_consolidadas(
    anp_codi: Optional[str] = Query(None, description="Filtrar por código de ANP"),
    nivel_riesgo: Optional[str] = Query(None, description="Filtrar por riesgo (ej. CRÍTICO)")
):
    """Endpoint principal del Dashboard: une predicciones de Frente 1 y Frente 2 por ANP y mes."""
    query = "SELECT * FROM vista_alertas_dashboard WHERE 1=1"
    params = {}
    if anp_codi:
        query += " AND anp_codi = :anp_codi"
        params["anp_codi"] = anp_codi
    if nivel_riesgo:
        query += " AND nivel_riesgo_estimado = :nivel_riesgo"
        params["nivel_riesgo"] = nivel_riesgo.upper()

    df = pd.read_sql(text(query), engine, params=params)
    return df.to_dict(orient="records")


@app.get("/api/monitoreo", tags=["Datos del Dashboard"])
def obtener_monitoreo(
    anp_codi: Optional[str] = Query(None, description="Filtrar por código de ANP (ej. BP01)")
):
    """Tabla de monitoreo que consume el dashboard: pérdida observada/prevista,
    umbral, exceso, riesgo y tipo de alerta por ANP y mes."""
    query = "SELECT * FROM monitoreo_dashboard"
    params = {}
    if anp_codi:
        query += ' WHERE "ANP_CODI" = :anp_codi'
        params["anp_codi"] = anp_codi
    df = pd.read_sql(text(query), engine, params=params)
    return df.astype(object).where(df.notnull(), None).to_dict(orient="records")


@app.get("/api/maestro", tags=["Datos del Dashboard"])
def obtener_maestro(
    anp_codi: Optional[str] = Query(None, description="Filtrar por código de ANP (ej. BP01)")
):
    """Dataset histórico maestro (2019–2023) que alimenta la sección de
    indicadores del dashboard: deforestación, actividades ilegales y ambientales."""
    query = "SELECT * FROM maestro_ml"
    params = {}
    if anp_codi:
        query += " WHERE anp_codi = :anp_codi"
        params["anp_codi"] = anp_codi
    df = pd.read_sql(text(query), engine, params=params)
    return df.astype(object).where(df.notnull(), None).to_dict(orient="records")


@app.get("/api/estado", tags=["Estado del Sistema"])
def estado_detallado():
    """Diagnóstico de infraestructura: número de filas por tabla y vista, para
    verificar en vivo la integridad de la base de datos desde el dashboard."""
    tablas = [
        "anp", "datos_historicos", "datos_frente1", "datos_frente2",
        "predicciones_frente1", "predicciones_frente2",
        "monitoreo_dashboard", "maestro_ml", "vista_alertas_dashboard",
    ]
    conteos = {}
    try:
        with engine.connect() as conn:
            for t in tablas:
                conteos[t] = int(
                    conn.execute(text(f'SELECT count(*) FROM "{t}"')).scalar()
                )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error consultando la BD: {e}")
    return {"base_de_datos": "PostgreSQL en Railway", "conteos": conteos}
