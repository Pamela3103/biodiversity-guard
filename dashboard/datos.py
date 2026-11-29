"""Lógica de datos del dashboard, sin dependencias de Streamlit.

Separar esto permite probar la lógica (umbrales, alertas, agregados) de forma
aislada. Dos fuentes reales:

- Monitoreo 2023 (datos_dashboard.csv o un CSV subido): predicciones de los
  modelos finales, umbral por ANP y banderas de alerta.
- Histórico maestro (data/raw/Master_Dataset_ANP_Final_ML.csv): 2019–2023 con
  deforestación, actividades ilegales y variables ambientales.
"""
from io import BytesIO

import pandas as pd

# --- Riesgo -----------------------------------------------------------------
ORDEN_RIESGO = ["BAJO", "MODERADO", "ALTO", "CRÍTICO"]
COLOR_RIESGO = {
    "BAJO": "#2D6846",
    "MODERADO": "#C9A227",
    "ALTO": "#BE590F",
    "CRÍTICO": "#9B263B",
}

# --- Tipos de alerta --------------------------------------------------------
AMBAS = "Ambas alertas"
CRITICO = "Riesgo crítico estimado"
PERDIDA = "Pérdida prevista sobre el umbral"
SIN_ALERTA = "Sin alerta"
TIPOS_ALERTA = [AMBAS, CRITICO, PERDIDA]

ETIQUETAS = {
    AMBAS: "Ambas señales",
    CRITICO: "Solo riesgo crítico",
    PERDIDA: "Solo pérdida sobre el umbral",
}
COLORES = {
    ETIQUETAS[AMBAS]: "#9B263B",
    ETIQUETAS[CRITICO]: "#BE590F",
    ETIQUETAS[PERDIDA]: "#246B98",
}

MESES = [
    "Ene", "Feb", "Mar", "Abr", "May", "Jun",
    "Jul", "Ago", "Sep", "Oct", "Nov", "Dic",
]

COLUMNAS_MONITOREO = {
    "ANP_CODI", "ANP", "MES_EVALUADO", "TEMPORADA",
    "PERDIDA_OBSERVADA_HA", "PREDICCION_HA", "UMBRAL_ALERTA_HA",
    "EXCESO_HA", "RIESGO_ESTIMADO", "NIVEL_RIESGO", "TIPO_ALERTA",
}

# Columnas numéricas de actividades ilegales / ambientales en el maestro.
ACTIVIDADES = {
    "AGRICULTURA_HA": "Agricultura",
    "INFRAESTRUCTURA_HA": "Infraestructura",
    "MINERIA ILEGAL_HA": "Minería ilegal",
    "TALA ILEGAL_HA": "Tala ilegal",
}
AMBIENTALES = {
    "TEMP_MEDIA": "Temperatura media (°C)",
    "HR_MEDIA": "Humedad relativa (%)",
    "PRECIPITACION_MENSUAL": "Precipitación (mm)",
}


def mes_legible(fecha):
    return f"{MESES[fecha.month - 1]} {fecha.year}"


def cargar_monitoreo(contenido):
    """Valida y normaliza el CSV de monitoreo 2023. `contenido` son bytes."""
    df = pd.read_csv(
        BytesIO(contenido),
        encoding="utf-8-sig",
        dtype={"ANP_CODI": str},
    )
    faltantes = COLUMNAS_MONITOREO - set(df.columns)
    if faltantes:
        raise ValueError(f"Faltan columnas: {', '.join(sorted(faltantes))}")

    df = df.loc[:, sorted(COLUMNAS_MONITOREO)].copy()
    df["MES_EVALUADO"] = pd.to_datetime(
        df["MES_EVALUADO"], format="%Y-%m", errors="raise"
    )
    for columna in [
        "PERDIDA_OBSERVADA_HA", "PREDICCION_HA",
        "UMBRAL_ALERTA_HA", "EXCESO_HA",
    ]:
        df[columna] = pd.to_numeric(df[columna], errors="raise")

    if df.empty or df.isna().any().any():
        raise ValueError("El CSV está vacío o tiene datos requeridos faltantes.")
    if df.duplicated(["ANP_CODI", "MES_EVALUADO"]).any():
        raise ValueError("Hay registros duplicados para una misma ANP y mes.")
    if not df["TIPO_ALERTA"].isin(TIPOS_ALERTA + [SIN_ALERTA]).all():
        raise ValueError("El CSV contiene tipos de alerta desconocidos.")
    for columna in ["RIESGO_ESTIMADO", "NIVEL_RIESGO"]:
        if not df[columna].isin(ORDEN_RIESGO).all():
            raise ValueError(f"Hay niveles de riesgo desconocidos en {columna}.")

    df["PRIORIDAD"] = df["TIPO_ALERTA"].map(
        {tipo: i for i, tipo in enumerate(TIPOS_ALERTA + [SIN_ALERTA])}
    )
    return df.sort_values(["MES_EVALUADO", "ANP_CODI"])


def cargar_maestro(contenido):
    """Carga el dataset histórico maestro. `contenido` son bytes."""
    df = pd.read_csv(BytesIO(contenido), dtype={"anp_codi": str})
    df = df.rename(columns={"anp_codi": "ANP_CODI"})
    df["FECHA"] = pd.to_datetime(df["FECHA"], errors="raise")
    df["ANIO"] = df["FECHA"].dt.year
    df["MES"] = df["FECHA"].dt.month
    df["TEMPORADA"] = df["MES"].between(5, 10).map(
        {True: "Seca", False: "Lluviosa"}
    )
    df["ILEGAL_HA"] = df[["MINERIA ILEGAL_HA", "TALA ILEGAL_HA"]].sum(axis=1)
    return df.sort_values(["ANP_CODI", "FECHA"]).reset_index(drop=True)


def kpis_inicio(maestro, monitoreo):
    """Indicadores de portada, todos calculados de datos reales."""
    anp_monitoreadas = monitoreo["ANP_CODI"].nunique()
    defo_historica = float(maestro["AREA_DEFO_TOTAL"].sum())

    ultimo_mes = monitoreo["MES_EVALUADO"].max()
    ultimo = monitoreo.loc[monitoreo["MES_EVALUADO"].eq(ultimo_mes)]
    prediccion_proximo = float(ultimo["PREDICCION_HA"].sum())
    anp_criticas = int(ultimo["RIESGO_ESTIMADO"].eq("CRÍTICO").sum())
    con_alerta = int(ultimo["TIPO_ALERTA"].isin(TIPOS_ALERTA).sum())

    return {
        "anp_monitoreadas": anp_monitoreadas,
        "anp_total_maestro": maestro["ANP_CODI"].nunique(),
        "defo_historica_ha": defo_historica,
        "anios": f"{int(maestro['ANIO'].min())}–{int(maestro['ANIO'].max())}",
        "ultimo_mes": ultimo_mes,
        "prediccion_proximo_ha": prediccion_proximo,
        "anp_criticas": anp_criticas,
        "con_alerta": con_alerta,
        "dist_riesgo": (
            ultimo["RIESGO_ESTIMADO"]
            .value_counts()
            .reindex(ORDEN_RIESGO, fill_value=0)
        ),
    }


def serie_mensual(maestro, columna, codigos=None):
    """Serie temporal mensual (suma) de una columna del maestro."""
    datos = maestro
    if codigos:
        datos = datos.loc[datos["ANP_CODI"].isin(codigos)]
    return (
        datos.groupby("FECHA")[columna].sum().reset_index()
        if columna in maestro.columns
        else pd.DataFrame(columns=["FECHA", columna])
    )


def comparacion_anp(maestro, columna="AREA_DEFO_TOTAL"):
    """Total por ANP de una columna, para comparar áreas."""
    comp = (
        maestro.groupby(["ANP_CODI", "ANP"])[columna]
        .sum()
        .reset_index()
        .sort_values(columna, ascending=False)
    )
    return comp
