
import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from components.header import render_header
from services.data_service import obtener_resumen_general


# ============================================================
# CONFIGURACIÓN VISUAL
# ============================================================

st.markdown(
    """
    <style>
    .indicador-card {
        padding: 17px 18px;
        border-radius: 10px;
        min-height: 105px;
        border: 1px solid transparent;
    }

    .indicador-card .titulo {
        font-size: 13px;
        font-weight: 600;
        margin-bottom: 9px;
    }

    .indicador-card .valor {
        font-size: 31px;
        font-weight: 600;
        line-height: 1.1;
    }

    .card-neutro {
        background-color: #FFFFFF;
        border-color: #DCE3DF;
        color: #34433D;
    }

    .card-urgente {
        background-color: #FBE9EA;
        border-color: #EBC4C8;
        color: #B83240;
    }

    .card-atencion {
        background-color: #FFF0DE;
        border-color: #F0D5B2;
        color: #B66B19;
    }

    .card-normal {
        background-color: #E6F2EA;
        border-color: #C9E2D1;
        color: #28764F;
    }

    .prioridad-texto {
        font-weight: 700;
    }
    </style>
    """,
    unsafe_allow_html=True
)


# ============================================================
# ENCABEZADO
# ============================================================

render_header(
    "¿Qué hacer?",
    "Interpretación de alertas y recomendaciones para la "
    "toma de decisiones en las Áreas Naturales Protegidas."
)


# ============================================================
# OBTENER INFORMACIÓN DEL ÚLTIMO PERIODO
# ============================================================

with st.spinner("Consultando el estado actual del monitoreo..."):
    resumen = obtener_resumen_general()


if resumen is None:
    st.error(
        "No fue posible recuperar el resumen de alertas. "
        "Verifica que la API esté disponible."
    )
    st.stop()


df_alertas = pd.DataFrame(
    resumen.get("alertas", [])
)


if df_alertas.empty:
    st.warning(
        "No hay alertas disponibles para el último periodo."
    )
    st.stop()


# ============================================================
# PREPARAR DATOS
# ============================================================

df_alertas = df_alertas.copy()

columnas_requeridas = [
    "anp_codi",
    "nivel_riesgo_estimado",
    "hectareas_estimadas",
    "umbral_p75_ha",
    "prioridad_operativa"
]

columnas_faltantes = [
    columna
    for columna in columnas_requeridas
    if columna not in df_alertas.columns
]

if columnas_faltantes:
    st.error(
        "La información de alertas no contiene las columnas "
        f"necesarias: {', '.join(columnas_faltantes)}."
    )
    st.stop()


df_alertas["anp_codi"] = (
    df_alertas["anp_codi"]
    .astype(str)
    .str.strip()
)

df_alertas["prioridad_operativa"] = (
    df_alertas["prioridad_operativa"]
    .astype(str)
    .str.upper()
    .str.strip()
    .replace({
        "ATENCIÓN": "ATENCION"
    })
)

df_alertas["nivel_riesgo_estimado"] = (
    df_alertas["nivel_riesgo_estimado"]
    .astype(str)
    .str.upper()
    .str.strip()
    .replace({
        "CRITICO": "CRÍTICO"
    })
)

df_alertas["hectareas_estimadas"] = pd.to_numeric(
    df_alertas["hectareas_estimadas"],
    errors="coerce"
)

df_alertas["umbral_p75_ha"] = pd.to_numeric(
    df_alertas["umbral_p75_ha"],
    errors="coerce"
)

# Evitar duplicados por ANP
df_alertas = df_alertas.drop_duplicates(
    subset=["anp_codi"],
    keep="last"
).copy()


# ============================================================
# FECHAS DEL MONITOREO
# ============================================================

fecha_evaluada = pd.to_datetime(
    resumen.get("fecha_evaluada"),
    errors="coerce"
)

fecha_objetivo = pd.to_datetime(
    resumen.get("fecha_objetivo"),
    errors="coerce"
)

meses_espanol = [
    "enero", "febrero", "marzo", "abril",
    "mayo", "junio", "julio", "agosto",
    "septiembre", "octubre", "noviembre", "diciembre"
]


def formatear_periodo(fecha):
    if pd.isna(fecha):
        return "Último periodo disponible"

    return (
        f"{meses_espanol[fecha.month - 1].capitalize()} "
        f"{fecha.year}"
    )


periodo_texto = formatear_periodo(fecha_evaluada)


# ============================================================
# 1. SITUACIÓN ACTUAL DEL MONITOREO
# ============================================================

st.divider()

st.subheader(
    f"Situación actual del monitoreo — {periodo_texto}"
)

st.caption(
    "Distribución de las Áreas Naturales Protegidas según su "
    "prioridad operativa. Se considera el riesgo F2 del periodo "
    "evaluado y el pronóstico F1 para el mes siguiente."
)

conteo_prioridades = (
    df_alertas["prioridad_operativa"]
    .value_counts()
)

total_anp = df_alertas["anp_codi"].nunique()

total_urgentes = int(
    conteo_prioridades.get("URGENTE", 0)
)

total_atencion = int(
    conteo_prioridades.get("ATENCION", 0)
)

total_normales = int(
    conteo_prioridades.get("NORMAL", 0)
)


def mostrar_indicador(titulo, valor, clase):
    st.markdown(
        f"""
        <div class="indicador-card {clase}">
            <div class="titulo">{titulo}</div>
            <div class="valor">{valor}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


col1, col2, col3, col4 = st.columns(4)

with col1:
    mostrar_indicador(
        "ANP monitoreadas",
        total_anp,
        "card-neutro"
    )

with col2:
    mostrar_indicador(
        "URGENTE",
        total_urgentes,
        "card-urgente"
    )

with col3:
    mostrar_indicador(
        "ATENCIÓN",
        total_atencion,
        "card-atencion"
    )

with col4:
    mostrar_indicador(
        "NORMAL",
        total_normales,
        "card-normal"
    )


# Mensaje general según prioridad
st.markdown(
    "<div style='height: 12px;'></div>",
    unsafe_allow_html=True
)

if total_urgentes > 0:

    st.error(
        f"Se identifican {total_urgentes} ANP con prioridad "
        "URGENTE. Se recomienda revisar sus alertas y evaluar "
        "acciones de verificación."
    )

elif total_atencion > 0:

    st.warning(
        f"Se identifican {total_atencion} ANP que requieren "
        "ATENCIÓN y seguimiento preventivo."
    )

else:

    st.success(
        "Las ANP evaluadas presentan prioridad NORMAL. "
        "Se recomienda mantener el monitoreo habitual."
    )


# ============================================================
# 2. ¿CÓMO SE GENERAN LAS ALERTAS?
# ============================================================

st.divider()

with st.expander(
    "¿Cómo se generan las alertas y cómo se determina la prioridad?"
):

    st.write(
        "Biodiversity Guard combina los resultados de dos modelos "
        "de aprendizaje automático para identificar áreas que "
        "podrían requerir mayor atención."
    )

    col_f1, col_f2 = st.columns(2)

    with col_f1:

        st.markdown("**F1. Predicción de deforestación**")

        st.write(
            "Estima las hectáreas de pérdida de cobertura forestal "
            "para el siguiente mes."
        )

        st.write(
            "El pronóstico se compara con el umbral P75 "
            "correspondiente al ANP y al mes objetivo."
        )

    with col_f2:

        st.markdown(
            "**F2. Clasificación del riesgo de incursión**"
        )

        st.write(
            "Estima el nivel de riesgo de incursión para el periodo "
            "evaluado, clasificándolo en BAJO, MODERADO, ALTO o CRÍTICO."
        )

        st.write(
            "Su resultado permite identificar áreas que podrían "
            "requerir mayor vigilancia y seguimiento."
        )

    st.markdown("**Reglas de prioridad operativa**")

    df_reglas = pd.DataFrame([
        {
            "Prioridad": "URGENTE",
            "Condición": (
                "F2 CRÍTICO o pronóstico F1 ≥ 1.5 × P75."
            )
        },
        {
            "Prioridad": "ATENCIÓN",
            "Condición": (
                "F2 ALTO o pronóstico F1 > P75, "
                "sin cumplir una condición URGENTE."
            )
        },
        {
            "Prioridad": "NORMAL",
            "Condición": (
                "No se cumple ninguna de las condiciones anteriores."
            )
        }
    ])

    st.dataframe(
        df_reglas,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Cuando se cumple una condición URGENTE, esta prevalece "
        "sobre ATENCIÓN. Las reglas se aplican conjuntamente "
        "a los resultados de F1 y F2."
    )


# ============================================================
# 3. ACCIONES SEGÚN LA PRIORIDAD OPERATIVA
# ============================================================

st.divider()

st.subheader("Acciones según la prioridad operativa")

st.write(
    "Las acciones y responsabilidades propuestas orientan "
    "la atención y el seguimiento de las alertas."
)

df_acciones = pd.DataFrame([
    {
        "Prioridad": "URGENTE",
        "Cuándo aplica": (
            "F2 CRÍTICO o F1 ≥ 1.5 × P75."
        ),
        "Qué hacer": (
            "Revisar la alerta, coordinar su atención y priorizar "
            "la verificación en campo."
        ),
        "Responsable": (
            "Jefatura del ANP + guardaparques de SERNANP."
        )
    },
    {
        "Prioridad": "ATENCIÓN",
        "Cuándo aplica": (
            "F2 ALTO o F1 > P75, sin condición URGENTE."
        ),
        "Qué hacer": (
            "Contrastar la predicción con información disponible, "
            "reforzar la vigilancia y reportar posibles incidencias."
        ),
        "Responsable": (
            "Guardaparques del ANP."
        )
    },
    {
        "Prioridad": "NORMAL",
        "Cuándo aplica": (
            "No se cumplen las condiciones de URGENTE ni ATENCIÓN."
        ),
        "Qué hacer": (
            "Mantener el monitoreo periódico y revisar las "
            "nuevas predicciones y alertas."
        ),
        "Responsable": (
            "Equipo técnico de monitoreo."
        )
    }
])

st.dataframe(
    df_acciones,
    use_container_width=True,
    hide_index=True,
    column_config={
        "Prioridad": st.column_config.TextColumn(
            "Prioridad",
            width="small"
        ),
        "Cuándo aplica": st.column_config.TextColumn(
            "Cuándo aplica",
            width="medium"
        ),
        "Qué hacer": st.column_config.TextColumn(
            "Qué hacer",
            width="large"
        ),
        "Responsable": st.column_config.TextColumn(
            "Quién",
            width="medium"
        )
    }
)

st.caption(
    "Los responsables corresponden a una propuesta funcional "
    "para el proyecto y no sustituyen los protocolos oficiales "
    "de intervención de SERNANP."
)


# ============================================================
# 4. ORIENTACIONES DE SEGUIMIENTO
# ============================================================

st.divider()

st.subheader("Orientaciones de seguimiento")

st.caption(
    "Áreas que requieren atención según los resultados "
    "del último periodo disponible."
)

df_prioritarias = df_alertas[
    df_alertas["prioridad_operativa"].isin(
        ["URGENTE", "ATENCION"]
    )
].copy()

orden_prioridad = {
    "URGENTE": 0,
    "ATENCION": 1
}

df_prioritarias["orden"] = (
    df_prioritarias["prioridad_operativa"]
    .map(orden_prioridad)
)

df_prioritarias = df_prioritarias.sort_values(
    ["orden", "hectareas_estimadas"],
    ascending=[True, False],
    na_position="last"
)

if df_prioritarias.empty:

    st.success(
        "No se identifican ANP con prioridad URGENTE "
        "o ATENCIÓN en el último periodo."
    )

else:

    for _, fila in df_prioritarias.iterrows():

        codigo = fila["anp_codi"]

        nombre = (
            fila["anp_nombre"]
            if "anp_nombre" in fila.index
            and pd.notna(fila["anp_nombre"])
            else codigo
        )

        prioridad = fila["prioridad_operativa"]
        riesgo = fila["nivel_riesgo_estimado"]

        hectareas = fila["hectareas_estimadas"]
        p75 = fila["umbral_p75_ha"]

        motivos = []

        if riesgo == "CRÍTICO":

            motivos.append(
                "presenta riesgo de incursión CRÍTICO"
            )

        elif riesgo == "ALTO":

            motivos.append(
                "presenta riesgo de incursión ALTO"
            )

        if pd.notna(hectareas) and pd.notna(p75):

            if hectareas >= 1.5 * p75:

                motivos.append(
                    "el pronóstico F1 alcanza o supera "
                    "1.5 veces el umbral P75"
                )

            elif hectareas > p75:

                motivos.append(
                    "el pronóstico F1 supera el umbral P75"
                )

        if not motivos:

            motivos.append(
                "presenta una prioridad que requiere seguimiento"
            )

        motivo_texto = " y ".join(motivos)

        if prioridad == "URGENTE":

            st.markdown(
                f"""
                <div style="
                    border-left: 5px solid #C43D48;
                    padding: 12px 16px;
                    margin-bottom: 10px;
                    background-color: rgba(196,61,72,0.07);
                    border-radius: 6px;
                ">
                    <strong style="color:#C43D48;">
                        ● {nombre} ({codigo}) — URGENTE
                    </strong>
                    <p style="margin:8px 0 0 0;">
                        El área {motivo_texto}. Se recomienda
                        revisar la alerta y evaluar una verificación
                        prioritaria en campo.
                    </p>
                </div>
                """,
                unsafe_allow_html=True
            )

        else:

            st.markdown(
                f"""
                <div style="
                    border-left: 5px solid #E69A32;
                    padding: 12px 16px;
                    margin-bottom: 10px;
                    background-color: rgba(230,154,50,0.08);
                    border-radius: 6px;
                ">
                    <strong style="color:#B66B19;">
                        ● {nombre} ({codigo}) — ATENCIÓN
                    </strong>
                    <p style="margin:8px 0 0 0;">
                        El área {motivo_texto}. Se recomienda
                        revisar sus condiciones y reforzar
                        el seguimiento preventivo.
                    </p>
                </div>
                """,
                unsafe_allow_html=True
            )


# ============================================================
# 5. RANKING DE PÉRDIDA PREVISTA
# ============================================================

st.divider()

st.subheader("Ranking de pérdida prevista")

st.caption(
    "Comparación del pronóstico F1 con el umbral P75 "
    "mensual correspondiente a cada ANP."
)

df_ranking = df_alertas.dropna(
    subset=[
        "hectareas_estimadas",
        "umbral_p75_ha"
    ]
).copy()

if df_ranking.empty:

    st.info(
        "No hay información suficiente para comparar "
        "los pronósticos F1 con los umbrales P75."
    )

else:

    # Seleccionar las 10 ANP con mayor pronóstico
    df_ranking = df_ranking.sort_values(
        "hectareas_estimadas",
        ascending=False
    ).head(10)

    # Identificar si supera el umbral mensual
    df_ranking["supera_p75"] = (
        df_ranking["hectareas_estimadas"]
        > df_ranking["umbral_p75_ha"]
    )

    # Orden ascendente para mostrar la barra mayor arriba
    df_ranking = df_ranking.sort_values(
        "hectareas_estimadas",
        ascending=True
    )

    # Etiquetas
    df_ranking["etiqueta"] = (
        df_ranking["anp_codi"].astype(str)
    )

    if "anp_nombre" in df_ranking.columns:

        df_ranking["etiqueta"] = (
            df_ranking["anp_nombre"].fillna(
                df_ranking["anp_codi"]
            ).astype(str)
            + " ("
            + df_ranking["anp_codi"].astype(str)
            + ")"
        )

    # Colores según comparación con P75
    colores_barras = [
        "#D58A36" if supera else "#174638"
        for supera in df_ranking["supera_p75"]
    ]

    fig_ranking = go.Figure()

    # Barras de pronóstico F1
    fig_ranking.add_trace(
        go.Bar(
            x=df_ranking["hectareas_estimadas"],
            y=df_ranking["etiqueta"],
            orientation="h",
            name="Pérdida prevista",
            marker_color=colores_barras,
            text=[
                f"{valor:.2f} ha"
                for valor in df_ranking["hectareas_estimadas"]
            ],
            textposition="outside",
            customdata=df_ranking[
                ["umbral_p75_ha", "supera_p75"]
            ].values,
            hovertemplate=(
                "%{y}<br>"
                "Pronóstico F1: %{x:.2f} ha<br>"
                "Umbral P75: %{customdata[0]:.2f} ha"
                "<extra></extra>"
            )
        )
    )

    # Marcadores violetas del umbral P75
    fig_ranking.add_trace(
        go.Scatter(
            x=df_ranking["umbral_p75_ha"],
            y=df_ranking["etiqueta"],
            mode="markers",
            name="Umbral P75",
            marker=dict(
                symbol="line-ns",
                size=19,
                color="#9566B5",
                line=dict(
                    color="#9566B5",
                    width=3
                )
            ),
            hovertemplate=(
                "%{y}<br>"
                "Umbral P75: %{x:.2f} ha"
                "<extra></extra>"
            )
        )
    )

    fig_ranking.update_layout(
        height=max(400, len(df_ranking) * 48),
        margin=dict(
            l=10,
            r=90,
            t=30,
            b=10
        ),
        xaxis_title="Hectáreas",
        yaxis_title="Área Natural Protegida",
        barmode="overlay",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0
        )
    )

    fig_ranking.update_xaxes(
        rangemode="tozero"
    )

    st.plotly_chart(
        fig_ranking,
        use_container_width=True
    )

    st.caption(
        "Las barras verdes representan pronósticos que no superan "
        "el P75; las naranjas identifican pronósticos superiores "
        "al umbral. Los marcadores violetas representan el P75 "
        "mensual específico de cada ANP."
    )


# ============================================================
# 6. CONSIDERACIONES DEL MODELO
# ============================================================

st.divider()

st.subheader("Consideraciones para la interpretación")

with st.expander("Alcances y limitaciones de las alertas"):

    st.markdown(
        """
        - **Pronóstico F1:** representa una estimación de la pérdida
          de cobertura forestal para el siguiente mes, no un hecho
          confirmado.

        - **Riesgo F2:** representa una clasificación estimada del
          riesgo de incursión. No confirma que haya ocurrido una
          incursión en el área.

        - **Umbral P75:** es una referencia estadística para comparar
          las predicciones. No constituye un límite legal ni una
          cantidad de deforestación permitida.

        - **Verificación:** las alertas deben contrastarse con
          información adicional y, cuando corresponda, con
          verificaciones en campo.

        - **Toma de decisiones:** las acciones presentadas son
          recomendaciones de apoyo. La evaluación y decisión final
          corresponden al personal responsable del área.
        """
    )
