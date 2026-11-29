"""Carga los datos del proyecto en la base PostgreSQL (Railway).

Se ejecuta EN LOCAL apuntando a la base de Railway; Railway solo sirve el
proyecto, no ejecuta esta carga ni entrena nada.

Uso:
    # Validar el mapeo contra el esquema, sin conectarse a ninguna base:
    python src/cargar_bd.py --dry-run

    # Cargar de verdad (requiere DATABASE_URL en el entorno):
    export DATABASE_URL="postgresql://postgres:...@...rlwy.net:PUERTO/railway"
    python src/cargar_bd.py --reset      # vacía las tablas antes de cargar

Las tablas y columnas son las de database/schema.sql. Los datos salen de los
CSV ya generados (data/processed y data/predictions): este script no recalcula
ni reentrena, solo traslada lo ya producido a la base.
"""
import argparse
import os
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]

# Columnas esperadas por tabla (según database/schema.sql), sin las columnas
# autogeneradas (id SERIAL, fecha_ejecucion).
COLUMNAS = {
    "anp": ["anp_codi", "nombre", "categoria"],
    "datos_historicos": [
        "anp_codi", "fecha", "anio_reporte", "mes_imag", "area_defo_total",
        "num_eventos", "causa_predominante", "agricultura_ha",
        "infraestructura_ha", "mineria_ilegal_ha", "tala_ilegal_ha",
        "temp_media", "hr_media", "precipitacion_mensual", "cobertura_bosque_ha",
        "pct_bosque_restante", "poblacion_cercana",
        "densidad_poblacional_hab_km2", "distancia_vias_acceso_km",
        "distancia_centro_poblado_km", "nivel_riesgo",
    ],
    "datos_frente1": [
        "anp_codi", "fecha", "fecha_objetivo_f1", "area_defo_total",
        "area_mes_anterior", "area_prom_3m", "ilegal_ha", "num_eventos",
        "temp_media", "hr_media", "precipitacion_mensual", "seca_mes_actual",
        "seca_mes_siguiente", "distancia_vias_acceso_km", "poblacion_cercana",
        "cobertura_bosque_ha", "categoria", "area_defo_mes_siguiente",
    ],
    "datos_frente2": [
        "anp_codi", "fecha", "area_mes_anterior", "num_eventos", "temp_media",
        "hr_media", "precipitacion_mensual", "seca_mes_actual",
        "poblacion_cercana", "cobertura_bosque_ha", "categoria", "nivel_riesgo",
    ],
    "predicciones_frente1": [
        "anp_codi", "fecha_ejecucion", "fecha_objetivo", "hectareas_estimadas",
        "modelo_utilizado",
    ],
    "predicciones_frente2": [
        "anp_codi", "fecha_ejecucion", "fecha_observacion",
        "nivel_riesgo_estimado", "modelo_utilizado",
    ],
}

# Orden de carga que respeta las claves foráneas hacia anp.
ORDEN_CARGA = [
    "anp", "datos_historicos", "datos_frente1", "datos_frente2",
    "predicciones_frente1", "predicciones_frente2",
]


def _norm(df):
    """Normaliza los encabezados: minúsculas y espacios -> guion bajo."""
    df = df.copy()
    df.columns = [c.lower().replace(" ", "_") for c in df.columns]
    return df


def construir_tablas():
    """Devuelve {tabla: DataFrame} con exactamente las columnas del esquema."""
    df_limpio = _norm(pd.read_csv(REPO / "data/processed/df_limpio.csv"))
    f1 = _norm(pd.read_csv(REPO / "data/processed/datos_f1.csv"))
    f2 = _norm(pd.read_csv(REPO / "data/processed/datos_f2.csv"))
    pred1 = pd.read_csv(REPO / "data/predictions/predicciones_frente1.csv")
    pred2 = pd.read_csv(REPO / "data/predictions/predicciones_frente2.csv")

    ahora = pd.Timestamp.now().floor("s")
    pred1["fecha_ejecucion"] = ahora
    pred2["fecha_ejecucion"] = ahora

    anp = (
        df_limpio[["anp_codi", "anp", "categoria"]]
        .drop_duplicates("anp_codi")
        .rename(columns={"anp": "nombre"})
        .sort_values("anp_codi")
    )

    tablas = {
        "anp": anp,
        "datos_historicos": df_limpio,
        "datos_frente1": f1,
        "datos_frente2": f2,
        "predicciones_frente1": pred1,
        "predicciones_frente2": pred2,
    }

    salida = {}
    for tabla, df in tablas.items():
        faltan = [c for c in COLUMNAS[tabla] if c not in df.columns]
        if faltan:
            raise ValueError(f"Tabla '{tabla}': faltan columnas {faltan}")
        salida[tabla] = df[COLUMNAS[tabla]].copy()
    return salida


# Tablas que sirven directamente al dashboard. Se cargan VERBATIM (con sus
# nombres de columna originales) para que la API las entregue tal cual y el
# dashboard las consuma sin remapear. Se crean/reemplazan con to_sql.
RUTA_MONITOREO = REPO / "dashboard" / "datos_dashboard.csv"
RUTA_MAESTRO = REPO / "data" / "raw" / "Master_Dataset_ANP_Final_ML.csv"


def construir_tablas_dashboard():
    """{tabla: DataFrame} para las dos fuentes que consume el dashboard."""
    monitoreo = pd.read_csv(
        RUTA_MONITOREO, encoding="utf-8-sig", dtype={"ANP_CODI": str})
    maestro = pd.read_csv(RUTA_MAESTRO, dtype={"anp_codi": str})
    return {"monitoreo_dashboard": monitoreo, "maestro_ml": maestro}


def main():
    parser = argparse.ArgumentParser(description="Carga de datos a PostgreSQL (Railway).")
    parser.add_argument("--dry-run", action="store_true",
                        help="Valida el mapeo sin conectarse a la base.")
    parser.add_argument("--reset", action="store_true",
                        help="Vacía las tablas (TRUNCATE) antes de cargar.")
    args = parser.parse_args()

    tablas = construir_tablas()
    dash = construir_tablas_dashboard()

    print("Tablas preparadas (filas × columnas):")
    for tabla in ORDEN_CARGA:
        df = tablas[tabla]
        print(f"  {tabla:24} {len(df):5} × {len(df.columns)}")
    for tabla, df in dash.items():
        print(f"  {tabla:24} {len(df):5} × {len(df.columns)}  (verbatim → dashboard)")

    if args.dry_run:
        print("\n[dry-run] Mapeo válido contra el esquema. No se tocó ninguna base.")
        return

    url = os.getenv("DATABASE_URL")
    if not url:
        raise SystemExit(
            "Falta DATABASE_URL. Expórtala (la de Railway) o usa --dry-run."
        )

    from sqlalchemy import create_engine, text  # import tardío: solo al cargar

    # Fijar el driver psycopg2 explícitamente. SQLAlchemy 2.1 resuelve
    # "postgresql://" al driver psycopg (v3); usamos psycopg2-binary (el mismo
    # que instala la API en Railway), así que lo dejamos explícito en la URL.
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg2://" + url[len("postgresql://"):]
    elif url.startswith("postgres://"):
        url = "postgresql+psycopg2://" + url[len("postgres://"):]

    engine = create_engine(url, pool_pre_ping=True)
    with engine.begin() as conn:
        if args.reset:
            conn.execute(text(
                "TRUNCATE TABLE "
                + ", ".join(f"public.{t}" for t in ORDEN_CARGA)
                + " RESTART IDENTITY CASCADE"
            ))
            print("\nTablas vaciadas (TRUNCATE ... RESTART IDENTITY CASCADE).")
        for tabla in ORDEN_CARGA:
            tablas[tabla].to_sql(tabla, conn, schema="public",
                                 if_exists="append", index=False)
            print(f"  cargada {tabla}: {len(tablas[tabla])} filas")
        # Tablas del dashboard: se reemplazan por completo (estructura + datos).
        for tabla, df in dash.items():
            df.to_sql(tabla, conn, schema="public",
                      if_exists="replace", index=False)
            print(f"  cargada {tabla}: {len(df)} filas (replace)")
    print("\nCarga completada.")


if __name__ == "__main__":
    main()
