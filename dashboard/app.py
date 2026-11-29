"""Biodiversity Guard — Dashboard de monitoreo y predicción de deforestación.

Ocho secciones (estructura del Hito 4):
  01 Inicio · 02 Mapa y monitoreo · 03 ¿Qué hacer? · 04 Indicadores
  05 Confianza del modelo · 06 Datos y carga · 07 Reportes · 08 Ayuda

Datos 100% reales:
  - Monitoreo 2023 (datos_dashboard.csv o CSV subido): predicciones de los
    modelos finales (Random Forest F1 y CatBoost F2) y alertas.
  - Histórico maestro (data/raw): 2019–2023, deforestación, actividades
    ilegales y variables ambientales.
  - Métricas finales (models/final/metricas_finales.json).
  - Coordenadas de las ANP (coordenadas_anp.csv, con fuente y confianza).
"""
import json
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

import datos as D

st.set_page_config(
    page_title="Biodiversity Guard",
    page_icon="🌳",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --------------------------------------------------------------------------- #
# Estilo (UX/UI): quita el chrome por defecto de Streamlit, aplica tipografía  #
# de marca y convierte las métricas en tarjetas. Solo presentación.           #
# --------------------------------------------------------------------------- #
st.markdown(
    """
    <style>
      /* Ocultar menú, botón Deploy y pie "Made with Streamlit" */
      #MainMenu {visibility: hidden;}
      [data-testid="stToolbar"] {display: none;}
      [data-testid="stDecoration"] {display: none;}
      footer {display: none;}
      header[data-testid="stHeader"] {background: transparent;}

      /* Ancho y aire del contenido */
      .block-container {padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1200px;}

      /* Encabezados de marca */
      h1, h2, h3 {color: #173D32; letter-spacing: -0.01em;}
      h2 {border-bottom: 2px solid #E2ECE6; padding-bottom: 0.35rem; margin-top: 1.1rem;}

      /* KPIs como tarjetas */
      [data-testid="stMetric"] {
        background: #FFFFFF; border: 1px solid #E2ECE6; border-radius: 14px;
        padding: 1rem 1.1rem; box-shadow: 0 1px 3px rgba(23, 61, 50, 0.06);
      }
      [data-testid="stMetricLabel"] {color: #5B6B63; font-weight: 600;}
      [data-testid="stMetricValue"] {color: #173D32;}

      /* Pestañas: acento verde en la activa */
      [data-testid="stTabs"] button[aria-selected="true"] {
        color: #1E6E4F; border-bottom-color: #1E6E4F;
      }

      /* Sidebar y controles */
      [data-testid="stSidebar"] {border-right: 1px solid #E2ECE6;}
      .stButton > button, .stDownloadButton > button {border-radius: 10px; font-weight: 600;}

      /* Tablas más limpias */
      [data-testid="stDataFrame"] {border: 1px solid #E2ECE6; border-radius: 10px;}
    </style>
    """,
    unsafe_allow_html=True,
)

REPO = Path(__file__).resolve().parents[1]
RUTA_MONITOREO = Path(__file__).with_name("datos_dashboard.csv")
RUTA_COORDS = Path(__file__).with_name("coordenadas_anp.csv")
RUTA_MAESTRO = REPO / "data" / "raw" / "Master_Dataset_ANP_Final_ML.csv"
RUTA_METRICAS = REPO / "models" / "final" / "metricas_finales.json"
RUTA_PRED_F1 = REPO / "data" / "predictions" / "predicciones_frente1.csv"
RUTA_PRED_F2 = REPO / "data" / "predictions" / "predicciones_frente2.csv"


# --------------------------------------------------------------------------- #
# Carga de datos (con caché)                                                   #
# --------------------------------------------------------------------------- #
@st.cache_data
def cargar_monitoreo(contenido):
    return D.cargar_monitoreo(contenido)


@st.cache_data
def cargar_maestro(contenido):
    return D.cargar_maestro(contenido)


@st.cache_data
def cargar_coords(contenido):
    return pd.read_csv(BytesIO(contenido), dtype={"anp_codi": str})


@st.cache_data
def cargar_metricas(contenido):
    return json.loads(contenido)


def leer(ruta):
    return ruta.read_bytes()


# --------------------------------------------------------------------------- #
# Barra lateral: fuente de datos y navegación                                  #
# --------------------------------------------------------------------------- #
st.sidebar.title("Biodiversity Guard")
st.sidebar.header("Fuente de datos")
archivo_subido = st.sidebar.file_uploader(
    "Subir un CSV de monitoreo",
    type="csv",
    help=(
        "Mismo formato que datos_dashboard.csv (ANP, mes, pérdida "
        "observada/prevista, umbral, riesgo y tipo de alerta). Si no subes "
        "nada, se usan los datos de ejemplo de 2023."
    ),
)

try:
    if archivo_subido is not None:
        monitoreo = cargar_monitoreo(archivo_subido.getvalue())
        st.sidebar.success(f"Usando archivo subido: {archivo_subido.name}")
    else:
        monitoreo = cargar_monitoreo(leer(RUTA_MONITOREO))
        st.sidebar.caption("Usando datos de ejemplo (datos_dashboard.csv).")
except (OSError, ValueError) as error:
    st.error(f"No se pudo cargar el CSV de monitoreo: {error}")
    if archivo_subido is not None:
        st.info("Revisa el formato del archivo subido o retíralo.")
    st.stop()

try:
    maestro = cargar_maestro(leer(RUTA_MAESTRO))
except OSError:
    maestro = None

try:
    coords = cargar_coords(leer(RUTA_COORDS))
except OSError:
    coords = None

try:
    metricas = cargar_metricas(leer(RUTA_METRICAS))
except (OSError, ValueError):
    metricas = None

nombres_anp = (
    monitoreo.drop_duplicates("ANP_CODI")
    .set_index("ANP_CODI")["ANP"]
    .sort_values()
)
meses_disponibles = [
    pd.Timestamp(f) for f in sorted(monitoreo["MES_EVALUADO"].unique())
]

SECCIONES = [
    "01 · Inicio",
    "02 · Mapa y monitoreo",
    "03 · ¿Qué hacer?",
    "04 · Indicadores",
    "05 · Confianza del modelo",
    "06 · Datos y carga",
    "07 · Reportes",
    "08 · Ayuda y detalle técnico",
]
st.sidebar.header("Secciones")
seccion = st.sidebar.radio("Ir a", SECCIONES, label_visibility="collapsed")

st.markdown(
    """
    <div style="background:#173D32;color:#FFFFFF;border-radius:14px;
                padding:1.2rem 1.5rem;margin-bottom:1rem;">
        <div style="font-size:0.85rem;color:#D4E9DF;">
            MONITOREO Y PREDICCIÓN DE DEFORESTACIÓN EN ÁREAS NATURALES
            PROTEGIDAS · PERÚ
        </div>
        <div style="font-size:2rem;font-weight:700;">Biodiversity Guard</div>
    </div>
    """,
    unsafe_allow_html=True,
)


# --------------------------------------------------------------------------- #
# Utilidades de gráficos reutilizables                                         #
# --------------------------------------------------------------------------- #
def historial_anp(codigo):
    """Serie de pérdida observada / prevista / umbral para una ANP (monitoreo)."""
    detalle = monitoreo.loc[monitoreo["ANP_CODI"].eq(codigo)].copy()
    fig = go.Figure()
    series = [
        ("PERDIDA_OBSERVADA_HA", "Pérdida observada", "#173D32", "solid"),
        ("PREDICCION_HA", "Pérdida prevista", "#246B98", "solid"),
        ("UMBRAL_ALERTA_HA", "Umbral histórico", "#636E66", "dash"),
    ]
    for columna, nombre, color, estilo in series:
        fig.add_trace(go.Scatter(
            x=detalle["MES_EVALUADO"], y=detalle[columna],
            mode="lines" if columna == "UMBRAL_ALERTA_HA" else "lines+markers",
            name=nombre, line=dict(color=color, dash=estilo, width=2.5),
            hovertemplate="%{x|%m/%Y}: %{y:.2f} ha<extra>%{fullData.name}</extra>",
        ))
    for tipo_alerta in D.TIPOS_ALERTA:
        puntos = detalle.loc[detalle["TIPO_ALERTA"].eq(tipo_alerta)]
        if puntos.empty:
            continue
        etiqueta = D.ETIQUETAS[tipo_alerta]
        fig.add_trace(go.Scatter(
            x=puntos["MES_EVALUADO"], y=puntos["PREDICCION_HA"],
            mode="markers", name=etiqueta,
            marker=dict(color=D.COLORES[etiqueta], size=12, symbol="diamond",
                        line=dict(color="white", width=1)),
            hovertemplate="%{x|%m/%Y} · Pérdida prevista: %{y:.2f} ha"
                          "<extra>%{fullData.name}</extra>",
        ))
    fig.update_layout(
        title="Pérdida observada, prevista y umbral histórico",
        xaxis_title="Mes evaluado", yaxis_title="Hectáreas", height=420,
    )
    fig.update_xaxes(tickformat="%m/%Y", dtick="M1")
    fig.update_yaxes(rangemode="tozero")
    return fig


# --------------------------------------------------------------------------- #
# 01 · INICIO                                                                   #
# --------------------------------------------------------------------------- #
def vista_inicio():
    st.subheader("Panorama general")
    if maestro is None:
        st.warning("No se encontró el dataset maestro; se muestran solo datos de monitoreo.")
    k = D.kpis_inicio(maestro if maestro is not None else monitoreo, monitoreo)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("ANP monitoreadas", k["anp_monitoreadas"],
              help=f"De {k['anp_total_maestro']} ANP en el histórico.")
    c2.metric(f"Deforestación histórica {k['anios']}",
              f"{k['defo_historica_ha']:,.0f} ha")
    c3.metric(f"Pérdida prevista · {D.mes_legible(k['ultimo_mes'])}",
              f"{k['prediccion_proximo_ha']:,.1f} ha",
              help="Suma de la predicción del Frente 1 para el último mes evaluado.")
    c4.metric("ANP que requieren atención", k["con_alerta"],
              help="ANP con alguna alerta en el último mes evaluado.")

    izq, der = st.columns([1, 1])
    with izq:
        st.markdown("**Distribución de niveles de riesgo estimado** "
                    f"({D.mes_legible(k['ultimo_mes'])})")
        dist = k["dist_riesgo"]
        fig = px.bar(
            x=dist.index, y=dist.values,
            color=dist.index, color_discrete_map=D.COLOR_RIESGO,
            category_orders={"x": D.ORDEN_RIESGO},
            labels={"x": "Nivel de riesgo", "y": "ANP"},
        )
        fig.update_layout(showlegend=False, height=340)
        st.plotly_chart(fig, width="stretch")
    with der:
        st.markdown("**Deforestación mensual total (histórico)**")
        if maestro is not None:
            serie = D.serie_mensual(maestro, "AREA_DEFO_TOTAL")
            fig = px.area(serie, x="FECHA", y="AREA_DEFO_TOTAL",
                          labels={"AREA_DEFO_TOTAL": "Hectáreas", "FECHA": "Mes"})
            fig.update_traces(line_color="#2D6846", fillcolor="rgba(45,104,70,0.25)")
            fig.update_layout(height=340)
            st.plotly_chart(fig, width="stretch")
        else:
            st.info("Dataset maestro no disponible.")

    st.caption(
        "El riesgo se estima con el modelo de clasificación (Frente 2, CatBoost) "
        "y la pérdida prevista con el de regresión (Frente 1, Random Forest)."
    )


# --------------------------------------------------------------------------- #
# 02 · MAPA Y MONITOREO                                                         #
# --------------------------------------------------------------------------- #
def vista_mapa():
    st.subheader("Mapa de las ANP por nivel de riesgo")
    if coords is None:
        st.warning("No se encontró coordenadas_anp.csv.")
        return

    ultimo_mes = monitoreo["MES_EVALUADO"].max()
    ultimo = monitoreo.loc[monitoreo["MES_EVALUADO"].eq(ultimo_mes)]
    riesgo_est = ultimo.set_index("ANP_CODI")["RIESGO_ESTIMADO"]

    mapa = coords.copy()
    mapa["ANP"] = mapa["anp_codi"].map(
        monitoreo.drop_duplicates("ANP_CODI").set_index("ANP_CODI")["ANP"]
    )
    if maestro is not None:
        mapa["ANP"] = mapa["ANP"].fillna(
            maestro.drop_duplicates("ANP_CODI").set_index("ANP_CODI")["ANP"]
        )
        ult_defo = (
            maestro.sort_values("FECHA").drop_duplicates("ANP_CODI", keep="last")
            .set_index("ANP_CODI")["AREA_DEFO_TOTAL"]
        )
        mapa["defo"] = mapa["anp_codi"].map(ult_defo).fillna(0)
    else:
        mapa["defo"] = 0.0
    mapa["Riesgo estimado"] = (
        mapa["anp_codi"].map(riesgo_est).fillna("Sin monitoreo 2023")
    )

    orden = D.ORDEN_RIESGO + ["Sin monitoreo 2023"]
    colores = {**D.COLOR_RIESGO, "Sin monitoreo 2023": "#B9C2BC"}
    fig = px.scatter_geo(
        mapa, lat="lat", lon="lon", color="Riesgo estimado",
        color_discrete_map=colores, category_orders={"Riesgo estimado": orden},
        size=mapa["defo"].clip(lower=0) + 1, size_max=22,
        hover_name="ANP",
        hover_data={"anp_codi": True, "lat": ":.3f", "lon": ":.3f",
                    "defo": ":.1f", "confianza": True},
    )
    fig.update_geos(
        scope="south america",
        lataxis_range=[-19, 1], lonaxis_range=[-82, -68],
        showcountries=True, countrycolor="#8AA398",
        showland=True, landcolor="#EAF2EC", showrivers=True, rivercolor="#Bcd7e6",
    )
    fig.update_layout(height=560, margin=dict(l=0, r=0, t=10, b=0),
                      legend_title_text="Riesgo (último mes)")
    st.plotly_chart(fig, width="stretch")
    st.caption(
        "Color = nivel de riesgo estimado en el último mes evaluado "
        f"({D.mes_legible(ultimo_mes)}); tamaño = deforestación del último mes "
        "histórico. Las ANP sin monitoreo 2023 se muestran en gris. "
        "Coordenadas aproximadas al centroide (ver columna fuente/confianza)."
    )

    st.markdown("---")
    codigo = st.selectbox(
        "Selecciona un área natural protegida",
        nombres_anp.index.tolist(),
        format_func=lambda c: f"{nombres_anp[c]} ({c})",
        key="anp_mapa",
    )
    st.plotly_chart(historial_anp(codigo), width="stretch")


# --------------------------------------------------------------------------- #
# 03 · ¿QUÉ HACER?                                                             #
# --------------------------------------------------------------------------- #
def vista_que_hacer():
    ultimo_mes = monitoreo["MES_EVALUADO"].max()
    st.subheader(f"Prioridades de atención · {D.mes_legible(ultimo_mes)}")
    ultimo = monitoreo.loc[monitoreo["MES_EVALUADO"].eq(ultimo_mes)].copy()

    criticas = ultimo.loc[ultimo["RIESGO_ESTIMADO"].eq("CRÍTICO")]
    ambas = ultimo.loc[ultimo["TIPO_ALERTA"].eq(D.AMBAS)]

    c1, c2, c3 = st.columns(3)
    c1.metric("ANP en riesgo CRÍTICO", len(criticas))
    c2.metric("Con ambas señales", len(ambas))
    c3.metric("Pérdida prevista total", f"{ultimo['PREDICCION_HA'].sum():,.1f} ha")

    st.markdown("#### Orientaciones de seguimiento")
    orientadas = ultimo.sort_values(
        ["PRIORIDAD", "EXCESO_HA"], ascending=[True, False]
    )
    orientadas = orientadas.loc[orientadas["TIPO_ALERTA"].isin(D.TIPOS_ALERTA)]
    if orientadas.empty:
        st.info("Ninguna ANP tiene alertas activas en el último mes evaluado.")
    else:
        for fila in orientadas.itertuples(index=False):
            if fila.TIPO_ALERTA == D.AMBAS:
                msg = ("**Prioridad máxima.** Riesgo crítico y pérdida prevista "
                       f"por encima del umbral (+{fila.EXCESO_HA:.1f} ha). "
                       "Coordinar patrullaje y verificación en campo.")
                caja = st.error
            elif fila.TIPO_ALERTA == D.CRITICO:
                msg = ("Riesgo crítico estimado. Reforzar vigilancia preventiva "
                       "aunque la pérdida prevista no supere el umbral.")
                caja = st.warning
            else:
                msg = (f"Pérdida prevista sobre el umbral (+{fila.EXCESO_HA:.1f} ha). "
                       "Revisar causas probables y anticipar control.")
                caja = st.info
            caja(f"**{fila.ANP} ({fila.ANP_CODI})** · {msg}")

    st.markdown("#### Ranking de pérdida prevista")
    ranking = ultimo.sort_values(["PREDICCION_HA", "ANP_CODI"],
                                 ascending=[False, True])
    nombres = ranking["ANP"] + " (" + ranking["ANP_CODI"] + ")"
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=ranking["PREDICCION_HA"], y=nombres, orientation="h",
        marker_color="#2D6846", texttemplate="%{x:.1f} ha",
        textposition="outside", cliponaxis=False,
        customdata=ranking[["UMBRAL_ALERTA_HA", "EXCESO_HA"]].to_numpy(),
        hovertemplate="<b>%{y}</b><br>Pérdida prevista: %{x:.2f} ha<br>"
                      "Umbral: %{customdata[0]:.2f} ha<br>"
                      "Diferencia: %{customdata[1]:+.2f} ha<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=ranking["UMBRAL_ALERTA_HA"], y=nombres, mode="markers",
        name="Umbral histórico",
        marker=dict(symbol="line-ns", size=16, line=dict(color="#B65C22", width=2)),
        hovertemplate="%{y}<br>Umbral: %{x:.2f} ha<extra></extra>",
    ))
    maximo = ranking[["PREDICCION_HA", "UMBRAL_ALERTA_HA"]].max().max()
    fig.update_xaxes(title="Hectáreas", range=[0, max(1, maximo * 1.2)])
    fig.update_yaxes(categoryorder="array", categoryarray=nombres.tolist(),
                     autorange="reversed", automargin=True)
    fig.update_layout(height=max(320, 28 * len(ranking) + 120),
                      legend=dict(orientation="h", y=1.02, yanchor="bottom"),
                      margin=dict(t=60, b=40, r=20))
    st.plotly_chart(fig, width="stretch")


# --------------------------------------------------------------------------- #
# 04 · INDICADORES                                                             #
# --------------------------------------------------------------------------- #
def vista_indicadores():
    st.subheader("Indicadores históricos (2019–2023)")
    if maestro is None:
        st.warning("El dataset maestro no está disponible; esta sección lo requiere.")
        return

    codigos = st.multiselect(
        "Filtrar por ANP (vacío = todas)",
        options=sorted(maestro["ANP_CODI"].unique()),
        format_func=lambda c: f"{maestro.loc[maestro['ANP_CODI'].eq(c), 'ANP'].iloc[0]} ({c})",
    )
    datos = maestro if not codigos else maestro.loc[maestro["ANP_CODI"].isin(codigos)]

    t1, t2, t3, t4 = st.tabs([
        "Evolución de deforestación", "Actividades ilegales",
        "Variables ambientales", "Comparación entre ANP",
    ])

    with t1:
        serie = datos.groupby("FECHA")[["AREA_DEFO_TOTAL", "NUM_EVENTOS"]].sum().reset_index()
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=serie["FECHA"], y=serie["AREA_DEFO_TOTAL"],
                                 mode="lines", name="Deforestación (ha)",
                                 line=dict(color="#2D6846", width=2.5)))
        fig.add_trace(go.Bar(x=serie["FECHA"], y=serie["NUM_EVENTOS"],
                             name="N.º de eventos", marker_color="rgba(182,92,34,0.45)",
                             yaxis="y2"))
        fig.update_layout(
            height=420, yaxis=dict(title="Hectáreas"),
            yaxis2=dict(title="Eventos", overlaying="y", side="right",
                        showgrid=False),
            legend=dict(orientation="h", y=1.05),
        )
        st.plotly_chart(fig, width="stretch")

    with t2:
        cols = list(D.ACTIVIDADES)
        serie = datos.groupby("FECHA")[cols].sum().reset_index()
        largo = serie.melt("FECHA", var_name="Actividad", value_name="Hectáreas")
        largo["Actividad"] = largo["Actividad"].map(D.ACTIVIDADES)
        fig = px.area(largo, x="FECHA", y="Hectáreas", color="Actividad",
                      labels={"FECHA": "Mes"})
        fig.update_layout(height=420, legend=dict(orientation="h", y=1.08))
        st.plotly_chart(fig, width="stretch")
        totales = datos[cols].sum().rename(index=D.ACTIVIDADES)
        st.caption("Totales del periodo filtrado (ha): " + " · ".join(
            f"{k}: {v:,.0f}" for k, v in totales.items()))

    with t3:
        amb = list(D.AMBIENTALES)
        serie = datos.groupby("FECHA")[amb].mean().reset_index()
        variable = st.selectbox("Variable ambiental", amb,
                                format_func=lambda c: D.AMBIENTALES[c])
        fig = px.line(serie, x="FECHA", y=variable,
                      labels={"FECHA": "Mes", variable: D.AMBIENTALES[variable]})
        fig.update_traces(line_color="#246B98", line_width=2.5)
        fig.update_layout(height=400)
        st.plotly_chart(fig, width="stretch")

    with t4:
        variable = st.selectbox(
            "Variable a comparar", ["AREA_DEFO_TOTAL", "ILEGAL_HA", "NUM_EVENTOS"],
            format_func={"AREA_DEFO_TOTAL": "Deforestación total (ha)",
                         "ILEGAL_HA": "Actividad ilegal total (ha)",
                         "NUM_EVENTOS": "Eventos totales"}.get,
        )
        comp = (datos.groupby(["ANP_CODI", "ANP"])[variable].sum()
                .reset_index().sort_values(variable, ascending=True))
        fig = px.bar(comp, x=variable, y="ANP", orientation="h",
                     color=variable, color_continuous_scale="Greens")
        fig.update_layout(height=max(360, 22 * len(comp) + 120),
                          coloraxis_showscale=False)
        st.plotly_chart(fig, width="stretch")


# --------------------------------------------------------------------------- #
# 05 · CONFIANZA DEL MODELO                                                    #
# --------------------------------------------------------------------------- #
def vista_confianza():
    st.subheader("Confianza y desempeño de los modelos")
    st.caption("Resultados sobre el conjunto de prueba de 2023 (año no visto en "
               "el entrenamiento).")

    st.markdown("#### Frente 1 · Regresión (Random Forest) — pérdida de bosque")
    mae_vivo = mean_absolute_error(
        monitoreo["PERDIDA_OBSERVADA_HA"], monitoreo["PREDICCION_HA"])
    f1m = (metricas or {}).get("F1_regresion", {})
    c1, c2, c3 = st.columns(3)
    c1.metric("MAE", f"{f1m.get('MAE', mae_vivo):.2f} ha")
    c2.metric("RMSE", f"{f1m.get('RMSE', float('nan')):.2f} ha")
    c3.metric("R²", f"{f1m.get('R2', float('nan')):.2f}")

    st.markdown("#### Frente 2 · Clasificación (CatBoost) — nivel de riesgo")
    real = monitoreo["NIVEL_RIESGO"]
    estimado = monitoreo["RIESGO_ESTIMADO"]
    recall_critico = recall_score(real.eq("CRÍTICO"), estimado.eq("CRÍTICO"),
                                  zero_division=0)
    f2m = (metricas or {}).get("F2_clasificacion", {})
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Accuracy", f"{f2m.get('Accuracy', float('nan')):.1%}")
    c2.metric("Exactitud balanceada",
              f"{f2m.get('Balanced_Accuracy', balanced_accuracy_score(real, estimado)):.1%}")
    c3.metric("F1 macro",
              f"{f2m.get('F1_Macro', f1_score(real, estimado, average='macro')):.1%}")
    c4.metric("Recall de CRÍTICO", f"{recall_critico:.1%}")

    matriz = confusion_matrix(real, estimado, labels=D.ORDEN_RIESGO)
    fig = go.Figure(go.Heatmap(
        z=matriz, x=D.ORDEN_RIESGO, y=D.ORDEN_RIESGO, colorscale="Blues",
        colorbar=dict(title="Registros"),
        hovertemplate="Real: %{y}<br>Estimado: %{x}<br>Registros: %{z}<extra></extra>",
    ))
    for i, nivel_real in enumerate(D.ORDEN_RIESGO):
        for j, nivel_est in enumerate(D.ORDEN_RIESGO):
            valor = int(matriz[i, j])
            fig.add_annotation(x=nivel_est, y=nivel_real, text=str(valor),
                               showarrow=False,
                               font=dict(color="white" if valor > matriz.max() * 0.55
                                         else "#173D32"))
    fig.update_layout(title="Matriz de confusión · CatBoost (Frente 2)",
                      xaxis_title="Riesgo estimado", yaxis_title="Riesgo real",
                      height=440)
    fig.update_yaxes(autorange="reversed")
    st.plotly_chart(fig, width="stretch")

    with st.expander("¿Cómo funcionan los modelos?"):
        st.markdown(
            "- **Frente 1 (Random Forest):** predice las hectáreas que se "
            "perderán el mes siguiente a partir de la deforestación reciente, "
            "la estacionalidad y las variables del entorno.\n"
            "- **Frente 2 (CatBoost + SMOTENC):** clasifica el nivel de riesgo "
            "(BAJO/MODERADO/ALTO/CRÍTICO). SMOTENC equilibra la clase CRÍTICO, "
            "minoritaria en los datos.\n"
            "- La validación es **temporal**: se entrena con 2019–2022 y se "
            "evalúa con 2023, para imitar el uso real (predecir el futuro)."
        )
    with st.expander("Limitaciones"):
        st.markdown(
            "- El umbral de alerta de pérdida se basa en el histórico de cada "
            "ANP; ANP con poca historia tienen umbrales menos estables.\n"
            "- El modelo F1 es fuertemente estacional: la temporada seca domina "
            "la predicción.\n"
            "- Las predicciones cubren las 20 ANP con 60 meses completos; el "
            "resto del histórico se usa solo para contexto.\n"
            "- Las alertas orientan la revisión; su ausencia no descarta una "
            "pérdida inusual."
        )


# --------------------------------------------------------------------------- #
# 06 · DATOS Y CARGA                                                           #
# --------------------------------------------------------------------------- #
def vista_datos():
    st.subheader("Datos y carga")
    st.markdown(
        "Sube un CSV de monitoreo desde la **barra lateral**. El archivo se "
        "valida automáticamente antes de usarse."
    )
    fuente = archivo_subido.name if archivo_subido is not None else "datos_dashboard.csv (ejemplo)"
    st.info(f"Fuente activa: **{fuente}** · {len(monitoreo)} registros · "
            f"{monitoreo['ANP_CODI'].nunique()} ANP.")

    st.markdown("#### Validaciones que aplica el sistema")
    st.markdown(
        "- Columnas obligatorias presentes.\n"
        "- Fechas y valores numéricos con formato correcto.\n"
        "- Sin filas vacías ni duplicados (ANP + mes).\n"
        "- Niveles de riesgo y tipos de alerta dentro del catálogo."
    )

    st.markdown("#### Vista previa")
    st.dataframe(monitoreo.head(20), hide_index=True, width="stretch")

    # Historial de cargas dentro de la sesión actual.
    if "historial_cargas" not in st.session_state:
        st.session_state["historial_cargas"] = []
    if archivo_subido is not None:
        registro = (archivo_subido.name, len(monitoreo))
        if registro not in st.session_state["historial_cargas"]:
            st.session_state["historial_cargas"].append(registro)

    st.markdown("#### Historial de cargas (sesión actual)")
    if st.session_state["historial_cargas"]:
        hist = pd.DataFrame(st.session_state["historial_cargas"],
                            columns=["Archivo", "Registros"])
        st.dataframe(hist, hide_index=True, width="stretch")
    else:
        st.caption("Aún no has subido archivos en esta sesión.")
    st.caption(
        "El guardado permanente y el historial entre sesiones requieren la base "
        "de datos (PostgreSQL en Railway), que el proyecto tiene diseñada pero no "
        "conectada a este dashboard todavía."
    )


# --------------------------------------------------------------------------- #
# 07 · REPORTES                                                               #
# --------------------------------------------------------------------------- #
def vista_reportes():
    st.subheader("Reportes y exportación")

    st.markdown("#### Informe por ANP")
    codigo = st.selectbox("ANP", nombres_anp.index.tolist(),
                          format_func=lambda c: f"{nombres_anp[c]} ({c})",
                          key="anp_reporte")
    detalle = monitoreo.loc[monitoreo["ANP_CODI"].eq(codigo)].copy()
    detalle_fmt = detalle[[
        "MES_EVALUADO", "PERDIDA_OBSERVADA_HA", "PREDICCION_HA",
        "UMBRAL_ALERTA_HA", "EXCESO_HA", "RIESGO_ESTIMADO", "NIVEL_RIESGO",
        "TIPO_ALERTA",
    ]].copy()
    detalle_fmt["MES_EVALUADO"] = detalle_fmt["MES_EVALUADO"].dt.strftime("%Y-%m")
    st.dataframe(detalle_fmt.round(2), hide_index=True, width="stretch")
    st.download_button(
        f"Descargar informe de {nombres_anp[codigo]} ({codigo})",
        data=detalle_fmt.round(4).to_csv(index=False).encode("utf-8-sig"),
        file_name=f"informe_{codigo}.csv", mime="text/csv",
    )

    st.markdown("#### Resumen general")
    resumen = (monitoreo.groupby(["ANP_CODI", "ANP"])
               .agg(meses=("MES_EVALUADO", "nunique"),
                    perdida_prevista_total=("PREDICCION_HA", "sum"),
                    meses_con_alerta=("TIPO_ALERTA",
                                      lambda s: s.isin(D.TIPOS_ALERTA).sum()),
                    meses_criticos=("RIESGO_ESTIMADO",
                                    lambda s: s.eq("CRÍTICO").sum()))
               .reset_index().sort_values("perdida_prevista_total", ascending=False))
    st.dataframe(resumen.round(2), hide_index=True, width="stretch")
    st.download_button(
        "Descargar resumen general (CSV)",
        data=resumen.round(4).to_csv(index=False).encode("utf-8-sig"),
        file_name="resumen_general.csv", mime="text/csv",
    )

    st.markdown("#### Exportar predicciones de los modelos finales")
    c1, c2 = st.columns(2)
    try:
        with c1:
            st.download_button(
                "Predicciones Frente 1 (Random Forest)",
                data=RUTA_PRED_F1.read_bytes(),
                file_name="predicciones_frente1.csv", mime="text/csv")
        with c2:
            st.download_button(
                "Predicciones Frente 2 (CatBoost)",
                data=RUTA_PRED_F2.read_bytes(),
                file_name="predicciones_frente2.csv", mime="text/csv")
    except OSError:
        st.caption("Archivos de predicciones no disponibles en esta ruta.")


# --------------------------------------------------------------------------- #
# 08 · AYUDA Y DETALLE TÉCNICO                                                 #
# --------------------------------------------------------------------------- #
def vista_ayuda():
    st.subheader("Ayuda y detalle técnico")

    with st.expander("Guía de uso", expanded=True):
        st.markdown(
            "1. **Inicio:** panorama general y niveles de riesgo.\n"
            "2. **Mapa:** ubicación de las ANP coloreadas por riesgo; elige una "
            "para ver su historial.\n"
            "3. **¿Qué hacer?:** prioridades y orientaciones de seguimiento.\n"
            "4. **Indicadores:** evolución histórica, actividades ilegales y "
            "variables ambientales.\n"
            "5. **Confianza del modelo:** métricas y limitaciones.\n"
            "6. **Datos y carga:** sube tu propio CSV de monitoreo.\n"
            "7. **Reportes:** descarga informes y predicciones."
        )

    with st.expander("Glosario"):
        st.markdown(
            "- **ANP:** Área Natural Protegida.\n"
            "- **Pérdida observada / prevista:** hectáreas deforestadas reales / "
            "estimadas por el modelo para el mes.\n"
            "- **Umbral de alerta:** pérdida inusual según el histórico de la "
            "ANP (percentil alto); si la previsión lo supera, se activa alerta.\n"
            "- **Nivel de riesgo:** BAJO, MODERADO, ALTO o CRÍTICO.\n"
            "- **Temporada seca:** meses de mayo a octubre.\n"
            "- **Frente 1 / Frente 2:** modelos de regresión y de clasificación."
        )

    with st.expander("Arquitectura y fuentes de datos"):
        st.markdown(
            "- **Datos:** dataset mensual de 31 ANP (2019–2023) con "
            "deforestación, actividades ilegales y variables ambientales.\n"
            "- **Modelos:** `models/final/` (Random Forest y CatBoost + "
            "preprocesadores).\n"
            "- **Dashboard:** Streamlit + Plotly, lee `datos_dashboard.csv` y el "
            "dataset maestro.\n"
            "- **API y base de datos:** FastAPI + PostgreSQL en Railway (diseñadas; "
            "integración pendiente de conexión)."
        )

    with st.expander("Versiones de los modelos", expanded=True):
        if metricas is not None:
            f1m = metricas.get("F1_regresion", {})
            f2m = metricas.get("F2_clasificacion", {})
            tabla = pd.DataFrame([
                {"Frente": "F1 · Regresión", "Modelo": f1m.get("modelo", "Random Forest"),
                 "Métrica principal": f"MAE {f1m.get('MAE', float('nan')):.2f} ha · "
                                      f"R² {f1m.get('R2', float('nan')):.2f}"},
                {"Frente": "F2 · Clasificación", "Modelo": f2m.get("modelo", "CatBoost"),
                 "Métrica principal": f"Accuracy {f2m.get('Accuracy', float('nan')):.1%} · "
                                      f"F1 macro {f2m.get('F1_Macro', float('nan')):.1%}"},
            ])
            st.dataframe(tabla, hide_index=True, width="stretch")
        else:
            st.caption("metricas_finales.json no disponible.")


# --------------------------------------------------------------------------- #
# Enrutado                                                                      #
# --------------------------------------------------------------------------- #
VISTAS = {
    SECCIONES[0]: vista_inicio,
    SECCIONES[1]: vista_mapa,
    SECCIONES[2]: vista_que_hacer,
    SECCIONES[3]: vista_indicadores,
    SECCIONES[4]: vista_confianza,
    SECCIONES[5]: vista_datos,
    SECCIONES[6]: vista_reportes,
    SECCIONES[7]: vista_ayuda,
}
VISTAS[seccion]()
