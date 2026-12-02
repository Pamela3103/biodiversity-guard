
import streamlit as st
import pandas as pd

from components.header import render_header

from services.api_client import (
    obtener_anp,
    obtener_historico,
    obtener_alertas,
    obtener_predicciones_frente1,
    obtener_predicciones_frente2
)

from services.data_service import ANP_MODELO


# ============================================================
# PALETA INSTITUCIONAL
# ============================================================

VERDE_OSCURO = "#174638"
VERDE = "#26734D"
ROJO = "#C43D48"
NARANJA = "#E69A32"

COLORES_PRIORIDAD = {
    "URGENTE": ROJO,
    "ATENCION": NARANJA,
    "NORMAL": VERDE
}


# ============================================================
# ENCABEZADO
# ============================================================

render_header(
    "Reportes",
    "Consulta y exportación de información histórica y resultados predictivos."
)


# ============================================================
# FUNCIONES AUXILIARES
# ============================================================

def crear_dataframe(datos):
    """Convierte la respuesta de la API en DataFrame."""

    if datos is None:
        return pd.DataFrame()

    if isinstance(datos, pd.DataFrame):
        return datos.copy()

    return pd.DataFrame(datos)


def convertir_fecha(df, columnas):
    """Convierte las columnas de fecha disponibles."""

    df = df.copy()

    for columna in columnas:
        if columna in df.columns:
            df[columna] = pd.to_datetime(
                df[columna],
                errors="coerce"
            )

    return df


def generar_csv(df):
    """Genera un archivo CSV descargable."""

    return df.to_csv(
        index=False,
        encoding="utf-8-sig"
    ).encode("utf-8-sig")


def aplicar_colores_prioridad(df):
    """Aplica la paleta semáforo a la prioridad operativa."""

    columna = "Prioridad operativa"

    if columna not in df.columns:
        return df.style

    def colorear(valor):

        valor = str(valor).upper().strip()

        color = COLORES_PRIORIDAD.get(valor)

        if color is None:
            return ""

        return (
            f"background-color: {color};"
            "color: white;"
            "font-weight: bold;"
            "text-align: center;"
        )

    return df.style.map(
        colorear,
        subset=[columna]
    )


def obtener_nombre_anp(catalogo):
    """Construye un diccionario código-nombre desde el catálogo."""

    if not catalogo:
        return {}

    df = crear_dataframe(catalogo)

    if not {"anp_codi", "anp_nombre"}.issubset(df.columns):
        return {}

    return dict(
        zip(
            df["anp_codi"].astype(str),
            df["anp_nombre"].astype(str)
        )
    )


def construir_informe_mensual(historico, alertas):
    """
    Combina los datos históricos con los resultados de monitoreo.

    Relación:
        datos_historicos.fecha = alertas.fecha_evaluada

    Conserva todos los meses históricos, aunque no tengan
    todavía una evaluación o predicción asociada.
    """

    if historico.empty:
        return pd.DataFrame()

    historico = historico.copy()
    alertas = alertas.copy()

    historico = convertir_fecha(
        historico,
        ["fecha"]
    )

    alertas = convertir_fecha(
        alertas,
        ["fecha_evaluada", "fecha_objetivo"]
    )

    if "fecha" not in historico.columns:
        return historico

    if (
        "anp_codi" not in historico.columns
        or "anp_codi" not in alertas.columns
        or "fecha_evaluada" not in alertas.columns
    ):
        return historico

    # Evitar duplicados en la relación por ANP y periodo.

    duplicados = alertas.duplicated(
        subset=["anp_codi", "fecha_evaluada"],
        keep=False
    )

    if duplicados.any():

        st.warning(
            "La consulta de monitoreo contiene más de un registro "
            "para alguna ANP y fecha. Se conservará el primer "
            "registro de cada combinación para evitar duplicar "
            "filas del informe."
        )

        alertas = alertas.drop_duplicates(
            subset=["anp_codi", "fecha_evaluada"],
            keep="first"
        )

    columnas_alertas = [
        "anp_codi",
        "fecha_evaluada",
        "fecha_objetivo",
        "hectareas_estimadas",
        "umbral_p75_ha",
        "supera_umbral_p75",
        "nivel_riesgo_estimado",
        "prioridad_operativa"
    ]

    columnas_disponibles = [
        columna
        for columna in columnas_alertas
        if columna in alertas.columns
    ]

    alertas = alertas[columnas_disponibles]

    # Relacionar histórico y monitoreo.

    informe = historico.merge(
        alertas,
        left_on=["anp_codi", "fecha"],
        right_on=["anp_codi", "fecha_evaluada"],
        how="left",
        suffixes=("", "_monitoreo")
    )

    # Primero los periodos históricos más recientes.

    informe = informe.sort_values(
        "fecha",
        ascending=False,
        na_position="last"
    ).reset_index(drop=True)

    return informe


# ============================================================
# CATÁLOGO DE ANP Y SELECTOR
# ============================================================

catalogo_anp = obtener_anp()

nombres_anp = obtener_nombre_anp(catalogo_anp)

opciones_anp = list(ANP_MODELO)

if not opciones_anp:

    st.error("No hay ANP configuradas para los modelos.")
    st.stop()


st.divider()

st.subheader("Área Natural Protegida")

st.caption(
    "Selecciona una ANP para consultar su informe, "
    "sus datos históricos y las predicciones generadas."
)

anp_seleccionada = st.selectbox(
    "ANP",
    options=opciones_anp,
    index=0,
    format_func=lambda codigo: (
        f"{nombres_anp[codigo]} ({codigo})"
        if codigo in nombres_anp
        else codigo
    ),
    key="reportes_anp"
)


# ============================================================
# CONSULTAR DATOS DE LA ANP SELECCIONADA
# ============================================================

with st.spinner(
    f"Consultando información de {anp_seleccionada}..."
):

    datos_historicos = obtener_historico(
        anp_codi=anp_seleccionada
    )

    datos_alertas = obtener_alertas(
        anp_codi=anp_seleccionada,
        ultimo_periodo=False
    )

    datos_f1 = obtener_predicciones_frente1(
        anp_codi=anp_seleccionada
    )

    datos_f2 = obtener_predicciones_frente2(
        anp_codi=anp_seleccionada
    )


if any(
    dato is None
    for dato in [
        datos_historicos,
        datos_alertas,
        datos_f1,
        datos_f2
    ]
):

    st.error(
        "No fue posible recuperar toda la información de la ANP. "
        "Verifica la conexión con la API."
    )

    st.stop()


# ============================================================
# CONVERTIR RESPUESTAS
# ============================================================

df_historico = crear_dataframe(datos_historicos)
df_alertas = crear_dataframe(datos_alertas)
df_f1 = crear_dataframe(datos_f1)
df_f2 = crear_dataframe(datos_f2)


# ============================================================
# PREPARAR FECHAS
# ============================================================

df_historico = convertir_fecha(
    df_historico,
    ["fecha"]
)

df_alertas = convertir_fecha(
    df_alertas,
    ["fecha_evaluada", "fecha_objetivo"]
)

df_f1 = convertir_fecha(
    df_f1,
    ["fecha_objetivo"]
)

df_f2 = convertir_fecha(
    df_f2,
    ["fecha_observacion"]
)


# ============================================================
# NORMALIZAR PRIORIDAD Y RIESGO
# ============================================================

if "prioridad_operativa" in df_alertas.columns:

    df_alertas["prioridad_operativa"] = (
        df_alertas["prioridad_operativa"]
        .astype(str)
        .str.upper()
        .str.strip()
        .replace({
            "ATENCIÓN": "ATENCION"
        })
    )


if "nivel_riesgo_estimado" in df_alertas.columns:

    df_alertas["nivel_riesgo_estimado"] = (
        df_alertas["nivel_riesgo_estimado"]
        .astype(str)
        .str.upper()
        .str.strip()
        .replace({
            "CRITICO": "CRÍTICO"
        })
    )


# ============================================================
# 01. INFORME POR ANP
# ============================================================

st.divider()

st.subheader("01. Informe por ANP")

st.caption(
    "Presenta una visión mensual del comportamiento de la ANP, "
    "integrando la deforestación observada con las estimaciones "
    "y evaluaciones de riesgo disponibles."
)

st.markdown(
    f"**{nombres_anp.get(anp_seleccionada, anp_seleccionada)} "
    f"({anp_seleccionada})**"
)


# Construir informe consolidado

df_informe = construir_informe_mensual(
    df_historico,
    df_alertas
)


if not df_informe.empty:

    columnas_informe = {
        "fecha": "Periodo histórico",
        "fecha_objetivo": "Periodo objetivo",
        "area_defo_total": "Deforestación observada (ha)",
        "num_eventos": "Eventos",
        "hectareas_estimadas": "Deforestación estimada (ha)",
        "umbral_p75_ha": "Umbral P75 (ha)",
        "supera_umbral_p75": "Supera umbral",
        "nivel_riesgo_estimado": "Nivel de riesgo",
        "prioridad_operativa": "Prioridad operativa"
    }

    columnas_disponibles = [
        columna
        for columna in columnas_informe
        if columna in df_informe.columns
    ]

    df_tabla_informe = df_informe[
        columnas_disponibles
    ].rename(
        columns=columnas_informe
    )

    # Formatear fechas para mostrar año y mes.

    for columna in [
        "Periodo histórico",
        "Periodo objetivo"
    ]:

        if columna in df_tabla_informe.columns:

            df_tabla_informe[columna] = (
                pd.to_datetime(
                    df_tabla_informe[columna],
                    errors="coerce"
                ).dt.strftime("%Y-%m")
            )

    # Aplicar colores semáforo a prioridad operativa.

    st.dataframe(
        aplicar_colores_prioridad(
            df_tabla_informe
        ),
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "Descargar informe de ANP (CSV)",
        data=generar_csv(df_tabla_informe),
        file_name=f"informe_{anp_seleccionada}.csv",
        mime="text/csv"
    )

else:

    st.info(
        "No existen datos históricos disponibles para esta ANP."
    )


# ============================================================
# 02. DATOS HISTÓRICOS
# ============================================================

st.divider()

st.subheader("02. Datos históricos")

st.caption(
    "Consulta los registros originales utilizados por el sistema. "
    "Incluyen las variables de deforestación, eventos y condiciones "
    "ambientales registradas para la ANP."
)


if not df_historico.empty:

    # Única tarjeta de resumen.

    st.metric(
        "Registros históricos",
        len(df_historico)
    )

    # Ordenar del periodo más reciente al más antiguo.

    df_historico = df_historico.sort_values(
        "fecha",
        ascending=False,
        na_position="last"
    ).reset_index(drop=True)

    st.dataframe(
        df_historico,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "Descargar datos históricos (CSV)",
        data=generar_csv(df_historico),
        file_name=f"datos_historicos_{anp_seleccionada}.csv",
        mime="text/csv"
    )

else:

    st.info(
        "No existen registros históricos para esta ANP."
    )


# ============================================================
# 03. EXPORTAR PREDICCIONES
# ============================================================

st.divider()

st.subheader("03. Exportar predicciones")

st.caption(
    "Descarga los resultados generados por los modelos predictivos "
    "para la ANP seleccionada. Cada archivo contiene los resultados "
    "del modelo correspondiente."
)


col_f1, col_f2 = st.columns(2)


with col_f1:

    st.markdown("##### Frente 1 — Random Forest")

    st.caption(
        "Estimación de las hectáreas de deforestación "
        "para el periodo objetivo."
    )

    st.metric(
        "Predicciones generadas",
        len(df_f1)
    )

    if not df_f1.empty:

        st.download_button(
            "Descargar predicciones F1 (CSV)",
            data=generar_csv(df_f1),
            file_name=f"predicciones_F1_{anp_seleccionada}.csv",
            mime="text/csv",
            use_container_width=True
        )

    else:

        st.info(
            "No hay predicciones F1 disponibles."
        )


with col_f2:

    st.markdown("##### Frente 2 — CatBoost")

    st.caption(
        "Clasificación del nivel de riesgo estimado "
        "para la ANP."
    )

    st.metric(
        "Predicciones generadas",
        len(df_f2)
    )

    if not df_f2.empty:

        st.download_button(
            "Descargar predicciones F2 (CSV)",
            data=generar_csv(df_f2),
            file_name=f"predicciones_F2_{anp_seleccionada}.csv",
            mime="text/csv",
            use_container_width=True
        )

    else:

        st.info(
            "No hay predicciones F2 disponibles."
        )
