
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from services.data_service import (
    ANP_MODELO,
    obtener_datos_historicos_indicadores
)

from components.header import render_header


# ============================================================
# CONFIGURACIÓN VISUAL
# ============================================================

VERDE_OSCURO = "#174638"
VERDE = "#26734D"
VERDE_CLARO = "#8CB99A"
VERDE_SUAVE = "#DCEBE1"

# Paleta por tipo de actividad
COLORES_ACTIVIDADES = {
    "Agricultura": "#8CB99A",
    "Infraestructura": "#D9AC68",
    "Minería ilegal": "#E58A3A",
    "Tala ilegal": "#E3C64B"
}

# Degradado para el ranking de ANP
DEGRADADO_RANKING = [
    "#DCEBE1",
    "#A8CDB5",
    "#6FA184",
    "#26734D",
    "#174638"
]

COLOR_TEXTO = "#34443B"
COLOR_GRILLA = "#E8EDEA"


# ============================================================
# ENCABEZADO
# ============================================================

render_header(
    "Indicadores ambientales",
    (
        "Explora la evolución histórica de la deforestación, "
        "las actividades asociadas y las condiciones ambientales "
        "en las Áreas Naturales Protegidas monitoreadas."
    )
)


# ============================================================
# OBTENER INFORMACIÓN HISTÓRICA
# ============================================================

@st.cache_data(ttl=300)
def cargar_datos_historicos():
    return obtener_datos_historicos_indicadores()


df_completo = cargar_datos_historicos()


if df_completo is None or df_completo.empty:

    st.warning(
        "No se pudo obtener la información histórica. "
        "Verifica la conexión con la API."
    )

    st.stop()


# ============================================================
# DISPONIBILIDAD TEMPORAL
# ============================================================

fecha_minima = df_completo["fecha"].min().date()
fecha_maxima = df_completo["fecha"].max().date()


# ============================================================
# FILTROS GLOBALES
# ============================================================

st.subheader("Filtros de análisis")

st.caption(
    "Selecciona las Áreas Naturales Protegidas y el periodo "
    "que deseas analizar. Los filtros se aplican a las "
    "cuatro secciones."
)

col_anp, col_fechas = st.columns([1.3, 1])


# ------------------------------------------------------------
# Filtro de Áreas Naturales Protegidas
# ------------------------------------------------------------

with col_anp:

    anps_seleccionadas = st.multiselect(
        "Áreas Naturales Protegidas",
        options=ANP_MODELO,
        default=[],
        help=(
            "Selecciona una o varias ANP para filtrar el análisis. "
            "Si dejas este campo vacío, se consideran las "
            "20 ANP monitoreadas."
        )
    )


# Si no se selecciona ninguna ANP, se consideran todas.
anps_filtro = (
    anps_seleccionadas
    if anps_seleccionadas
    else ANP_MODELO
)


# ------------------------------------------------------------
# Filtro de fechas
# ------------------------------------------------------------

with col_fechas:

    rango_fechas = st.date_input(
        "Periodo de análisis",
        value=(fecha_minima, fecha_maxima),
        min_value=fecha_minima,
        max_value=fecha_maxima,
        format="DD/MM/YYYY",
        help=(
            "Selecciona el rango de fechas dentro de la "
            "cobertura histórica disponible."
        )
    )


# ============================================================
# APLICAR FILTROS
# ============================================================

if len(rango_fechas) != 2:

    st.info(
        "Selecciona una fecha inicial y una fecha final "
        "para visualizar los indicadores."
    )

    st.stop()


fecha_desde, fecha_hasta = rango_fechas


if fecha_desde > fecha_hasta:

    st.error(
        "La fecha inicial no puede ser posterior a la fecha final."
    )

    st.stop()


df = df_completo[
    df_completo["anp_codi"].isin(anps_filtro)
    &
    (df_completo["fecha"] >= pd.Timestamp(fecha_desde))
    &
    (
        df_completo["fecha"]
        < pd.Timestamp(fecha_hasta) + pd.Timedelta(days=1)
    )
].copy()


if df.empty:

    st.warning(
        "No existen registros para los filtros seleccionados."
    )

    st.stop()


# ============================================================
# RESUMEN DEL FILTRO APLICADO
# ============================================================

if anps_seleccionadas:
    texto_anp = f"{len(anps_seleccionadas)} ANP seleccionadas"
else:
    texto_anp = "las 20 ANP monitoreadas"


st.caption(
    f"Analizando **{texto_anp}** "
    f"entre **{fecha_desde.strftime('%d/%m/%Y')}** y "
    f"**{fecha_hasta.strftime('%d/%m/%Y')}**."
)


# ============================================================
# FUNCIONES PARA LOS GRÁFICOS
# ============================================================

def configurar_grafico(fig, altura=370):

    fig.update_layout(
        height=altura,
        margin=dict(l=15, r=15, t=25, b=15),
        plot_bgcolor="white",
        paper_bgcolor="white",
        font=dict(
            family="Arial",
            color=COLOR_TEXTO
        ),
        hoverlabel=dict(
            bgcolor="white",
            font_color=COLOR_TEXTO
        )
    )

    fig.update_xaxes(
        showgrid=False,
        linecolor="#DDE5DF"
    )

    fig.update_yaxes(
        gridcolor=COLOR_GRILLA,
        zeroline=False
    )

    return fig


# ============================================================
# PESTAÑAS DE INDICADORES
# ============================================================

tab_deforestacion, tab_actividades, tab_ambientales, tab_anp = (
    st.tabs([
        "Evolución de deforestación",
        "Actividades asociadas",
        "Variables ambientales",
        "Comparación entre ANP"
    ])
)


# ============================================================
# 01. EVOLUCIÓN DE DEFORESTACIÓN
# ============================================================

with tab_deforestacion:

    st.subheader("Evolución de la deforestación")

    st.markdown(
        """
        Analiza cómo ha cambiado la pérdida de cobertura forestal
        a lo largo del tiempo y cómo varía la cantidad de eventos
        registrados en las ANP seleccionadas.
        """
    )

    st.caption(
        "La línea muestra la superficie deforestada y las barras "
        "representan los eventos registrados. Pasa el cursor sobre "
        "un mes para consultar ambos valores."
    )

    # Agrupación de los registros por mes.
    df_mensual = (
        df.groupby(
            pd.Grouper(key="fecha", freq="MS")
        )
        .agg(
            Hectareas=("area_defo_total", "sum"),
            Eventos=("num_eventos", "sum")
        )
        .reset_index()
        .sort_values("fecha")
    )

    total_hectareas = df_mensual["Hectareas"].sum()
    total_eventos = df_mensual["Eventos"].sum()

    # Indicadores acumulados del periodo.
    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "Deforestación acumulada",
            f"{total_hectareas:,.2f} ha"
        )

    with col2:
        st.metric(
            "Eventos registrados",
            f"{total_eventos:,.0f}"
        )

    st.divider()

    st.markdown(
        "**Deforestación y eventos registrados por mes**"
    )

    fig = go.Figure()

    # Barras: eventos registrados (eje derecho).
    fig.add_trace(
        go.Bar(
            x=df_mensual["fecha"],
            y=df_mensual["Eventos"],
            name="Eventos registrados",
            yaxis="y2",
            marker=dict(
                color=VERDE_CLARO,
                line=dict(width=0)
            ),
            opacity=0.55,
            hovertemplate=(
                "Eventos registrados: %{y:,.0f}"
                "<extra></extra>"
            )
        )
    )

    # Línea: hectáreas deforestadas (eje izquierdo).
    fig.add_trace(
        go.Scatter(
            x=df_mensual["fecha"],
            y=df_mensual["Hectareas"],
            name="Deforestación",
            yaxis="y",
            mode="lines+markers",
            line=dict(
                color=VERDE_OSCURO,
                width=3
            ),
            marker=dict(
                size=6,
                color=VERDE_OSCURO
            ),
            hovertemplate=(
                "Deforestación: %{y:,.2f} ha"
                "<extra></extra>"
            )
        )
    )

    configurar_grafico(fig, altura=430)

    fig.update_layout(
        hovermode="x unified",
        barmode="overlay",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="center",
            x=0.5
        ),
        xaxis=dict(
            title="Mes",
            showgrid=False
        ),
        yaxis=dict(
            title="Hectáreas deforestadas",
            rangemode="tozero",
            gridcolor=COLOR_GRILLA,
            side="left"
        ),
        yaxis2=dict(
            title="Eventos registrados",
            overlaying="y",
            side="right",
            showgrid=False,
            rangemode="tozero"
        )
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.info(
        "Interpretación: los incrementos de la línea indican "
        "meses con mayor superficie deforestada. Las barras "
        "permiten identificar los periodos con más eventos "
        "registrados. Ambos indicadores representan medidas "
        "diferentes y deben analizarse conjuntamente."
    )


# ============================================================
# 02. ACTIVIDADES ASOCIADAS A LA DEFORESTACIÓN
# ============================================================

with tab_actividades:

    st.subheader("Actividades asociadas a la deforestación")

    st.markdown(
        """
        Identifica cómo se distribuye la superficie asociada
        a las actividades registradas y cómo cambia su
        comportamiento a lo largo del tiempo.
        """
    )

    columnas_actividades = {
        "Agricultura": "agricultura_ha",
        "Infraestructura": "infraestructura_ha",
        "Minería ilegal": "mineria_ilegal_ha",
        "Tala ilegal": "tala_ilegal_ha"
    }

    # Superficie acumulada por categoría.
    totales = {
        nombre: df[columna].sum(min_count=1)
        for nombre, columna in columnas_actividades.items()
    }

    col1, col2, col3, col4 = st.columns(4)

    for columna, (nombre, total) in zip(
        [col1, col2, col3, col4],
        totales.items()
    ):

        with columna:

            st.metric(
                nombre,
                (
                    f"{total:,.2f} ha"
                    if pd.notna(total)
                    else "Sin datos"
                )
            )

    st.divider()

    # Agrupación mensual por tipo de actividad.
    df_actividades = (
        df.groupby(
            pd.Grouper(key="fecha", freq="MS")
        )[
            list(columnas_actividades.values())
        ]
        .sum(min_count=1)
        .reset_index()
        .sort_values("fecha")
    )

    st.markdown(
        "**Evolución mensual por tipo de actividad**"
    )

    st.caption(
        "Cada área representa la superficie asociada a una "
        "actividad. La altura total permite observar la "
        "contribución conjunta de las categorías."
    )

    fig = go.Figure()

    for nombre, columna in columnas_actividades.items():

        fig.add_trace(
            go.Scatter(
                x=df_actividades["fecha"],
                y=df_actividades[columna],
                name=nombre,
                mode="lines",
                stackgroup="actividades",
                line=dict(
                    width=0.8,
                    color=COLORES_ACTIVIDADES[nombre]
                ),
                hovertemplate=(
                    "<b>%{x|%B %Y}</b><br>"
                    + nombre
                    + ": %{y:,.2f} ha"
                    + "<extra></extra>"
                )
            )
        )

    fig.update_layout(
        yaxis=dict(
            title="Superficie asociada (ha)",
            rangemode="tozero"
        ),
        hovermode="x unified",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="center",
            x=0.5
        )
    )

    configurar_grafico(fig)

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.info(
        "Interpretación: permite reconocer qué actividades "
        "concentran mayor superficie y en qué periodos "
        "se incrementa su presencia. Las categorías describen "
        "los registros disponibles y no implican que todas "
        "las actividades sean ilegales."
    )


# ============================================================
# 03. VARIABLES AMBIENTALES
# ============================================================

with tab_ambientales:

    st.subheader("Comportamiento de las variables ambientales")

    st.markdown(
        """
        Examina la evolución de las condiciones ambientales
        registradas en las ANP y observa sus variaciones
        durante el periodo seleccionado.
        """
    )

    variables_ambientales = {
        "Temperatura media": {
            "columna": "temp_media",
            "unidad": "°C"
        },
        "Humedad relativa media": {
            "columna": "hr_media",
            "unidad": "%"
        },
        "Precipitación mensual": {
            "columna": "precipitacion_mensual",
            "unidad": "mm"
        }
    }

    variable_seleccionada = st.selectbox(
        "Variable ambiental",
        options=list(variables_ambientales.keys())
    )

    configuracion = variables_ambientales[
        variable_seleccionada
    ]

    columna_variable = configuracion["columna"]
    unidad = configuracion["unidad"]

    # Promedio mensual de los registros de las ANP seleccionadas.
    df_ambiental = (
        df.groupby(
            pd.Grouper(key="fecha", freq="MS")
        )[columna_variable]
        .mean()
        .reset_index()
        .sort_values("fecha")
    )

    df_ambiental = df_ambiental.dropna(
        subset=[columna_variable]
    )

    if df_ambiental.empty:

        st.warning(
            "No existen registros disponibles para esta variable."
        )

    else:

        promedio = df_ambiental[
            columna_variable
        ].mean()

        minimo = df_ambiental[
            columna_variable
        ].min()

        maximo = df_ambiental[
            columna_variable
        ].max()

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric(
                "Promedio del periodo",
                f"{promedio:,.2f} {unidad}"
            )

        with col2:
            st.metric(
                "Valor mínimo",
                f"{minimo:,.2f} {unidad}"
            )

        with col3:
            st.metric(
                "Valor máximo",
                f"{maximo:,.2f} {unidad}"
            )

        st.divider()

        st.markdown(
            f"**Evolución mensual de {variable_seleccionada.lower()}**"
        )

        st.caption(
            "Se muestra el promedio mensual de los registros "
            "disponibles para las ANP seleccionadas."
        )

        fig = px.line(
            df_ambiental,
            x="fecha",
            y=columna_variable,
            markers=False,
            labels={
                "fecha": "Mes",
                columna_variable: (
                    f"{variable_seleccionada} ({unidad})"
                )
            }
        )

        fig.update_traces(
            line=dict(
                color=VERDE,
                width=2.8
            ),
            hovertemplate=(
                "<b>%{x|%B %Y}</b><br>"
                + variable_seleccionada
                + ": %{y:,.2f} "
                + unidad
                + "<extra></extra>"
            )
        )

        configurar_grafico(fig)

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.info(
            "Interpretación: permite reconocer variaciones "
            "y patrones estacionales de las condiciones "
            "ambientales. Estos datos describen el contexto "
            "ambiental, pero no demuestran por sí solos "
            "una relación causal con la deforestación."
        )


# ============================================================
# 04. COMPARACIÓN ENTRE ANP
# ============================================================

with tab_anp:

    st.subheader("Comparación entre Áreas Naturales Protegidas")

    st.markdown(
        """
        Compara los niveles de afectación registrados en las
        ANP seleccionadas para identificar cuáles concentran
        mayor superficie deforestada o actividad registrada.
        """
    )

    indicadores_comparacion = {
        "Deforestación total": {
            "columna": "area_defo_total",
            "unidad": "ha",
            "titulo": "Deforestación acumulada (ha)"
        },
        "Superficie asociada a actividades": {
            "columna": None,
            "unidad": "ha",
            "titulo": "Superficie asociada a actividades (ha)"
        },
        "Eventos totales": {
            "columna": "num_eventos",
            "unidad": "eventos",
            "titulo": "Eventos registrados"
        }
    }

    indicador = st.selectbox(
        "Indicador de comparación",
        options=list(indicadores_comparacion.keys())
    )

    configuracion = indicadores_comparacion[indicador]

    # Para este indicador se suman las superficies registradas
    # en las cuatro categorías de actividad.
    if indicador == "Superficie asociada a actividades":

        columnas = [
            "agricultura_ha",
            "infraestructura_ha",
            "mineria_ilegal_ha",
            "tala_ilegal_ha"
        ]

        df_comparacion_base = df.copy()

        df_comparacion_base["actividad_total"] = (
            df_comparacion_base[columnas].sum(
                axis=1,
                min_count=1
            )
        )

        columna_comparacion = "actividad_total"

    else:

        df_comparacion_base = df.copy()
        columna_comparacion = configuracion["columna"]

    # Agrupar los valores acumulados por ANP.
    df_comparacion = (
        df_comparacion_base.groupby("anp_codi")[
            columna_comparacion
        ]
        .sum(min_count=1)
        .reset_index()
        .sort_values(
            columna_comparacion,
            ascending=True
        )
    )

    # Evitar mostrar categorías sin información.
    df_comparacion = df_comparacion.dropna(
        subset=[columna_comparacion]
    )

    st.divider()

    st.markdown(
        f"**Ranking de ANP según {indicador.lower()}**"
    )

    st.caption(
        "Las barras representan los valores acumulados "
        "durante el periodo y las ANP seleccionadas. "
        "Los tonos más oscuros indican valores mayores."
    )

    if df_comparacion.empty:

        st.warning(
            "No existen datos suficientes para realizar "
            "esta comparación."
        )

    else:

        # Gráfico horizontal con degradado según el valor.
        fig = px.bar(
            df_comparacion,
            x=columna_comparacion,
            y="anp_codi",
            orientation="h",
            color=columna_comparacion,
            color_continuous_scale=DEGRADADO_RANKING,
            labels={
                columna_comparacion: configuracion["titulo"],
                "anp_codi": "Área Natural Protegida"
            },
            text=columna_comparacion
        )

        fig.update_traces(
            texttemplate="%{text:,.2f}",
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "<b>%{y}</b><br>"
                + configuracion["titulo"]
                + ": %{x:,.2f}"
                + "<extra></extra>"
            )
        )

        altura_grafico = max(
            400,
            len(df_comparacion) * 28
        )

        fig.update_layout(
            height=altura_grafico,
            showlegend=False,
            coloraxis_showscale=False,
            yaxis=dict(
                title="ANP",
                categoryorder="array",
                categoryarray=df_comparacion[
                    "anp_codi"
                ].tolist()
            ),
            xaxis=dict(
                title=configuracion["titulo"],
                rangemode="tozero",
                gridcolor=COLOR_GRILLA
            )
        )

        configurar_grafico(
            fig,
            altura=altura_grafico
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        # Identificar la ANP con el mayor valor.
        mayor = df_comparacion.iloc[-1]

        st.info(
            f"La ANP **{mayor['anp_codi']}** presenta "
            f"el mayor valor de {indicador.lower()} "
            f"durante el periodo seleccionado: "
            f"**{mayor[columna_comparacion]:,.2f} "
            f"{configuracion['unidad']}**."
        )

        if indicador == "Superficie asociada a actividades":

            st.caption(
                "Nota: este indicador suma las superficies "
                "de las cuatro categorías registradas. "
                "Su interpretación como superficie única "
                "depende de que las categorías no se superpongan."
            )
