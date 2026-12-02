
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from components.header import render_header
from services.data_service import (
    obtener_datos_mapa,
    obtener_monitoreo_anp
)




# ============================================================
# ESTILOS
# ============================================================


st.markdown(
    """
    <style>
    /* Chips de los filtros multiselect */
    div[data-testid="stMultiSelect"] [data-baseweb="tag"] {
        background-color: #E6EDF4 !important;
        background: #E6EDF4 !important;
        border: 1px solid #CFDAE5 !important;
        color: #34495E !important;
    }

    div[data-testid="stMultiSelect"] [data-baseweb="tag"] span {
        color: #34495E !important;
    }

    div[data-testid="stMultiSelect"] [data-baseweb="tag"] svg {
        fill: #52677D !important;
        color: #52677D !important;
    }

    div[data-testid="stMultiSelect"] [data-baseweb="tag"]:hover {
        background-color: #DCE6EF !important;
    }
    </style>
    """,
    unsafe_allow_html=True
)


# ============================================================
# ENCABEZADO
# ============================================================

render_header(
    "Mapa y monitoreo",
    "Visualización geográfica de las Áreas Naturales Protegidas "
    "y sus condiciones de monitoreo."
)


# ============================================================
# OBTENER DATOS
# ============================================================

df_mapa = obtener_datos_mapa()

if df_mapa is None or df_mapa.empty:
    st.warning("No hay información disponible para mostrar el mapa.")
    st.stop()


# ============================================================
# PREPARAR DATOS
# ============================================================

df_mapa = df_mapa.copy()

df_mapa["anp_codi"] = (
    df_mapa["anp_codi"].astype(str).str.strip()
)

df_mapa["prioridad_operativa"] = (
    df_mapa["prioridad_operativa"]
    .astype(str)
    .str.upper()
    .str.strip()
)

df_mapa["nivel_riesgo_estimado"] = (
    df_mapa["nivel_riesgo_estimado"]
    .astype(str)
    .str.upper()
    .str.strip()
    .replace({"CRITICO": "CRÍTICO"})
)

df_mapa["lat"] = pd.to_numeric(
    df_mapa["lat"], errors="coerce"
)

df_mapa["lon"] = pd.to_numeric(
    df_mapa["lon"], errors="coerce"
)

df_mapa = df_mapa.dropna(
    subset=["lat", "lon"]
).copy()


# Colores semáforo: se conservan exclusivamente
# para representar la prioridad operativa en el mapa.

colores_prioridad = {
    "URGENTE": "#C43D48",
    "ATENCION": "#E69A32",
    "NORMAL": "#2D8A60"
}

etiquetas_prioridad = {
    "URGENTE": "Urgente",
    "ATENCION": "Atención",
    "NORMAL": "Normal"
}


# ============================================================
# FILTROS
# ============================================================

st.subheader("Explorar áreas protegidas")

col_filtro1, col_filtro2 = st.columns(2)

with col_filtro1:

    prioridades = st.multiselect(
        "Prioridad operativa",
        options=["URGENTE", "ATENCION", "NORMAL"],
        default=["URGENTE", "ATENCION", "NORMAL"],
        format_func=lambda x: etiquetas_prioridad[x],
        key="filtro_prioridad_anp"
    )

with col_filtro2:

    riesgos = st.multiselect(
        "Nivel de riesgo F2",
        options=["BAJO", "MODERADO", "ALTO", "CRÍTICO"],
        default=["BAJO", "MODERADO", "ALTO", "CRÍTICO"],
        key="filtro_riesgo_anp"
    )


df_filtrado = df_mapa[
    df_mapa["prioridad_operativa"].isin(prioridades)
    & df_mapa["nivel_riesgo_estimado"].isin(riesgos)
].copy()


# ============================================================
# INDICADORES
# ============================================================

st.divider()

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        "ANP visualizadas",
        df_filtrado["anp_codi"].nunique()
    )

with col2:
    st.metric(
        "ANP urgentes",
        df_filtrado.loc[
            df_filtrado["prioridad_operativa"] == "URGENTE",
            "anp_codi"
        ].nunique()
    )

with col3:
    st.metric(
        "ANP con riesgo alto o crítico",
        df_filtrado.loc[
            df_filtrado["nivel_riesgo_estimado"].isin(
                ["ALTO", "CRÍTICO"]
            ),
            "anp_codi"
        ].nunique()
    )


# ============================================================
# MAPA GEOGRÁFICO
# ============================================================

st.divider()

st.subheader("Distribución geográfica de las ANP")

st.caption(
    "Selecciona un marcador o utiliza el selector inferior "
    "para consultar la información de cada Área Natural Protegida."
)

codigo_marcador = None

if df_filtrado.empty:

    st.info(
        "No hay ANP que coincidan con los filtros seleccionados."
    )

else:

    df_filtrado["prioridad_etiqueta"] = (
        df_filtrado["prioridad_operativa"]
        .map(etiquetas_prioridad)
    )

    fig = px.scatter_geo(
        df_filtrado,
        lat="lat",
        lon="lon",
        color="prioridad_etiqueta",
        color_discrete_map={
            "Urgente": colores_prioridad["URGENTE"],
            "Atención": colores_prioridad["ATENCION"],
            "Normal": colores_prioridad["NORMAL"]
        },
        category_orders={
            "prioridad_etiqueta": [
                "Urgente",
                "Atención",
                "Normal"
            ]
        },
        hover_name="anp_nombre",
        hover_data={
            "anp_codi": True,
            "nivel_riesgo_estimado": True,
            "prioridad_etiqueta": True,
            "hectareas_estimadas": ":.2f",
            "lat": False,
            "lon": False
        },
        custom_data=["anp_codi"],
        labels={
            "prioridad_etiqueta": "Prioridad",
            "anp_codi": "Código",
            "nivel_riesgo_estimado": "Riesgo F2",
            "hectareas_estimadas": "Pronóstico F1 (ha)"
        }
    )

    fig.update_traces(
        marker=dict(
            size=13,
            opacity=0.92,
            line=dict(
                color="#FFFFFF",
                width=1.5
            )
        )
    )

    fig.update_geos(
        scope="south america",
        lataxis_range=[-19, 1],
        lonaxis_range=[-82, -68],
        showcountries=True,
        countrycolor="#8AA398",
        showland=True,
        landcolor="#EAF2EC",
        showocean=True,
        oceancolor="#F4F7F5",
        showrivers=True,
        rivercolor="#BCD7E6",
        showlakes=True,
        lakecolor="#BCD7E6",
        showcoastlines=True,
        coastlinecolor="#8AA398",
        projection_type="mercator"
    )

    fig.update_layout(
        height=650,
        margin=dict(l=0, r=0, t=15, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend_title_text="Prioridad operativa",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="center",
            x=0.5
        ),
        font=dict(
            color="#173D32",
            size=12
        )
    )

    seleccion = st.plotly_chart(
        fig,
        use_container_width=True,
        key="mapa_anp",
        on_select="rerun",
        selection_mode="points"
    )

    # Recuperar código del marcador seleccionado
    if seleccion and seleccion.selection:

        puntos = seleccion.selection.points

        if puntos:

            datos_punto = puntos[0].get(
                "customdata", []
            )

            if isinstance(datos_punto, (list, tuple)):
                codigo_marcador = str(datos_punto[0])
            else:
                codigo_marcador = str(datos_punto)


# ============================================================
# SELECTOR DE ANP
# ============================================================

st.divider()

st.markdown("**Consultar monitoreo de un área protegida**")

if df_filtrado.empty:
    st.info(
        "Selecciona otros filtros para visualizar las ANP."
    )
    st.stop()


opciones_anp = (
    df_filtrado[["anp_codi", "anp_nombre"]]
    .drop_duplicates(subset=["anp_codi"])
    .sort_values("anp_nombre")
)

codigos_anp = opciones_anp["anp_codi"].tolist()

nombres_anp = dict(
    zip(
        opciones_anp["anp_codi"],
        opciones_anp["anp_nombre"]
    )
)

if codigo_marcador not in codigos_anp:
    codigo_marcador = None

indice_inicial = (
    codigos_anp.index(codigo_marcador)
    if codigo_marcador is not None
    else 0
)

codigo_seleccionado = st.selectbox(
    "Área Natural Protegida",
    options=codigos_anp,
    index=indice_inicial,
    format_func=lambda codigo: (
        f"{nombres_anp[codigo]} ({codigo})"
    ),
    key="selector_anp_monitoreo"
)


# ============================================================
# INFORMACIÓN GENERAL DE LA ANP
# ============================================================

fila = df_mapa.loc[
    df_mapa["anp_codi"] == codigo_seleccionado
]

if fila.empty:
    st.warning(
        "No se encontró información para el ANP seleccionado."
    )
    st.stop()

anp = fila.iloc[0]

st.divider()

st.subheader(
    f"Información del área: {anp['anp_nombre']}"
)

c1, c2, c3, c4 = st.columns(4)

with c1:
    st.metric("Código", anp["anp_codi"])

with c2:
    st.metric(
        "Riesgo F2",
        anp["nivel_riesgo_estimado"]
    )

with c3:

    hectareas = pd.to_numeric(
        pd.Series([anp["hectareas_estimadas"]]),
        errors="coerce"
    ).iloc[0]

    st.metric(
        "Pronóstico F1",
        f"{hectareas:.2f} ha"
        if pd.notna(hectareas)
        else "No disponible"
    )

with c4:
    st.metric(
        "Prioridad",
        etiquetas_prioridad.get(
            anp["prioridad_operativa"],
            anp["prioridad_operativa"]
        )
    )


umbral = pd.to_numeric(
    pd.Series([anp["umbral_p75_ha"]]),
    errors="coerce"
).iloc[0]


# ============================================================
# OBTENER HISTÓRICO Y PREDICCIONES
# ============================================================

st.divider()

st.subheader("Histórico y evolución del monitoreo")

with st.spinner(
    "Consultando información del área protegida..."
):
    datos_monitoreo = obtener_monitoreo_anp(
        codigo_seleccionado
    )


if datos_monitoreo is None:

    st.error(
        "No fue posible obtener la información de monitoreo. "
        "Verifica que la API esté disponible."
    )

else:

    df_historico = datos_monitoreo["historico"].copy()
    df_f1 = datos_monitoreo["predicciones_f1"].copy()
    df_f2 = datos_monitoreo["predicciones_f2"].copy()


    # ========================================================
    # NORMALIZAR FECHAS Y VALORES
    # ========================================================

    if not df_historico.empty and "fecha" in df_historico.columns:

        df_historico["fecha"] = pd.to_datetime(
            df_historico["fecha"],
            errors="coerce"
        )

        if "area_defo_total" in df_historico.columns:
            df_historico["area_defo_total"] = pd.to_numeric(
                df_historico["area_defo_total"],
                errors="coerce"
            )

    if not df_f1.empty and "fecha_objetivo" in df_f1.columns:

        df_f1["fecha_objetivo"] = pd.to_datetime(
            df_f1["fecha_objetivo"],
            errors="coerce"
        )

        if "hectareas_estimadas" in df_f1.columns:
            df_f1["hectareas_estimadas"] = pd.to_numeric(
                df_f1["hectareas_estimadas"],
                errors="coerce"
            )

        if "umbral_p75_ha" in df_f1.columns:
            df_f1["umbral_p75_ha"] = pd.to_numeric(
                df_f1["umbral_p75_ha"],
                errors="coerce"
            )

    if not df_f2.empty and "fecha_observacion" in df_f2.columns:

        df_f2["fecha_observacion"] = pd.to_datetime(
            df_f2["fecha_observacion"],
            errors="coerce"
        )


    # ========================================================
    # PERIODO DE CONSULTA
    # ========================================================

    fechas_disponibles = []

    if (
        not df_historico.empty
        and "fecha" in df_historico.columns
    ):
        fechas_disponibles.extend(
            df_historico["fecha"].dropna().tolist()
        )

    if (
        not df_f1.empty
        and "fecha_objetivo" in df_f1.columns
    ):
        fechas_disponibles.extend(
            df_f1["fecha_objetivo"].dropna().tolist()
        )

    if (
        not df_f2.empty
        and "fecha_observacion" in df_f2.columns
    ):
        fechas_disponibles.extend(
            df_f2["fecha_observacion"].dropna().tolist()
        )


    if not fechas_disponibles:

        st.info(
            "Esta ANP no cuenta con registros históricos "
            "ni predicciones disponibles."
        )

    else:

        fecha_min = min(fechas_disponibles).date()
        fecha_max = max(fechas_disponibles).date()

        # Últimos 12 meses disponibles por defecto
        fecha_inicio_default = max(
            fecha_min,
            (
                pd.Timestamp(fecha_max)
                - pd.DateOffset(months=11)
            ).date()
        )

        st.markdown("**Periodo de consulta**")

        periodo = st.date_input(
            "Selecciona el rango de fechas",
            value=(
                fecha_inicio_default,
                fecha_max
            ),
            min_value=fecha_min,
            max_value=fecha_max,
            format="DD/MM/YYYY",
            key=f"periodo_{codigo_seleccionado}"
        )

        if (
            isinstance(periodo, (tuple, list))
            and len(periodo) == 2
        ):

            fecha_desde, fecha_hasta = periodo

            if fecha_desde > fecha_hasta:

                st.warning(
                    "La fecha inicial no puede ser posterior a la final."
                )
                st.stop()


            # ====================================================
            # FILTRAR LOS CONJUNTOS DE DATOS
            # ====================================================

            if (
                not df_historico.empty
                and "fecha" in df_historico.columns
            ):
                df_historico = df_historico[
                    df_historico["fecha"].dt.date.between(
                        fecha_desde,
                        fecha_hasta
                    )
                ].copy()

            if (
                not df_f1.empty
                and "fecha_objetivo" in df_f1.columns
            ):
                df_f1 = df_f1[
                    df_f1["fecha_objetivo"].dt.date.between(
                        fecha_desde,
                        fecha_hasta
                    )
                ].copy()

            if (
                not df_f2.empty
                and "fecha_observacion" in df_f2.columns
            ):
                df_f2 = df_f2[
                    df_f2["fecha_observacion"].dt.date.between(
                        fecha_desde,
                        fecha_hasta
                    )
                ].copy()


            st.caption(
                f"Mostrando información entre "
                f"{fecha_desde.strftime('%d/%m/%Y')} y "
                f"{fecha_hasta.strftime('%d/%m/%Y')}."
            )


            # ====================================================
            # 1. HISTÓRICO + PRONÓSTICO F1
            # ====================================================

            st.divider()

            st.markdown(
                "#### 1. Deforestación observada y pronosticada"
            )

            st.caption(
                "Compara la pérdida de cobertura forestal registrada "
                "con las estimaciones futuras del modelo F1."
            )

            # Preparar observaciones históricas
            df_obs = pd.DataFrame()

            if (
                not df_historico.empty
                and {
                    "fecha",
                    "area_defo_total"
                }.issubset(df_historico.columns)
            ):

                df_obs = (
                    df_historico[
                        ["fecha", "area_defo_total"]
                    ]
                    .dropna()
                    .groupby("fecha", as_index=False)
                    ["area_defo_total"]
                    .sum()
                    .sort_values("fecha")
                )


            # Preparar pronósticos
            df_pred = pd.DataFrame()

            if (
                not df_f1.empty
                and {
                    "fecha_objetivo",
                    "hectareas_estimadas"
                }.issubset(df_f1.columns)
            ):

                columnas_pred = [
                    "fecha_objetivo",
                    "hectareas_estimadas"
                ]

                if "umbral_p75_ha" in df_f1.columns:
                    columnas_pred.append("umbral_p75_ha")

                df_pred = (
                    df_f1[columnas_pred]
                    .dropna(
                        subset=[
                            "fecha_objetivo",
                            "hectareas_estimadas"
                        ]
                    )
                    .sort_values("fecha_objetivo")
                )


            if df_obs.empty and df_pred.empty:

                st.info(
                    "No hay datos históricos ni pronósticos "
                    "válidos para el periodo seleccionado."
                )

            else:

                fig_evolucion = go.Figure()

                # Serie histórica
                if not df_obs.empty:

                    fig_evolucion.add_trace(
                        go.Scatter(
                            x=df_obs["fecha"],
                            y=df_obs["area_defo_total"],
                            mode="lines+markers",
                            name="Deforestación observada",
                            line=dict(
                                color="#2D8A60",
                                width=2.5
                            ),
                            marker=dict(size=7),
                            hovertemplate=(
                                "Fecha: %{x|%b %Y}<br>"
                                "Observado: %{y:.2f} ha"
                                "<extra></extra>"
                            )
                        )
                    )


                # Serie pronosticada
                if not df_pred.empty:

                    fig_evolucion.add_trace(
                        go.Scatter(
                            x=df_pred["fecha_objetivo"],
                            y=df_pred["hectareas_estimadas"],
                            mode="lines+markers",
                            name="Pronóstico F1",
                            line=dict(
                                color="#3977A8",
                                width=2.5,
                                dash="dash"
                            ),
                            marker=dict(size=8),
                            hovertemplate=(
                                "Mes pronosticado: %{x|%b %Y}<br>"
                                "Estimación: %{y:.2f} ha"
                                "<extra></extra>"
                            )
                        )
                    )

                    # Umbral P75 específico para cada mes y ANP
                    if (
                        "umbral_p75_ha" in df_f1.columns
                        and not df_f1.empty
                    ):

                        df_p75 = df_f1[
                            ["fecha_objetivo", "umbral_p75_ha"]
                        ].copy()

                        df_p75["umbral_p75_ha"] = pd.to_numeric(
                            df_p75["umbral_p75_ha"],
                            errors="coerce"
                        )

                        df_p75 = (
                            df_p75
                            .dropna(
                                subset=["fecha_objetivo", "umbral_p75_ha"]
                            )
                            .sort_values("fecha_objetivo")
                        )

                        if not df_p75.empty:

                            fig_evolucion.add_trace(
                                go.Scatter(
                                    x=df_p75["fecha_objetivo"],
                                    y=df_p75["umbral_p75_ha"],
                                    mode="lines+markers",
                                    name="Umbral P75 mensual",
                                    line=dict(
                                        color="#9566B5",
                                        width=2,
                                        dash="dot"
                                    ),
                                    marker=dict(size=6),
                                    hovertemplate=(
                                        "Mes: %{x|%b %Y}<br>"
                                        "Umbral P75: %{y:.2f} ha"
                                        "<extra></extra>"
                                    )
                                )
                            )




                # Marcar el último periodo observado
                if not df_obs.empty and not df_pred.empty:

                    fecha_corte = df_obs["fecha"].max()

                    if df_pred["fecha_objetivo"].min() > fecha_corte:

                        fig_evolucion.add_vline(
                            x=fecha_corte,
                            line_dash="dash",
                            line_color="#7A8793",
                            line_width=1.5,
                            annotation_text="Último dato observado",
                            annotation_position="top left",
                            annotation_font_size=10
                        )


                fig_evolucion.update_layout(
                    height=420,
                    margin=dict(
                        l=10,
                        r=10,
                        t=55,
                        b=10
                    ),
                    xaxis_title="Periodo",
                    yaxis_title="Hectáreas",
                    hovermode="x unified",
                    legend=dict(
                        orientation="h",
                        yanchor="bottom",
                        y=1.02,
                        xanchor="left",
                        x=0
                    )
                )

                fig_evolucion.update_xaxes(
                    showgrid=False
                )

                fig_evolucion.update_yaxes(
                    rangemode="tozero"
                )

                st.plotly_chart(
                    fig_evolucion,
                    use_container_width=True
                )


                # Explicación del gráfico
                st.caption(
                    "La línea verde representa la deforestación observada; "
                    "la azul discontinua, las predicciones F1; y la violeta "
                    "punteada, el umbral P75 específico de cada mes para el ANP."
                )


            # ====================================================
            # 2. EVOLUCIÓN DEL RIESGO F2
            # ====================================================

            st.divider()

            st.markdown(
                "#### 2. Evolución del riesgo de incursión (F2)"
            )

            st.caption(
                "Permite identificar cómo cambia la clasificación "
                "del riesgo estimado a lo largo del tiempo."
            )

            if (
                not df_f2.empty
                and {
                    "fecha_observacion",
                    "nivel_riesgo_estimado"
                }.issubset(df_f2.columns)
            ):

                orden_riesgo = [
                    "BAJO",
                    "MODERADO",
                    "ALTO",
                    "CRÍTICO"
                ]

                valores_riesgo = {
                    "BAJO": 1,
                    "MODERADO": 2,
                    "ALTO": 3,
                    "CRÍTICO": 4
                }

                df_grafico_f2 = df_f2.dropna(
                    subset=[
                        "fecha_observacion",
                        "nivel_riesgo_estimado"
                    ]
                ).copy()

                df_grafico_f2[
                    "nivel_riesgo_estimado"
                ] = (
                    df_grafico_f2[
                        "nivel_riesgo_estimado"
                    ]
                    .astype(str)
                    .str.upper()
                    .str.strip()
                    .replace({"CRITICO": "CRÍTICO"})
                )

                df_grafico_f2 = df_grafico_f2[
                    df_grafico_f2[
                        "nivel_riesgo_estimado"
                    ].isin(orden_riesgo)
                ].copy()

                df_grafico_f2["riesgo_ordinal"] = (
                    df_grafico_f2[
                        "nivel_riesgo_estimado"
                    ].map(valores_riesgo)
                )

                df_grafico_f2 = df_grafico_f2.sort_values(
                    "fecha_observacion"
                )

                if not df_grafico_f2.empty:

                    fig_f2 = go.Figure()

                    fig_f2.add_trace(
                        go.Scatter(
                            x=df_grafico_f2[
                                "fecha_observacion"
                            ],
                            y=df_grafico_f2[
                                "riesgo_ordinal"
                            ],
                            mode="lines+markers",
                            name="Nivel de riesgo",
                            line=dict(
                                color="#7964B5",
                                width=2.5,
                                shape="hv"
                            ),
                            marker=dict(
                                size=8,
                                color="#7964B5"
                            ),
                            customdata=df_grafico_f2[
                                ["nivel_riesgo_estimado"]
                            ],
                            hovertemplate=(
                                "Fecha: %{x|%b %Y}<br>"
                                "Riesgo: %{customdata[0]}"
                                "<extra></extra>"
                            )
                        )
                    )

                    fig_f2.update_layout(
                        height=350,
                        margin=dict(
                            l=10,
                            r=10,
                            t=30,
                            b=10
                        ),
                        xaxis_title="Periodo",
                        yaxis_title="Nivel de riesgo",
                        showlegend=False
                    )

                    fig_f2.update_yaxes(
                        tickmode="array",
                        tickvals=[1, 2, 3, 4],
                        ticktext=orden_riesgo,
                        range=[0.7, 4.3]
                    )

                    fig_f2.update_xaxes(
                        showgrid=False
                    )

                    st.plotly_chart(
                        fig_f2,
                        use_container_width=True
                    )

                    st.caption(
                        "El gráfico muestra los cambios de categoría "
                        "estimados por F2. Los niveles son categorías "
                        "ordenadas, no cantidades numéricas."
                    )

                else:

                    st.info(
                        "No hay registros válidos de riesgo F2 "
                        "para el periodo seleccionado."
                    )

            else:

                st.info(
                    "No hay registros históricos de riesgo F2 "
                    "para esta ANP."
                )


            # ====================================================
            # 3. INTERPRETACIÓN DE LA ALERTA
            # ====================================================

            st.divider()

            st.markdown("#### 3. Interpretación de la alerta")

            nivel_actual = str(
                anp["nivel_riesgo_estimado"]
            ).upper().strip()

            prioridad_actual = str(
                anp["prioridad_operativa"]
            ).upper().strip()

            razones_alerta = []

            # Condición F2
            if nivel_actual == "CRÍTICO":

                razones_alerta.append(
                    "El modelo F2 clasificó el riesgo de incursión "
                    "como CRÍTICO."
                )

            elif nivel_actual == "ALTO":

                razones_alerta.append(
                    "El modelo F2 clasificó el riesgo de incursión "
                    "como ALTO."
                )


            # Condición F1 frente al P75
            if (
                pd.notna(hectareas)
                and pd.notna(umbral)
            ):

                if hectareas >= 1.5 * umbral:

                    razones_alerta.append(
                        "El pronóstico F1 alcanza o supera 1.5 veces "
                        "el umbral P75."
                    )

                elif hectareas > umbral:

                    razones_alerta.append(
                        "El pronóstico F1 supera el umbral P75."
                    )


            if prioridad_actual == "URGENTE":

                st.error(
                    "**Prioridad operativa: URGENTE**"
                )

            elif prioridad_actual == "ATENCION":

                st.warning(
                    "**Prioridad operativa: ATENCIÓN**"
                )

            else:

                st.success(
                    "**Prioridad operativa: NORMAL**"
                )


            if razones_alerta:

                st.markdown("**Condiciones identificadas:**")

                for razon in razones_alerta:
                    st.markdown(f"- {razon}")

            elif prioridad_actual == "NORMAL":

                st.write(
                    "No se identifican las condiciones de F2 o F1 "
                    "que activan una prioridad superior según las "
                    "reglas operativas del proyecto."
                )

            else:

                st.write(
                    "La prioridad operativa se mantiene según el "
                    "resultado consolidado del sistema. Se recomienda "
                    "verificar las condiciones individuales de F1 y F2."
                )


        else:

            st.info(
                "Selecciona las dos fechas para consultar el periodo."
            )


# ============================================================
# LEYENDA
# ============================================================

st.divider()

st.markdown("**Leyenda de prioridad operativa**")

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("🔴 **URGENTE**")

with col2:
    st.markdown("🟠 **ATENCIÓN**")

with col3:
    st.markdown("🟢 **NORMAL**")
