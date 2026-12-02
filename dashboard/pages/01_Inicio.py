
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from components.header import render_header
from services.data_service import (
    obtener_resumen_general,
    obtener_serie_historica
)


# ============================================================
# ENCABEZADO
# ============================================================

render_header(
    "Resumen general",
    "Monitoreo y situación actual de las Áreas Naturales Protegidas."
)


# ============================================================
# OBTENER DATOS
# ============================================================

resumen = obtener_resumen_general()

if resumen is None:
    st.warning(
        "No se pudo obtener la información del monitoreo. "
        "Verifica la conexión con la API."
    )
    st.stop()

df_alertas = resumen["alertas"].copy()
df_f1 = resumen["predicciones_f1"].copy()

fecha_evaluada = resumen["fecha_evaluada"]
fecha_objetivo = resumen["fecha_objetivo"]

df_historico = obtener_serie_historica()


# ============================================================
# PERIODOS DINÁMICOS
# ============================================================

meses = [
    "enero", "febrero", "marzo", "abril",
    "mayo", "junio", "julio", "agosto",
    "septiembre", "octubre", "noviembre", "diciembre"
]

nombre_periodo = (
    f"{meses[fecha_evaluada.month - 1].capitalize()} "
    f"{fecha_evaluada.year}"
)

nombre_objetivo = (
    f"{meses[fecha_objetivo.month - 1].capitalize()} "
    f"{fecha_objetivo.year}"
)

st.caption(
    f"Último periodo monitoreado: **{nombre_periodo}**"
)


# ============================================================
# CÁLCULO DE INDICADORES
# ============================================================

# KPI 1: ANP monitoreadas
total_anp = df_alertas["anp_codi"].nunique()


# KPI 2: Hectáreas pronosticadas para el siguiente mes
hectareas_pronosticadas = (
    pd.to_numeric(
        df_f1["hectareas_estimadas"],
        errors="coerce"
    ).sum()
)


# KPI 3: ANP con riesgo ALTO o CRÍTICO
riesgos_altos = (
    df_alertas["nivel_riesgo_estimado"]
    .astype(str)
    .str.upper()
    .isin(["ALTO", "CRÍTICO", "CRITICO"])
)

total_riesgos_altos = df_alertas.loc[
    riesgos_altos, "anp_codi"
].nunique()


# KPI 4: ANP que superan el umbral de deforestación
alertas_deforestacion = (
    df_alertas["supera_umbral_p75"]
    .fillna(False)
    .astype(bool)
)

total_alertas = df_alertas.loc[
    alertas_deforestacion, "anp_codi"
].nunique()


# ============================================================
# INDICADORES PRINCIPALES
# ============================================================

st.subheader("Indicadores principales")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "ANP monitoreadas",
        total_anp,
        help="Áreas Naturales Protegidas incluidas en el monitoreo."
    )

with col2:
    st.metric(
        "Pérdida forestal pronosticada",
        f"{hectareas_pronosticadas:,.2f} ha",
        help=f"Total estimado para {nombre_objetivo} según F1."
    )

with col3:
    st.metric(
        "ANP con riesgo alto o crítico",
        total_riesgos_altos,
        help="ANP clasificadas con riesgo ALTO o CRÍTICO por F2."
    )

with col4:
    st.metric(
        "ANP que superan el umbral de deforestación",
        int(total_alertas),
        help=(
            "ANP cuya pérdida forestal pronosticada por F1 "
            "supera el umbral P75 correspondiente al mes pronosticado."
        )
    )

st.caption(
    f"Pronóstico de pérdida de cobertura forestal para: "
    f"**{nombre_objetivo}**"
)


# ============================================================
# GRÁFICOS
# ============================================================

st.divider()
st.subheader("Comportamiento de la deforestación y riesgo")

col_historico, col_riesgo = st.columns(2)


# ------------------------------------------------------------
# GRÁFICO 1: DEFORESTACIÓN HISTÓRICA
# ------------------------------------------------------------

with col_historico:

    st.markdown("**Evolución de la deforestación**")

    if (
        df_historico is not None
        and not df_historico.empty
    ):

        fecha_inicio = df_historico["Mes"].min()
        fecha_fin = df_historico["Mes"].max()

        periodo_historico = (
            f"{meses[fecha_inicio.month - 1].capitalize()} "
            f"{fecha_inicio.year} – "
            f"{meses[fecha_fin.month - 1].capitalize()} "
            f"{fecha_fin.year}"
        )

        st.caption(periodo_historico)

        fig_historico = px.line(
            df_historico,
            x="Mes",
            y="Hectareas",
            markers=False,
            labels={
                "Mes": "Mes",
                "Hectareas": "Hectáreas deforestadas"
            }
        )

        fig_historico.update_traces(
            line=dict(
                color="#26734D",
                width=2.5
            ),
            hovertemplate=(
                "<b>%{x|%B %Y}</b><br>"
                "Deforestación: %{y:,.2f} ha"
                "<extra></extra>"
            )
        )

        fig_historico.update_layout(
            height=350,
            margin=dict(l=10, r=10, t=20, b=10),
            hovermode="x unified",
            showlegend=False,
            xaxis=dict(
                title="Mes",
                tickformat="%b %Y",
                showgrid=False
            ),
            yaxis=dict(
                title="Hectáreas",
                rangemode="tozero",
                gridcolor="#E8EDEA"
            ),
            plot_bgcolor="white",
            paper_bgcolor="white",
            font=dict(
                family="Arial",
                color="#34443B"
            )
        )

        st.plotly_chart(
            fig_historico,
            use_container_width=True
        )

    else:
        st.info(
            "No hay información histórica disponible para mostrar."
        )


# ------------------------------------------------------------
# GRÁFICO 2: DISTRIBUCIÓN DE RIESGO F2
# ------------------------------------------------------------

with col_riesgo:

    st.markdown("**Distribución de niveles de riesgo**")

    st.caption(
        f"Último periodo monitoreado: {nombre_periodo}"
    )

    categorias_riesgo = [
        "BAJO",
        "MODERADO",
        "ALTO",
        "CRÍTICO"
    ]

    conteo_riesgo = (
        df_alertas["nivel_riesgo_estimado"]
        .astype(str)
        .str.upper()
        .replace({"CRITICO": "CRÍTICO"})
        .value_counts()
        .reindex(categorias_riesgo, fill_value=0)
    )

    colores_riesgo = {
        "BAJO": "#39845D",
        "MODERADO": "#D9AC32",
        "ALTO": "#D16A24",
        "CRÍTICO": "#A83243"
    }

    fig_riesgo = go.Figure(
        data=[
            go.Pie(
                labels=categorias_riesgo,
                values=conteo_riesgo.values,
                hole=0.62,
                marker=dict(
                    colors=[
                        colores_riesgo[categoria]
                        for categoria in categorias_riesgo
                    ],
                    line=dict(
                        color="white",
                        width=2
                    )
                ),
                textinfo="value",
                textposition="inside",
                hovertemplate=(
                    "<b>%{label}</b><br>"
                    "ANP: %{value}<br>"
                    "Porcentaje: %{percent}"
                    "<extra></extra>"
                )
            )
        ]
    )

    fig_riesgo.update_layout(
        height=350,
        margin=dict(l=10, r=10, t=20, b=10),
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=-0.12,
            xanchor="center",
            x=0.5
        ),
        annotations=[
            dict(
                text=f"<b>{total_anp}</b><br>ANP",
                x=0.5,
                y=0.5,
                showarrow=False,
                font=dict(
                    size=18,
                    color="#34443B"
                )
            )
        ],
        paper_bgcolor="white",
        font=dict(
            family="Arial",
            color="#34443B"
        )
    )

    st.plotly_chart(
        fig_riesgo,
        use_container_width=True
    )


# ============================================================
# TABLA DE ALERTAS Y RECOMENDACIONES
# ============================================================

st.divider()
st.subheader("ANP que requieren atención")

st.caption(
    "Áreas Naturales Protegidas ordenadas según su prioridad "
    "operativa y las condiciones detectadas por los modelos."
)


# ------------------------------------------------------------
# GENERAR MOTIVO Y RECOMENDACIÓN
# ------------------------------------------------------------

def obtener_motivo_y_accion(fila):

    riesgo = (
        str(fila["nivel_riesgo_estimado"])
        .strip()
        .upper()
        .replace("CRITICO", "CRÍTICO")
    )

    hectareas = pd.to_numeric(
        fila["hectareas_estimadas"],
        errors="coerce"
    )

    umbral = pd.to_numeric(
        fila["umbral_p75_ha"],
        errors="coerce"
    )

    supera_p75 = (
        pd.notna(fila["supera_umbral_p75"])
        and bool(fila["supera_umbral_p75"])
    )

    supera_150 = (
        pd.notna(umbral)
        and pd.notna(hectareas)
        and hectareas >= umbral * 1.50
    )

    motivos = []

    if riesgo == "CRÍTICO":
        motivos.append("Riesgo crítico F2")
    elif riesgo == "ALTO":
        motivos.append("Riesgo alto F2")

    if supera_150:
        motivos.append("Supera P75 en 50% o más")
    elif supera_p75:
        motivos.append("Supera umbral P75")

    # Prioridad URGENTE
    if riesgo == "CRÍTICO" or supera_150:

        accion = (
            "Priorizar verificación en campo y confirmar "
            "los focos detectados."
        )

    # Prioridad ATENCIÓN
    elif riesgo == "ALTO" and supera_p75:

        accion = (
            "Verificar focos de deforestación y reforzar "
            "el patrullaje preventivo."
        )

    elif riesgo == "ALTO":

        accion = (
            "Programar patrullaje preventivo y revisar "
            "posibles señales de incursión."
        )

    elif supera_p75:

        accion = (
            "Validar la pérdida estimada con información "
            "satelital reciente."
        )

    # Prioridad NORMAL
    else:

        accion = (
            "Mantener el monitoreo periódico y el seguimiento "
            "de los indicadores del área."
        )

    motivo = (
        " + ".join(motivos)
        if motivos
        else "Sin alertas detectadas"
    )

    return motivo, accion


# ------------------------------------------------------------
# PREPARAR TABLA
# ------------------------------------------------------------

df_tabla = df_alertas.copy()

resultados = df_tabla.apply(
    obtener_motivo_y_accion,
    axis=1
)

df_tabla["Motivo"] = [
    resultado[0] for resultado in resultados
]

df_tabla["¿Qué hacer?"] = [
    resultado[1] for resultado in resultados
]

# Encabezados más descriptivos y periodos diferenciados
df_tabla = df_tabla.rename(
    columns={
        "anp_nombre": "ANP",
        "anp_codi": "Código",
        "nivel_riesgo_estimado": "Riesgo actual (F2)",
        "hectareas_estimadas": "Pronóstico F1 (ha)",
        "umbral_p75_ha": f"Umbral P75 ({nombre_objetivo}) (ha)",
        "prioridad_operativa": "Prioridad operativa"
    }
)

columna_umbral = f"Umbral P75 ({nombre_objetivo}) (ha)"

columnas_tabla = [
    "ANP",
    "Código",
    "Riesgo actual (F2)",
    "Pronóstico F1 (ha)",
    columna_umbral,
    "Motivo",
    "Prioridad operativa",
    "¿Qué hacer?"
]

df_tabla = df_tabla[columnas_tabla]


# ------------------------------------------------------------
# ORDENAR POR PRIORIDAD
# ------------------------------------------------------------

orden_prioridad = {
    "URGENTE": 0,
    "ATENCION": 1,
    "NORMAL": 2
}

df_tabla["_orden"] = (
    df_tabla["Prioridad operativa"]
    .map(orden_prioridad)
    .fillna(3)
)

df_tabla = (
    df_tabla
    .sort_values(
        ["_orden", "Pronóstico F1 (ha)"],
        ascending=[True, False]
    )
    .drop(columns="_orden")
    .reset_index(drop=True)
)


# ------------------------------------------------------------
# RESUMEN DE PRIORIDADES
# ------------------------------------------------------------

total_urgentes = (
    df_tabla["Prioridad operativa"] == "URGENTE"
).sum()

total_atencion = (
    df_tabla["Prioridad operativa"] == "ATENCION"
).sum()

total_normales = (
    df_tabla["Prioridad operativa"] == "NORMAL"
).sum()

col_urgente, col_atencion, col_normal = st.columns(3)

with col_urgente:
    st.metric(
        "Prioridad urgente",
        int(total_urgentes)
    )

with col_atencion:
    st.metric(
        "Requieren atención",
        int(total_atencion)
    )

with col_normal:
    st.metric(
        "Prioridad normal",
        int(total_normales)
    )


# ------------------------------------------------------------
# LEYENDA DEL SEMÁFORO OPERATIVO
# ------------------------------------------------------------

st.markdown("**Semáforo de prioridad operativa**")

leyenda_urgente, leyenda_atencion, leyenda_normal = st.columns(3)

with leyenda_urgente:
    st.markdown(
        "<span style='color:#A61B1B; font-weight:700;'>"
        "🟥 URGENTE</span>",
        unsafe_allow_html=True
    )
    st.caption("Requiere intervención prioritaria.")

with leyenda_atencion:
    st.markdown(
        "<span style='color:#8A5700; font-weight:700;'>"
        "🟨 ATENCIÓN</span>",
        unsafe_allow_html=True
    )
    st.caption("Requiere seguimiento y verificación.")

with leyenda_normal:
    st.markdown(
        "<span style='color:#216B40; font-weight:700;'>"
        "🟩 NORMAL</span>",
        unsafe_allow_html=True
    )
    st.caption("Continúa con monitoreo periódico.")


# ------------------------------------------------------------
# MOSTRAR TABLA
# ------------------------------------------------------------

incluir_normales = st.checkbox(
    "Incluir ANP con prioridad normal",
    value=False
)

if not incluir_normales:
    df_mostrar = df_tabla[
        df_tabla["Prioridad operativa"] != "NORMAL"
    ].copy()
else:
    df_mostrar = df_tabla.copy()


if df_mostrar.empty:

    st.success(
        "No se identificaron ANP que requieran atención "
        "en el último periodo monitoreado."
    )

else:

    # ========================================================
    # ESTILOS DE ALERTAS: PALETA SEMÁFORO
    # ========================================================

    colores_prioridad = {
        "URGENTE": (
            "background-color: #FCE4E4; "
            "color: #A61B1B; font-weight: bold"
        ),
        "ATENCION": (
            "background-color: #FFF1CC; "
            "color: #8A5700; font-weight: bold"
        ),
        "NORMAL": (
            "background-color: #DDF2E5; "
            "color: #216B40; font-weight: bold"
        )
    }

    colores_riesgo_tabla = {
        "BAJO": "background-color: #DDF2E5; color: #216B40",
        "MODERADO": "background-color: #FFF1CC; color: #8A5700",
        "ALTO": "background-color: #FCE2CC; color: #A94E0B",
        "CRÍTICO": "background-color: #FCE4E4; color: #A61B1B",
        "CRITICO": "background-color: #FCE4E4; color: #A61B1B"
    }

    estilo_tabla = (
        df_mostrar.style
        .map(
            lambda valor: colores_prioridad.get(valor, ""),
            subset=["Prioridad operativa"]
        )
        .map(
            lambda valor: colores_riesgo_tabla.get(
                str(valor).strip().upper(), ""
            ),
            subset=["Riesgo actual (F2)"]
        )
    )

    st.dataframe(
        estilo_tabla,
        hide_index=True,
        use_container_width=True,
        height=450,
        column_config={
            "ANP": st.column_config.TextColumn(
                "Área Natural Protegida",
                width="medium"
            ),
            "Código": st.column_config.TextColumn(
                "Código",
                width="small"
            ),
            "Riesgo actual (F2)": st.column_config.TextColumn(
                "Riesgo actual (F2)",
                width="small"
            ),
            "Pronóstico F1 (ha)": st.column_config.NumberColumn(
                "Pronóstico F1 (ha)",
                format="%.2f"
            ),
            columna_umbral: st.column_config.NumberColumn(
                columna_umbral,
                format="%.2f"
            ),
            "Motivo": st.column_config.TextColumn(
                "Motivo de alerta",
                width="medium"
            ),
            "Prioridad operativa": st.column_config.TextColumn(
                "Prioridad operativa",
                width="small"
            ),
            "¿Qué hacer?": st.column_config.TextColumn(
                "Recomendación operativa",
                width="large"
            )
        }
    )
