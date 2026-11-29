from io import BytesIO
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from sklearn.metrics import (
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    recall_score,
)

st.set_page_config(page_title="Biodiversity Guard", layout="wide")

ORDEN_RIESGO = ["BAJO", "MODERADO", "ALTO", "CRÍTICO"]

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

COLUMNAS = {
    "ANP_CODI", "ANP", "MES_EVALUADO", "TEMPORADA",
    "PERDIDA_OBSERVADA_HA", "PREDICCION_HA", "UMBRAL_ALERTA_HA",
    "EXCESO_HA", "RIESGO_ESTIMADO", "NIVEL_RIESGO", "TIPO_ALERTA",
}

COLUMNAS_TABLA = {
    "TIPO_ALERTA": "Motivo de revisión",
    "ANP_CODI": "Código ANP",
    "ANP": "Área natural protegida",
    "MES_EVALUADO": "Mes evaluado",
    "TEMPORADA": "Temporada",
    "RIESGO_ESTIMADO": "Riesgo estimado",
    "PREDICCION_HA": "Pérdida prevista (ha)",
    "UMBRAL_ALERTA_HA": "Umbral histórico (ha)",
    "EXCESO_HA": "Diferencia frente al umbral (ha)",
}


def mes_legible(fecha):
    return f"{MESES[fecha.month - 1]} {fecha.year}"


@st.cache_data
def cargar_datos(contenido):
    df = pd.read_csv(
        BytesIO(contenido),
        encoding="utf-8-sig",
        dtype={"ANP_CODI": str},
    )
    faltantes = COLUMNAS - set(df.columns)
    if faltantes:
        raise ValueError(f"Faltan columnas: {', '.join(sorted(faltantes))}")

    # Descarta columnas auxiliares, incluida «Temporada» si viene en el CSV.
    df = df.loc[:, sorted(COLUMNAS)].copy()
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


st.sidebar.header("Fuente de datos")
archivo_subido = st.sidebar.file_uploader(
    "Subir un CSV de monitoreo",
    type="csv",
    help=(
        "El archivo debe tener el mismo formato que datos_dashboard.csv "
        "(columnas de ANP, mes, pérdida observada/prevista, umbral, riesgo y "
        "tipo de alerta). Si no subes nada, se usan los datos de ejemplo de 2023."
    ),
)

ruta = Path(__file__).with_name("datos_dashboard.csv")
try:
    if archivo_subido is not None:
        datos = cargar_datos(archivo_subido.getvalue())
        st.sidebar.success(f"Usando archivo subido: {archivo_subido.name}")
    else:
        datos = cargar_datos(ruta.read_bytes())
        st.sidebar.caption("Usando datos de ejemplo (datos_dashboard.csv).")
except (OSError, ValueError) as error:
    st.error(f"No se pudo cargar el CSV: {error}")
    if archivo_subido is not None:
        st.info(
            "Revisa el formato del archivo subido o retíralo para volver a los "
            "datos de ejemplo."
        )
    st.stop()

nombres_anp = (
    datos.drop_duplicates("ANP_CODI")
    .set_index("ANP_CODI")["ANP"]
    .sort_values()
)
meses_disponibles = sorted(datos["MES_EVALUADO"].unique())
meses_disponibles = [pd.Timestamp(fecha) for fecha in meses_disponibles]

st.markdown(
    """
    <div style="background:#173D32;color:#FFFFFF;border-radius:14px;
                padding:1.4rem 1.6rem;margin-bottom:1rem;">
        <div style="font-size:0.9rem;color:#D4E9DF;">
            MONITOREO DE ÁREAS NATURALES PROTEGIDAS · DEMO 2023
        </div>
        <div style="font-size:2.2rem;font-weight:700;">Biodiversity Guard</div>
        <div>Identifica qué áreas revisar y consulta el motivo de cada alerta.</div>
    </div>
    """,
    unsafe_allow_html=True,
)

vista_alertas, vista_anp, vista_modelos = st.tabs([
    "Alertas y prioridades",
    "Detalle por ANP",
    "Desempeño de los modelos",
])

with vista_alertas:
    filtro_mes, filtro_anp, filtro_alerta = st.columns(3)

    mes = filtro_mes.selectbox(
        "Mes evaluado",
        [None, *meses_disponibles],
        format_func=lambda fecha: (
            "Todos los meses" if fecha is None else mes_legible(fecha)
        ),
        key="mes_alertas",
    )
    anp = filtro_anp.selectbox(
        "Área natural protegida",
        [None, *nombres_anp.index.tolist()],
        format_func=lambda codigo: (
            "Todas las ANP" if codigo is None
            else f"{nombres_anp[codigo]} ({codigo})"
        ),
        key="anp_alertas",
    )
    tipo = filtro_alerta.selectbox(
        "Tipo de alerta",
        [None, *TIPOS_ALERTA],
        format_func=lambda valor: (
            "Todos los tipos" if valor is None else ETIQUETAS[valor]
        ),
        key="tipo_alertas",
    )

    seleccion = datos
    if mes is not None:
        seleccion = seleccion.loc[seleccion["MES_EVALUADO"].eq(mes)]
    if anp is not None:
        seleccion = seleccion.loc[seleccion["ANP_CODI"].eq(anp)]

    alertas = seleccion.loc[seleccion["TIPO_ALERTA"].isin(TIPOS_ALERTA)]
    if tipo is not None:
        alertas = alertas.loc[alertas["TIPO_ALERTA"].eq(tipo)]

    alertas = alertas.sort_values(
        ["PRIORIDAD", "EXCESO_HA"], ascending=[True, False]
    )
    conteos = alertas["TIPO_ALERTA"].value_counts()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Registros ANP-mes con alerta", len(alertas))
    c2.metric("Ambas señales", int(conteos.get(AMBAS, 0)))
    c3.metric("Solo riesgo crítico", int(conteos.get(CRITICO, 0)))
    c4.metric("Solo pérdida sobre umbral", int(conteos.get(PERDIDA, 0)))

    st.caption(
        "La pérdida se pronostica desde el mes anterior. El riesgo se "
        "clasifica para el mes seleccionado. Ambas señales se refieren "
        "al mismo mes evaluado."
    )

    if alertas.empty:
        st.info("No hay alertas del modelo que coincidan con los filtros.")
    else:
        # Mostrar los casos prioritarios antes del gráfico y la tabla.
        prioritarias = alertas.loc[alertas["TIPO_ALERTA"].eq(AMBAS)]
        if not prioritarias.empty:
            st.subheader("Revisa primero: ambas señales")
            tarjetas = st.columns(min(3, len(prioritarias)))
            for i, fila in enumerate(prioritarias.itertuples(index=False)):
                with tarjetas[i % len(tarjetas)]:
                    st.error(
                        f"**{fila.ANP} ({fila.ANP_CODI})** · "
                        f"{mes_legible(fila.MES_EVALUADO)}\n\n"
                        f"Riesgo crítico estimado · Pérdida prevista: "
                        f"**{fila.PREDICCION_HA:.2f} ha**. "
                        f"Umbral: {fila.UMBRAL_ALERTA_HA:.2f} ha "
                        f"(+{fila.EXCESO_HA:.2f} ha)."
                    )

        tipos_grafico = TIPOS_ALERTA if tipo is None else [tipo]
        orden_visual = [ETIQUETAS[t] for t in tipos_grafico]

        if mes is None:
            # Mantener visibles los meses sin alertas, con conteo cero.
            indice = pd.MultiIndex.from_product(
                [meses_disponibles, tipos_grafico],
                names=["MES_EVALUADO", "TIPO_ALERTA"],
            )
            barras = (
                alertas.groupby(["MES_EVALUADO", "TIPO_ALERTA"])
                .size()
                .reindex(indice, fill_value=0)
                .reset_index(name="Registros")
            )
            barras["Mes"] = barras["MES_EVALUADO"].map(mes_legible)
            barras["Señal"] = barras["TIPO_ALERTA"].map(ETIQUETAS)

            fig_alertas = px.bar(
                barras, x="Mes", y="Registros", color="Señal",
                barmode="stack",
                color_discrete_map=COLORES,
                category_orders={
                    "Mes": [mes_legible(fecha) for fecha in meses_disponibles],
                    "Señal": orden_visual,
                },
                title="Alertas por mes evaluado",
                labels={"Registros": "Registros ANP-mes"},
            )
            fig_alertas.update_yaxes(rangemode="tozero", dtick=1)
        else:
            barras = pd.DataFrame({
                "Señal": orden_visual,
                "Registros": [int(conteos.get(t, 0)) for t in tipos_grafico],
            })
            fig_alertas = px.bar(
                barras, x="Registros", y="Señal", color="Señal",
                orientation="h", text="Registros",
                color_discrete_map=COLORES,
                category_orders={"Señal": orden_visual},
                title=f"Alertas por tipo · {mes_legible(mes)}",
                labels={"Registros": "Registros ANP-mes", "Señal": ""},
            )
            fig_alertas.update_layout(showlegend=False)
            fig_alertas.update_yaxes(autorange="reversed")
            fig_alertas.update_xaxes(rangemode="tozero", dtick=1)

        fig_alertas.update_layout(height=390, legend_title_text="")
        st.plotly_chart(fig_alertas, use_container_width=True)

    st.subheader("Pérdida forestal prevista por ANP")
    mes_ranking = mes
    if mes_ranking is None:
        mes_ranking = st.selectbox(
            "Mes del ranking",
            meses_disponibles,
            index=len(meses_disponibles) - 1,
            format_func=mes_legible,
            key="mes_ranking",
        )

    # El filtro de alertas no excluye ANP del ranking.
    ranking = seleccion.loc[
        seleccion["MES_EVALUADO"].eq(mes_ranking)
    ].sort_values(["PREDICCION_HA", "ANP_CODI"], ascending=[False, True])

    if ranking.empty:
        st.info("No hay pronósticos para la selección.")
    else:
        nombres = ranking["ANP"] + " (" + ranking["ANP_CODI"] + ")"
        fig_ranking = go.Figure()
        fig_ranking.add_trace(go.Bar(
            x=ranking["PREDICCION_HA"],
            y=nombres,
            orientation="h",
            name="Pérdida prevista",
            marker_color="#2D6846",
            texttemplate="%{x:.2f} ha",
            textposition="outside",
            cliponaxis=False,
            customdata=ranking[["UMBRAL_ALERTA_HA", "EXCESO_HA"]].to_numpy(),
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Pérdida prevista: %{x:.2f} ha<br>"
                "Umbral histórico: %{customdata[0]:.2f} ha<br>"
                "Diferencia frente al umbral: %{customdata[1]:+.2f} ha"
                "<extra></extra>"
            ),
        ))
        fig_ranking.add_trace(go.Scatter(
            x=ranking["UMBRAL_ALERTA_HA"],
            y=nombres,
            mode="markers",
            name="Umbral histórico (P75)",
            marker=dict(symbol="line-ns", size=16, line=dict(color="#B65C22", width=2)),
            hovertemplate="%{y}<br>Umbral histórico: %{x:.2f} ha<extra></extra>",
        ))
        maximo = ranking[["PREDICCION_HA", "UMBRAL_ALERTA_HA"]].max().max()
        fig_ranking.update_xaxes(title="Hectáreas", range=[0, max(1, maximo * 1.2)])
        fig_ranking.update_yaxes(
            categoryorder="array",
            categoryarray=nombres.tolist(),
            autorange="reversed",
            automargin=True,
        )
        fig_ranking.update_layout(
            title=f"Mes pronosticado: {mes_legible(mes_ranking)}",
            height=max(300, 30 * len(ranking) + 135),
            legend=dict(orientation="h", y=1.02, yanchor="bottom"),
            margin=dict(t=95, b=45, r=25),
        )
        st.plotly_chart(fig_ranking, use_container_width=True)
        st.caption(
            "La barra verde muestra la pérdida prevista. Si pasa la marca vertical, "
            "supera el umbral histórico de esa ANP y temporada."
        )

    if not alertas.empty:
        st.subheader("Casos para revisión")

        # Seleccionar las columnas originales antes de renombrarlas.
        tabla = alertas.loc[:, list(COLUMNAS_TABLA)].copy()
        tabla["MES_EVALUADO"] = tabla["MES_EVALUADO"].dt.strftime("%Y-%m")
        tabla["TIPO_ALERTA"] = tabla["TIPO_ALERTA"].map(ETIQUETAS)
        tabla = tabla.rename(columns=COLUMNAS_TABLA).round(2)

        st.dataframe(tabla, hide_index=True, use_container_width=True)
        st.download_button(
            "Descargar casos filtrados",
            data=tabla.to_csv(index=False).encode("utf-8-sig"),
            file_name="casos_para_revision.csv",
            mime="text/csv",
        )

    with st.expander("¿Cómo se interpretan las alertas?"):
        st.write(
            "La alerta de pérdida se activa cuando la previsión supera el "
            "percentil 75 de las pérdidas históricas de esa ANP y temporada. "
            "La alerta de riesgo se activa cuando el clasificador estima "
            "el nivel CRÍTICO. Son señales para orientar la revisión. "
            "La ausencia de una alerta no descarta una pérdida inusual."
        )

with vista_anp:
    codigo = st.selectbox(
        "Selecciona un área natural protegida",
        nombres_anp.index.tolist(),
        format_func=lambda c: f"{nombres_anp[c]} ({c})",
        key="anp_detalle",
    )
    detalle = datos.loc[datos["ANP_CODI"].eq(codigo)].copy()
    st.caption("Historial de los meses evaluados en 2023 para la ANP seleccionada.")

    fig_anp = go.Figure()
    series = [
        ("PERDIDA_OBSERVADA_HA", "Pérdida observada", "#173D32", "solid"),
        ("PREDICCION_HA", "Pérdida prevista", "#246B98", "solid"),
        ("UMBRAL_ALERTA_HA", "Umbral histórico", "#636E66", "dash"),
    ]
    for columna, nombre, color, estilo in series:
        fig_anp.add_trace(go.Scatter(
            x=detalle["MES_EVALUADO"],
            y=detalle[columna],
            mode="lines" if columna == "UMBRAL_ALERTA_HA" else "lines+markers",
            name=nombre,
            line=dict(color=color, dash=estilo, width=2.5),
            hovertemplate="%{x|%m/%Y}: %{y:.2f} ha<extra>%{fullData.name}</extra>",
        ))

    for tipo_alerta in TIPOS_ALERTA:
        puntos = detalle.loc[detalle["TIPO_ALERTA"].eq(tipo_alerta)]
        if puntos.empty:
            continue
        etiqueta = ETIQUETAS[tipo_alerta]
        fig_anp.add_trace(go.Scatter(
            x=puntos["MES_EVALUADO"],
            y=puntos["PREDICCION_HA"],
            mode="markers",
            name=etiqueta,
            marker=dict(
                color=COLORES[etiqueta], size=12, symbol="diamond",
                line=dict(color="white", width=1),
            ),
            hovertemplate=(
                "%{x|%m/%Y} · Pérdida prevista: %{y:.2f} ha"
                "<extra>%{fullData.name}</extra>"
            ),
        ))

    fig_anp.update_layout(
        title="Pérdida forestal observada, prevista y umbral histórico",
        xaxis_title="Mes evaluado",
        yaxis_title="Hectáreas",
        height=440,
    )
    fig_anp.update_xaxes(tickformat="%m/%Y", dtick="M1")
    fig_anp.update_yaxes(rangemode="tozero")
    st.plotly_chart(fig_anp, use_container_width=True)
    st.caption("Los rombos identifican los meses con señales de revisión.")

    columnas_detalle = {
        "MES_EVALUADO": "Mes evaluado",
        "PERDIDA_OBSERVADA_HA": "Pérdida observada (ha)",
        "PREDICCION_HA": "Pérdida prevista (ha)",
        "UMBRAL_ALERTA_HA": "Umbral histórico (ha)",
        "RIESGO_ESTIMADO": "Riesgo estimado",
        "TIPO_ALERTA": "Alerta",
    }
    tabla_anp = detalle.loc[:, list(columnas_detalle)].copy()
    tabla_anp["MES_EVALUADO"] = tabla_anp["MES_EVALUADO"].dt.strftime("%Y-%m")
    tabla_anp["TIPO_ALERTA"] = tabla_anp["TIPO_ALERTA"].map({
        **ETIQUETAS, SIN_ALERTA: "Sin alerta del modelo",
    })
    st.dataframe(
        tabla_anp.rename(columns=columnas_detalle).round(2),
        hide_index=True,
        use_container_width=True,
    )

with vista_modelos:
    st.caption(
        "Resultados del conjunto completo de prueba de 2023. "
        "Los filtros de alertas no modifican estas métricas."
    )

    mae = mean_absolute_error(
        datos["PERDIDA_OBSERVADA_HA"], datos["PREDICCION_HA"]
    )
    real = datos["NIVEL_RIESGO"]
    estimado = datos["RIESGO_ESTIMADO"]
    recall_critico = recall_score(
        real.eq("CRÍTICO"), estimado.eq("CRÍTICO"), zero_division=0
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("MAE de pérdida", f"{mae:.2f} ha")
    c2.metric("Exactitud balanceada", f"{balanced_accuracy_score(real, estimado):.1%}")
    c3.metric("F1 macro", f"{f1_score(real, estimado, average='macro'):.1%}")
    c4.metric("Recall de CRÍTICO", f"{recall_critico:.1%}")

    matriz = confusion_matrix(real, estimado, labels=ORDEN_RIESGO)
    fig_matriz = go.Figure(go.Heatmap(
        z=matriz,
        x=ORDEN_RIESGO,
        y=ORDEN_RIESGO,
        colorscale="Blues",
        colorbar=dict(title="Registros"),
        hovertemplate="Registrado: %{y}<br>Estimado: %{x}<br>Registros: %{z}<extra></extra>",
    ))
    for i, nivel_real in enumerate(ORDEN_RIESGO):
        for j, nivel_estimado in enumerate(ORDEN_RIESGO):
            valor = int(matriz[i, j])
            fig_matriz.add_annotation(
                x=nivel_estimado, y=nivel_real, text=str(valor),
                showarrow=False,
                font=dict(color="white" if valor > matriz.max() * 0.55 else "#173D32"),
            )
    fig_matriz.update_layout(
        title="Matriz de confusión de la regresión logística",
        xaxis_title="Riesgo estimado",
        yaxis_title="Riesgo registrado",
        height=450,
    )
    fig_matriz.update_yaxes(autorange="reversed")
    st.plotly_chart(fig_matriz, use_container_width=True)
