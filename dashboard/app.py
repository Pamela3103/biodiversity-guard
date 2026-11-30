"""Biodiversity Guard - Dashboard de monitoreo y predicción de deforestación.

Nueve secciones (estructura del Hito 4):
  01 Inicio - 02 Mapa y monitoreo - 03 ¿Qué hacer? - 04 Indicadores
  05 Confianza del modelo - 06 Datos y carga - 07 Reportes - 08 Ayuda

Datos 100% reales:
  - Monitoreo 2023 (datos_dashboard.csv o CSV subido): predicciones de los
    modelos finales (Random Forest F1 y CatBoost F2) y alertas.
  - Histórico maestro (data/raw): 2019-2023, deforestación, actividades
    ilegales y variables ambientales.
  - Métricas finales (models/final/metricas_finales.json).
  - Coordenadas de las ANP (coordenadas_anp.csv, con fuente y confianza).
"""
import json
import os
import sys
import time
import urllib.request
from io import BytesIO
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from sklearn.metrics import confusion_matrix, recall_score

import datos as D

# El cálculo del umbral vive en src/ (lo comparten dashboard y utilidades).
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import calcular_umbrales as U  # noqa: E402

st.set_page_config(
    page_title="Biodiversity Guard",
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
      /* Ocultar SOLO menú, botón Deploy, status y pie - nunca el control del sidebar */
      #MainMenu {visibility: hidden;}
      [data-testid="stAppDeployButton"] {display: none;}
      [data-testid="stStatusWidget"] {display: none;}
      [data-testid="stDecoration"] {display: none;}
      footer {display: none;}
      header[data-testid="stHeader"] {background: transparent;}
      /* Garantizar que el botón para ABRIR/CERRAR el sidebar siempre esté visible */
      [data-testid="stSidebarCollapsedControl"],
      [data-testid="collapsedControl"] {
        display: flex !important; visibility: visible !important;
        opacity: 1 !important; z-index: 1000;
      }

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

      /* === Globos de ayuda (hover) en elementos propios === */
      .bgtip {
        display: inline-flex; align-items: center; justify-content: center;
        width: 1.05rem; height: 1.05rem; margin-left: 0.45rem; border-radius: 50%;
        background: #CFE3D8; color: #1E6E4F; font-size: 0.72rem; font-weight: 700;
        font-style: normal; cursor: help; position: relative; vertical-align: middle;
        line-height: 1;
      }
      .bgtip::after {
        content: attr(data-tip); position: absolute; left: 50%; top: 150%;
        transform: translateX(-50%) translateY(-4px); z-index: 9999;
        min-width: 210px; max-width: 340px; white-space: normal; text-align: left;
        background: #173D32; color: #FFFFFF; padding: 0.55rem 0.75rem;
        border-radius: 10px; font-size: 0.78rem; font-weight: 400; line-height: 1.35;
        box-shadow: 0 6px 20px rgba(23, 61, 50, 0.22);
        opacity: 0; visibility: hidden; transition: opacity 0.15s, transform 0.15s;
        pointer-events: none;
      }
      .bgtip::before {
        content: ""; position: absolute; left: 50%; top: 150%;
        transform: translateX(-50%) translateY(-10px);
        border: 6px solid transparent; border-bottom-color: #173D32; z-index: 9999;
        opacity: 0; visibility: hidden; transition: opacity 0.15s;
      }
      .bgtip:hover::after {
        opacity: 1; visibility: visible; transform: translateX(-50%) translateY(0);
      }
      .bgtip:hover::before { opacity: 1; visibility: visible; }

      .bg-h { display: flex; align-items: center; }
      .bg-tit {
        font-weight: 700; color: #173D32; font-size: 1rem;
        margin: 0.4rem 0 0.2rem; display: flex; align-items: center;
      }

      /* Evitar que los contenedores recorten el globo */
      [data-testid="stVerticalBlock"], [data-testid="column"] { overflow: visible; }

      /* Ícono de ayuda nativo (help=) en verde de marca + cursor de ayuda */
      [data-testid="stTooltipIcon"] svg { stroke: #1E6E4F; }
      [title] { cursor: help; }

      /* Ocultar el ancla (ícono de enlace) que Streamlit añade a los encabezados */
      h1 a, h2 a, h3 a,
      [data-testid="stHeaderActionElements"] { display: none !important; }

      /* Pulido fino: captions, alertas y expanders */
      [data-testid="stCaptionContainer"] { color: #5B6B63; }
      [data-testid="stExpander"] summary { font-weight: 600; color: #173D32; }
      [data-testid="stExpander"] summary:hover { color: #1E6E4F; }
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


# URL pública de la API (FastAPI + PostgreSQL en Railway). Si está definida, el
# dashboard consume los datos EN VIVO desde la API; si falla, cae al CSV local.
API_URL = os.getenv("API_URL", "").rstrip("/")


# Sin ttl: la respuesta se cachea hasta el próximo despliegue (que es cuando los
# datos pueden cambiar), así que entrar al tablero es instantáneo tras la primera
# carga. El spinner solo aparece en esa primera carga en frío.
@st.cache_data(show_spinner="Cargando datos en vivo...")
def _api_csv(endpoint):
    """Trae un endpoint JSON de la API y lo devuelve como bytes CSV, compatibles
    con los parsers D.cargar_*. Lanza excepción si la API no responde."""
    url = f"{API_URL}/{endpoint}"
    with urllib.request.urlopen(url, timeout=12) as resp:
        registros = json.loads(resp.read().decode("utf-8"))
    return pd.DataFrame(registros).to_csv(index=False).encode("utf-8")


# --------------------------------------------------------------------------- #
# Barra lateral: fuente de datos y navegación                                  #
# --------------------------------------------------------------------------- #
st.sidebar.title("Biodiversity Guard")
st.sidebar.header("Fuente de datos")
archivo_subido = st.sidebar.file_uploader(
    "Subir un CSV de monitoreo",
    type="csv",
    help=(
        "Columnas mínimas: ANP_CODI, ANP, MES_EVALUADO (YYYY-MM), "
        "PERDIDA_OBSERVADA_HA, PREDICCION_HA, RIESGO_ESTIMADO y NIVEL_RIESGO. "
        "El umbral, el exceso y la alerta se recalculan solos desde el "
        "histórico; no hace falta precalcularlos. Si no subes nada, se usan "
        "los datos de ejemplo de 2023."
    ),
)

# Ventana del histórico con la que se recalcula el umbral (p75 por ANP y
# temporada). "Todo el histórico" reproduce los umbrales validados del proyecto;
# las ventanas móviles hacen que el umbral se adapte a lo más reciente.
_VENTANAS = {
    "Todo el histórico (recomendado)": None,
    "Últimos 36 meses": 36,
    "Últimos 24 meses": 24,
}
_opcion_ventana = st.sidebar.selectbox(
    "Histórico para el umbral",
    list(_VENTANAS),
    index=0,
    help=(
        "Con cuánta historia se calcula el umbral de alerta de cada ANP. "
        "'Todo el histórico' usa 2019-2022 y reproduce los umbrales validados; "
        "una ventana móvil recalcula con los meses más recientes y se adapta a "
        "cambios nuevos."
    ),
)
ventana_meses = _VENTANAS[_opcion_ventana]

# Fuente de datos del monitoreo. Prioridad: archivo subido → API en vivo
# (PostgreSQL en Railway) → CSV del repositorio. Nunca se rompe: si la API
# falla, cae al CSV.
fuente_monitoreo = "csv"
try:
    if archivo_subido is not None:
        monitoreo = cargar_monitoreo(archivo_subido.getvalue())
        fuente_monitoreo = "subido"
    elif API_URL:
        try:
            monitoreo = cargar_monitoreo(_api_csv("api/monitoreo"))
            fuente_monitoreo = "api"
        except Exception:
            monitoreo = cargar_monitoreo(leer(RUTA_MONITOREO))
            fuente_monitoreo = "csv"
    else:
        monitoreo = cargar_monitoreo(leer(RUTA_MONITOREO))
except (OSError, ValueError) as error:
    st.error(f"No se pudo cargar el monitoreo: {error}")
    if archivo_subido is not None:
        st.info("Revisa el formato del archivo subido o retíralo.")
    st.stop()

if fuente_monitoreo == "subido":
    st.sidebar.success(f"Usando archivo subido: {archivo_subido.name}")
elif fuente_monitoreo == "api":
    st.sidebar.success("Datos en vivo - API + PostgreSQL (Railway)")
else:
    st.sidebar.info("Datos locales (CSV del repositorio)")

# Maestro histórico: también desde la API si está disponible, con respaldo CSV.
try:
    if API_URL:
        try:
            maestro = cargar_maestro(_api_csv("api/maestro"))
        except Exception:
            maestro = cargar_maestro(leer(RUTA_MAESTRO))
    else:
        maestro = cargar_maestro(leer(RUTA_MAESTRO))
except (OSError, ValueError):
    maestro = None

try:
    coords = cargar_coords(leer(RUTA_COORDS))
except OSError:
    coords = None

try:
    metricas = cargar_metricas(leer(RUTA_METRICAS))
except (OSError, ValueError):
    metricas = None

# --------------------------------------------------------------------------- #
# Recálculo EN VIVO del umbral de alerta.                                      #
# El umbral de cada ANP y temporada se recalcula aquí a partir de la pérdida   #
# mensual histórica del maestro (p75; src/calcular_umbrales.py), y se vuelven  #
# a derivar el exceso y las alertas. Con "Todo el histórico" reproduce los     #
# umbrales validados; al subir un CSV o acortar la ventana, se recalcula de    #
# verdad. No se inventa nada: sin histórico suficiente, el umbral se marca     #
# poco confiable (CONFIABLE=False) y las ANP sin historia quedan sin umbral.   #
# --------------------------------------------------------------------------- #
umbrales_vigentes = None
umbral_recalculado = False
if maestro is not None and "AREA_DEFO_TOTAL" in maestro.columns:
    try:
        corte = pd.to_datetime(monitoreo["MES_EVALUADO"]).min()
        umbrales_vigentes = U.calcular_umbrales(
            maestro, col_fecha="FECHA", corte=corte, ventana_meses=ventana_meses
        )
        monitoreo = U.aplicar_umbrales(monitoreo, umbrales_vigentes)
        monitoreo["PRIORIDAD"] = D.prioridad_alerta(monitoreo["TIPO_ALERTA"])
        monitoreo = monitoreo.sort_values(
            ["MES_EVALUADO", "ANP_CODI"]
        ).reset_index(drop=True)
        umbral_recalculado = True
    except Exception as error:  # noqa: BLE001
        st.sidebar.warning(f"No se pudo recalcular el umbral: {error}")

# Si no se pudo recalcular y el CSV tampoco traía las columnas derivadas, no se
# puede continuar: se avisa en lugar de romper más adelante.
_faltan_derivadas = {"UMBRAL_ALERTA_HA", "EXCESO_HA", "TIPO_ALERTA"} - set(monitoreo.columns)
if _faltan_derivadas:
    st.error(
        "No hay histórico para calcular el umbral y el CSV subido no trae las "
        "columnas derivadas (" + ", ".join(sorted(_faltan_derivadas)) + "). "
        "Sube un histórico (maestro) o un CSV que ya incluya esas columnas."
    )
    st.stop()

nombres_anp = (
    monitoreo.drop_duplicates("ANP_CODI")
    .set_index("ANP_CODI")["ANP"]
    .sort_values()
)
meses_disponibles = [
    pd.Timestamp(f) for f in sorted(monitoreo["MES_EVALUADO"].unique())
]

SECCIONES = [
    "01 - Inicio",
    "02 - Mapa y monitoreo",
    "03 - ¿Qué hacer?",
    "04 - Indicadores",
    "05 - Confianza del modelo",
    "06 - Datos y carga",
    "07 - Reportes",
    "08 - Ayuda y detalle técnico",
    "09 - Estado del sistema",
]
st.sidebar.header("Secciones")
seccion = st.sidebar.radio(
    "Ir a", SECCIONES, label_visibility="collapsed",
    help="Navega entre las 9 secciones del tablero. Cada una abre una vista distinta.",
)

st.markdown(
    """
    <div style="background:#173D32;color:#FFFFFF;border-radius:14px;
                padding:1.2rem 1.5rem;margin-bottom:1rem;">
        <div style="font-size:0.85rem;color:#D4E9DF;">
            MONITOREO Y PREDICCIÓN DE DEFORESTACIÓN EN ÁREAS NATURALES
            PROTEGIDAS - PERÚ
        </div>
        <div style="font-size:2rem;font-weight:700;">Biodiversity Guard</div>
    </div>
    """,
    unsafe_allow_html=True,
)


# --------------------------------------------------------------------------- #
# Encabezados con globo de ayuda (hover). _sub = sección, _tit = bloque/gráfico #
# --------------------------------------------------------------------------- #
import html as _html


def _sub(texto, tip):
    """Encabezado de sección con globo explicativo al pasar el cursor por la 'i'."""
    t = _html.escape(tip, quote=True)
    st.markdown(
        f'<h2 class="bg-h">{_html.escape(texto)}'
        f'<span class="bgtip" data-tip="{t}">i</span></h2>',
        unsafe_allow_html=True,
    )


def _tit(texto, tip):
    """Título de bloque o gráfico con globo explicativo al pasar el cursor por la 'i'."""
    t = _html.escape(tip, quote=True)
    st.markdown(
        f'<div class="bg-tit">{_html.escape(texto)}'
        f'<span class="bgtip" data-tip="{t}">i</span></div>',
        unsafe_allow_html=True,
    )


def _check(ok, titulo, detalle, tip=None):
    """Tarjeta de verificación: acento de color, pill de estado, valor y globo."""
    color = "#1E6E4F" if ok else "#9B263B"
    bg = "#EEF6F1" if ok else "#FBEEF0"
    estado = "OK" if ok else "REVISAR"
    tipspan = (f'<span class="bgtip" data-tip="{_html.escape(tip, quote=True)}">i</span>'
               if tip else "")
    st.markdown(
        f'<div style="display:flex;align-items:center;gap:.6rem;background:{bg};'
        f'border-left:4px solid {color};border-radius:10px;padding:.6rem .85rem;'
        'margin-bottom:.45rem;flex-wrap:wrap;">'
        f'<span style="font-size:.64rem;font-weight:700;letter-spacing:.04em;'
        f'color:#FFFFFF;background:{color};border-radius:999px;padding:.14rem .55rem;'
        f'flex:0 0 auto;">{estado}</span>'
        f'<span style="font-weight:600;color:#173D32;">{_html.escape(titulo)}</span>'
        f'<span style="color:#5B6B63;">- {_html.escape(str(detalle))}</span>'
        f'{tipspan}</div>',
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
            hovertemplate="%{x|%m/%Y} - Pérdida prevista: %{y:.2f} ha"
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
# 01 - INICIO                                                                   #
# --------------------------------------------------------------------------- #
def _fig_limpia(fig, height=340):
    """Estilo consistente y sobrio para todos los gráficos (menos 'notebook')."""
    fig.update_layout(
        height=height,
        template="plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="sans-serif", color="#1C2B24", size=13),
        margin=dict(t=20, r=16, b=40, l=8),
    )
    fig.update_xaxes(showgrid=False, zeroline=False,
                     linecolor="#D8E2DC", ticks="outside", tickcolor="#D8E2DC")
    fig.update_yaxes(showgrid=True, gridcolor="rgba(28,43,36,0.08)", zeroline=False)
    return fig


def vista_inicio():
    _sub("Panorama general",
         "Resumen ejecutivo: cuántas ANP se monitorean, deforestación histórica "
         "acumulada, pérdida prevista para el último mes y cuántas ANP requieren "
         "atención. Es el punto de entrada del tablero.")
    if maestro is None:
        st.warning("No se encontró el dataset maestro; se muestran solo datos de monitoreo.")
    k = D.kpis_inicio(maestro if maestro is not None else monitoreo, monitoreo)
    mes_txt = D.mes_legible(k["ultimo_mes"])

    st.caption(
        f"Las cifras del 'último mes' corresponden al mes más reciente de los "
        f"datos cargados (ahora **{mes_txt}**); se actualizan solas cuando se "
        f"ingresan datos de un mes posterior."
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("ANP monitoreadas", k["anp_monitoreadas"],
              help=f"De {k['anp_total_maestro']} ANP en el histórico.")
    c2.metric(f"Deforestación histórica {k['anios']}",
              f"{k['defo_historica_ha']:,.0f} ha",
              help="Hectáreas deforestadas acumuladas en todo el periodo histórico "
                   "disponible (suma de todas las ANP).")
    c3.metric("Pérdida prevista - último mes",
              f"{k['prediccion_proximo_ha']:,.1f} ha",
              help=f"Suma de la predicción del Frente 1 para el último mes "
                   f"disponible ({mes_txt}).")
    c4.metric("ANP que requieren atención", k["con_alerta"],
              help="ANP con alguna alerta en el último mes evaluado.")

    izq, der = st.columns([1, 1])
    with izq:
        _tit("Distribución de niveles de riesgo estimado (último mes)",
             "Cuántas ANP caen en cada nivel de riesgo (BAJO, MODERADO, ALTO, "
             "CRÍTICO) según el modelo de clasificación, para el último mes evaluado.")
        dist = k["dist_riesgo"].reindex(D.ORDEN_RIESGO, fill_value=0)
        fig = go.Figure(go.Pie(
            labels=list(dist.index), values=list(dist.values), hole=0.58,
            sort=False, direction="clockwise",
            marker=dict(colors=[D.COLOR_RIESGO[n] for n in dist.index],
                        line=dict(color="#FFFFFF", width=2)),
            texttemplate="%{value}", textfont=dict(size=15, color="#FFFFFF"),
            hovertemplate="<b>%{label}</b><br>%{value} ANP "
                          "(%{percent})<extra></extra>",
        ))
        fig.add_annotation(text=f"<b>{int(dist.sum())}</b><br>ANP",
                           showarrow=False, font=dict(size=18, color="#1C2B24"))
        fig.update_layout(
            height=340, template="plotly_white",
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(t=10, r=10, b=10, l=10),
            legend=dict(orientation="h", y=-0.08, x=0.5, xanchor="center"),
        )
        st.plotly_chart(fig, width="stretch")
    with der:
        _tit("Deforestación mensual total (histórico)",
             "Evolución mes a mes de las hectáreas deforestadas sumando todas las "
             "ANP, en todo el periodo histórico. Útil para ver tendencia y "
             "estacionalidad.")
        if maestro is not None:
            serie = D.serie_mensual(maestro, "AREA_DEFO_TOTAL")
            fig = px.area(serie, x="FECHA", y="AREA_DEFO_TOTAL",
                          labels={"AREA_DEFO_TOTAL": "Hectáreas", "FECHA": "Mes"})
            fig.update_traces(line_color="#2D6846", line_width=2,
                              fillcolor="rgba(45,104,70,0.18)",
                              hovertemplate="%{x|%b %Y}<br>%{y:.0f} ha<extra></extra>")
            _fig_limpia(fig)
            st.plotly_chart(fig, width="stretch")
        else:
            st.info("Dataset maestro no disponible.")

    # --- Alertas generadas (debajo de los gráficos) -------------------------
    _tit("Alertas generadas - último mes",
         "Qué atender primero. A la izquierda, las ANP cuya pérdida prevista "
         "supera su umbral (Frente 1). A la derecha, las ANP con riesgo crítico o "
         "alto (Frente 2). El plan de acción detallado está en «¿Qué hacer?».")
    ultimo = monitoreo.loc[monitoreo["MES_EVALUADO"].eq(k["ultimo_mes"])].copy()
    _supera = ultimo["PREDICCION_HA"] > ultimo["UMBRAL_ALERTA_HA"]
    sobre_umbral = (ultimo.loc[_supera]
                    .sort_values("EXCESO_HA", ascending=False))
    riesgo_ca = (ultimo.loc[ultimo["RIESGO_ESTIMADO"].isin(["CRÍTICO", "ALTO"])]
                 .assign(_o=lambda d: d["RIESGO_ESTIMADO"].map(
                     {"CRÍTICO": 0, "ALTO": 1}))
                 .sort_values(["_o", "PREDICCION_HA"], ascending=[True, False]))

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown(f"**Pérdida prevista sobre el umbral - {len(sobre_umbral)} ANP**")
        if sobre_umbral.empty:
            st.success("Ninguna ANP supera su umbral este mes.")
        else:
            t = sobre_umbral[["ANP", "ANP_CODI", "PREDICCION_HA",
                              "UMBRAL_ALERTA_HA", "EXCESO_HA"]].copy()
            t.columns = ["ANP", "Código", "Prevista (ha)", "Umbral (ha)", "Exceso (ha)"]
            st.dataframe(t.round(1), hide_index=True, width="stretch")
    with col_b:
        n_crit = int(riesgo_ca["RIESGO_ESTIMADO"].eq("CRÍTICO").sum())
        n_alto = int(riesgo_ca["RIESGO_ESTIMADO"].eq("ALTO").sum())
        st.markdown(f"**Riesgo crítico o alto - {n_crit} crítico(s), {n_alto} alto(s)**")
        if riesgo_ca.empty:
            st.success("Ninguna ANP en riesgo crítico o alto este mes.")
        else:
            t = riesgo_ca[["ANP", "ANP_CODI", "RIESGO_ESTIMADO", "PREDICCION_HA"]].copy()
            t.columns = ["ANP", "Código", "Riesgo", "Prevista (ha)"]
            st.dataframe(t.round(1), hide_index=True, width="stretch")

    st.caption(
        "El riesgo se estima con el modelo de clasificación (Frente 2, CatBoost) "
        "y la pérdida prevista con el de regresión (Frente 1, Random Forest)."
    )


# --------------------------------------------------------------------------- #
# 02 - MAPA Y MONITOREO                                                         #
# --------------------------------------------------------------------------- #
def vista_mapa():
    _sub("Mapa de las ANP por nivel de riesgo",
         "Mapa del Perú con cada Área Natural Protegida ubicada en su centroide. "
         "El color indica el riesgo del último mes y el tamaño, la deforestación "
         "reciente. Pasa el cursor sobre cada punto para ver sus datos.")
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
        mapa["anp_codi"].map(riesgo_est).fillna("Sin monitoreo")
    )

    orden = D.ORDEN_RIESGO + ["Sin monitoreo"]
    colores = {**D.COLOR_RIESGO, "Sin monitoreo": "#B9C2BC"}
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
    n_sin = int((mapa["Riesgo estimado"].eq("Sin monitoreo")).sum())
    st.caption(
        "Color = nivel de riesgo estimado en el último mes evaluado "
        f"({D.mes_legible(ultimo_mes)}); tamaño = deforestación del último mes "
        "histórico. Coordenadas aproximadas al centroide (ver columna "
        "fuente/confianza)."
    )
    st.caption(
        f"**Sin monitoreo (gris):** {n_sin} ANP del histórico que no están en el "
        "panel de monitoreo (las 20 ANP con 60 meses completos). No tienen "
        "predicción ni alerta del modelo; se muestran solo para ubicarlas en el mapa."
    )

    st.markdown("---")
    codigo = st.selectbox(
        "Selecciona un área natural protegida",
        nombres_anp.index.tolist(),
        format_func=lambda c: f"{nombres_anp[c]} ({c})",
        key="anp_mapa",
        help="Elige una ANP para ver abajo su serie mensual de pérdida observada, "
             "prevista y el umbral de alerta.",
    )
    _tit("Historial de la ANP seleccionada",
         "Compara la pérdida real (observada), la prevista por el modelo y el "
         "umbral de alerta mes a mes. Los diamantes marcan los meses con alerta.")
    st.plotly_chart(historial_anp(codigo), width="stretch")


# --------------------------------------------------------------------------- #
# 03 - ¿QUÉ HACER?                                                             #
# --------------------------------------------------------------------------- #
def vista_que_hacer():
    ultimo_mes = monitoreo["MES_EVALUADO"].max()
    _sub("Prioridades de atención - último mes disponible",
         "Qué ANP atender primero y qué acción tomar según la alerta: riesgo "
         "crítico, doble señal y el ranking de pérdida prevista. Se actualiza con "
         "el último mes de datos cargado.")
    st.caption(f"Último mes disponible: **{D.mes_legible(ultimo_mes)}**.")
    ultimo = monitoreo.loc[monitoreo["MES_EVALUADO"].eq(ultimo_mes)].copy()

    criticas = ultimo.loc[ultimo["RIESGO_ESTIMADO"].eq("CRÍTICO")]
    ambas = ultimo.loc[ultimo["TIPO_ALERTA"].eq(D.AMBAS)]

    c1, c2, c3 = st.columns(3)
    c1.metric("ANP en riesgo CRÍTICO", len(criticas),
              help="ANP que el modelo de clasificación marcó como riesgo CRÍTICO "
                   "en el último mes evaluado.")
    c2.metric("Con ambas señales", len(ambas),
              help="ANP que tienen a la vez riesgo CRÍTICO y pérdida prevista por "
                   "encima de su umbral: máxima prioridad.")
    c3.metric("Pérdida prevista total", f"{ultimo['PREDICCION_HA'].sum():,.1f} ha",
              help="Suma de las hectáreas que el modelo de regresión prevé perder "
                   "este mes en todas las ANP monitoreadas.")

    # --- Qué acción tomar según el nivel de la alerta -----------------------
    _tit("Acciones según el nivel de alerta",
         "Guía de decisión: qué hacer ante cada tipo de alerta, con qué urgencia "
         "y quién la ejecuta. 'ANP ahora' es cuántas ANP caen en ese nivel este mes.")
    n_ambas = len(ambas)
    n_crit_solo = int(ultimo["TIPO_ALERTA"].eq(D.CRITICO).sum())
    n_perdida = int(ultimo["TIPO_ALERTA"].eq(D.PERDIDA).sum())
    n_alto = int(ultimo.loc[~ultimo["TIPO_ALERTA"].isin(D.TIPOS_ALERTA),
                            "RIESGO_ESTIMADO"].eq("ALTO").sum())
    n_sin = int(ultimo["TIPO_ALERTA"].eq(D.SIN_ALERTA).sum()) - n_alto
    acciones = pd.DataFrame([
        {"Nivel": "Máxima prioridad",
         "Cuándo aplica": "Riesgo CRÍTICO y pérdida prevista sobre el umbral (ambas señales)",
         "Qué hacer": "Coordinar patrullaje y verificación en campo de inmediato",
         "Quién": "Jefatura del ANP + guardaparques (SERNANP)",
         "ANP ahora": n_ambas},
        {"Nivel": "Alta",
         "Cuándo aplica": "Riesgo CRÍTICO estimado (aunque no supere el umbral)",
         "Qué hacer": "Reforzar vigilancia preventiva y monitoreo satelital",
         "Quién": "Guardaparques del ANP",
         "ANP ahora": n_crit_solo},
        {"Nivel": "Media",
         "Cuándo aplica": "Pérdida prevista por encima del umbral histórico",
         "Qué hacer": "Revisar causas probables y anticipar control",
         "Quién": "Equipo técnico de monitoreo",
         "ANP ahora": n_perdida},
        {"Nivel": "Seguimiento",
         "Cuándo aplica": "Riesgo ALTO sin superar el umbral",
         "Qué hacer": "Mantener observación en la rutina semanal",
         "Quién": "Equipo técnico de monitoreo",
         "ANP ahora": n_alto},
        {"Nivel": "Sin alerta",
         "Cuándo aplica": "Sin riesgo crítico/alto ni exceso sobre el umbral",
         "Qué hacer": "Sin acción especial; continuar el monitoreo regular",
         "Quién": "-",
         "ANP ahora": max(n_sin, 0)},
    ])
    st.dataframe(acciones, hide_index=True, width="stretch")
    st.caption(
        "Límite del dato: la predicción es mensual y por ANP; orienta la "
        "prioridad, pero no indica el día ni el punto exacto dentro del área. "
        "Las acciones son recomendaciones de apoyo a la decisión, no sustituyen "
        "el criterio del personal de campo."
    )

    _tit("Orientaciones de seguimiento",
         "Lista priorizada de ANP con alerta y una recomendación de acción por "
         "cada una (patrullaje, vigilancia preventiva o revisión de causas).")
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
            caja(f"**{fila.ANP} ({fila.ANP_CODI})** - {msg}")

    _tit("Ranking de pérdida prevista",
         "ANP ordenadas por hectáreas que se prevé perder este mes. La marca "
         "naranja es el umbral de alerta de cada ANP; si la barra lo supera, hay "
         "alerta de pérdida.")
    ranking = ultimo.sort_values(["PREDICCION_HA", "ANP_CODI"],
                                 ascending=[False, True])
    nombres = ranking["ANP"] + " (" + ranking["ANP_CODI"] + ")"
    # Color por nivel de alerta para leer de un vistazo qué barra es urgente.
    color_barra = {D.AMBAS: "#9B263B", D.CRITICO: "#BE590F",
                   D.PERDIDA: "#246B98", D.SIN_ALERTA: "#6B8F7D"}
    colores = [color_barra.get(t, "#6B8F7D") for t in ranking["TIPO_ALERTA"]]
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=ranking["PREDICCION_HA"], y=nombres, orientation="h",
        name="Pérdida prevista", marker_color=colores,
        texttemplate="%{x:.1f} ha", textposition="outside", cliponaxis=False,
        customdata=ranking[["UMBRAL_ALERTA_HA", "EXCESO_HA"]].to_numpy(),
        hovertemplate="<b>%{y}</b><br>Pérdida prevista: %{x:.2f} ha<br>"
                      "Umbral: %{customdata[0]:.2f} ha<br>"
                      "Diferencia: %{customdata[1]:+.2f} ha<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=ranking["UMBRAL_ALERTA_HA"], y=nombres, mode="markers",
        name="Umbral de alerta",
        marker=dict(symbol="line-ns", size=16, line=dict(color="#1C2B24", width=2)),
        hovertemplate="%{y}<br>Umbral: %{x:.2f} ha<extra></extra>",
    ))
    maximo = ranking[["PREDICCION_HA", "UMBRAL_ALERTA_HA"]].max().max()
    _fig_limpia(fig, height=max(320, 28 * len(ranking) + 120))
    fig.update_xaxes(title="Hectáreas", range=[0, max(1, maximo * 1.2)],
                     showgrid=True, gridcolor="rgba(28,43,36,0.08)")
    fig.update_yaxes(categoryorder="array", categoryarray=nombres.tolist(),
                     autorange="reversed", automargin=True, showgrid=False)
    fig.update_layout(legend=dict(orientation="h", y=1.03, yanchor="bottom"),
                      margin=dict(t=60, b=40, r=20),
                      bargap=0.35)
    st.plotly_chart(fig, width="stretch")
    st.caption("Las barras se colorean por tipo de alerta: granate = ambas "
               "señales, naranja = riesgo crítico, azul = pérdida sobre el "
               "umbral, verde = sin alerta. La marca vertical es el umbral de "
               "cada ANP.")


# --------------------------------------------------------------------------- #
# 04 - INDICADORES                                                             #
# --------------------------------------------------------------------------- #
def vista_indicadores():
    _sub("Indicadores históricos (2019-2023)",
         "Exploración del histórico: evolución de la deforestación, actividades "
         "ilegales, variables ambientales y comparación entre ANP. Usa el filtro "
         "para acotar a una o varias ANP.")
    if maestro is None:
        st.warning("El dataset maestro no está disponible; esta sección lo requiere.")
        return

    codigos = st.multiselect(
        "Filtrar por ANP (vacío = todas)",
        options=sorted(maestro["ANP_CODI"].unique()),
        format_func=lambda c: f"{maestro.loc[maestro['ANP_CODI'].eq(c), 'ANP'].iloc[0]} ({c})",
        help="Elige una o varias ANP para filtrar todos los gráficos de esta "
             "sección. Si lo dejas vacío, se muestran todas juntas.",
    )
    datos = maestro if not codigos else maestro.loc[maestro["ANP_CODI"].isin(codigos)]

    t1, t2, t3, t4 = st.tabs([
        "Evolución de deforestación", "Actividades ilegales",
        "Variables ambientales", "Comparación entre ANP",
    ])

    with t1:
        _tit("Deforestación y número de eventos por mes",
             "Línea verde = hectáreas deforestadas por mes. Barras = número de "
             "eventos detectados (eje derecho). Ayuda a ver si pocos eventos "
             "grandes o muchos pequeños explican la pérdida.")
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
        _tit("Actividades ilegales por tipo",
             "Área apilada de hectáreas afectadas por cada actividad ilegal "
             "(agricultura, minería, tala, etc.) a lo largo del tiempo.")
        cols = list(D.ACTIVIDADES)
        serie = datos.groupby("FECHA")[cols].sum().reset_index()
        largo = serie.melt("FECHA", var_name="Actividad", value_name="Hectáreas")
        largo["Actividad"] = largo["Actividad"].map(D.ACTIVIDADES)
        fig = px.area(largo, x="FECHA", y="Hectáreas", color="Actividad",
                      labels={"FECHA": "Mes"})
        fig.update_layout(height=420, legend=dict(orientation="h", y=1.08))
        st.plotly_chart(fig, width="stretch")
        totales = datos[cols].sum().rename(index=D.ACTIVIDADES)
        st.caption("Totales del periodo filtrado (ha): " + " - ".join(
            f"{k}: {v:,.0f}" for k, v in totales.items()))

    with t3:
        amb = list(D.AMBIENTALES)
        serie = datos.groupby("FECHA")[amb].mean().reset_index()
        variable = st.selectbox("Variable ambiental", amb,
                                format_func=lambda c: D.AMBIENTALES[c],
                                help="Elige una variable del entorno (p. ej. "
                                     "precipitación o temperatura) para ver su "
                                     "promedio mensual en el periodo filtrado.")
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
            help="Elige el indicador con el que se ordena y compara a todas las "
                 "ANP (ranking horizontal).",
        )
        comp = (datos.groupby(["ANP_CODI", "ANP"])[variable].sum()
                .reset_index().sort_values(variable, ascending=True))
        fig = px.bar(comp, x=variable, y="ANP", orientation="h",
                     color=variable, color_continuous_scale="Greens")
        fig.update_layout(height=max(360, 22 * len(comp) + 120),
                          coloraxis_showscale=False)
        st.plotly_chart(fig, width="stretch")


# --------------------------------------------------------------------------- #
# 05 - CONFIANZA DEL MODELO                                                    #
# --------------------------------------------------------------------------- #
def vista_confianza():
    _sub("Confianza y desempeño de los modelos",
         "Qué tan fiables son las predicciones. Muestra las métricas oficiales de "
         "los dos modelos sobre la prueba de 2023 y, aparte, una verificación "
         "sobre los datos que estás viendo ahora.")
    st.info(
        "Las métricas de esta sección son la **evaluación oficial** del modelo "
        "sobre el conjunto de prueba de 2023 (año no visto al entrenar). **No "
        "cambian** si subes otro CSV. Más abajo, la matriz de confusión se "
        "calcula sobre los datos cargados en ese momento y se muestra por separado."
    )

    _tit("Frente 1 - Regresión (Random Forest) - pérdida de bosque",
         "Modelo que estima cuántas hectáreas se perderán. Se evalúa con el error "
         "de predicción (MAE, RMSE) y el R² (qué tanto explica la variabilidad). "
         "Valores de la evaluación oficial (prueba 2023).")
    f1m = (metricas or {}).get("F1_regresion", {})
    c1, c2, c3 = st.columns(3)
    c1.metric("MAE", f"{f1m.get('MAE', float('nan')):.2f} ha",
              help="Error Absoluto Medio: en promedio, la predicción se desvía "
                   "esta cantidad de hectáreas respecto a lo observado. Menor = mejor.")
    c2.metric("RMSE", f"{f1m.get('RMSE', float('nan')):.2f} ha",
              help="Raíz del Error Cuadrático Medio: similar al MAE pero penaliza "
                   "más los errores grandes. Menor = mejor.")
    c3.metric("R²", f"{f1m.get('R2', float('nan')):.2f}",
              help="Proporción de la variabilidad que el modelo logra explicar "
                   "(0 a 1). Más cerca de 1 = mejor ajuste.")

    _tit("Frente 2 - Clasificación (CatBoost) - nivel de riesgo",
         "Modelo que clasifica el riesgo en BAJO/MODERADO/ALTO/CRÍTICO. Valores de "
         "la evaluación oficial (prueba 2023); no cambian al subir otro CSV.")
    f2m = (metricas or {}).get("F2_clasificacion", {})
    c1, c2, c3 = st.columns(3)
    c1.metric("Accuracy", f"{f2m.get('Accuracy', float('nan')):.1%}",
              help="Porcentaje de clasificaciones correctas sobre el total. Puede "
                   "engañar cuando las clases están desbalanceadas.")
    c2.metric("Exactitud balanceada",
              f"{f2m.get('Balanced_Accuracy', float('nan')):.1%}",
              help="Promedio del acierto en cada clase por separado. Más justa que "
                   "el accuracy cuando hay clases raras (como BAJO, la minoritaria).")
    c3.metric("F1 macro", f"{f2m.get('F1_Macro', float('nan')):.1%}",
              help="Equilibrio entre precisión y recall promediado por clase. "
                   "Resume qué tan bien acierta en todas las clases por igual.")

    _tit("Matriz de confusión - sobre los datos cargados ahora",
         "Riesgo real vs. estimado calculado sobre los datos que estás viendo en "
         "este momento (NO es la evaluación oficial de arriba). Con los datos de "
         "ejemplo coincide con la prueba 2023; si subes otro CSV, reflejará ese "
         "archivo, por eso puede diferir de las métricas oficiales.")
    real = monitoreo["NIVEL_RIESGO"]
    estimado = monitoreo["RIESGO_ESTIMADO"]
    recall_critico = recall_score(real.eq("CRÍTICO"), estimado.eq("CRÍTICO"),
                                  zero_division=0)
    acc_vivo = float((real.values == estimado.values).mean())
    cc1, cc2 = st.columns(2)
    cc1.metric("Aciertos sobre estos datos", f"{acc_vivo:.1%}",
               help="Porcentaje de registros (ANP-mes) cuyo riesgo estimado "
                    "coincide con el real, en los datos cargados ahora.")
    cc2.metric("Recall de CRÍTICO (datos cargados)", f"{recall_critico:.1%}",
               help="De los casos CRÍTICO reales en los datos cargados, qué "
                    "porcentaje detectó el modelo.")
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
    fig.update_layout(title="Matriz de confusión - sobre los datos cargados",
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
            "(BAJO/MODERADO/ALTO/CRÍTICO). SMOTENC equilibra las clases poco "
            "frecuentes, en especial **BAJO** (la minoritaria, ~5.6%).\n"
            "- La validación es **temporal**: se entrena con 2019-2022 y se "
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
# 06 - DATOS Y CARGA                                                           #
# --------------------------------------------------------------------------- #
def vista_datos():
    _sub("Datos y carga",
         "De dónde vienen los datos que estás viendo y cómo subir tu propio CSV "
         "de monitoreo. Muestra la fuente activa, las validaciones y una vista "
         "previa.")
    st.markdown(
        "Sube un CSV de monitoreo desde la **barra lateral**. El archivo se "
        "valida automáticamente antes de usarse."
    )
    if archivo_subido is not None:
        fuente = f"archivo subido: {archivo_subido.name}"
    elif fuente_monitoreo == "api":
        fuente = "API - PostgreSQL en Railway (en vivo)"
    else:
        fuente = "datos_dashboard.csv (ejemplo local)"
    st.info(f"Fuente activa: **{fuente}** - {len(monitoreo)} registros - "
            f"{monitoreo['ANP_CODI'].nunique()} ANP.")

    # --- Plantilla / modelo de archivo a subir ------------------------------
    _tit("Modelo de archivo a subir (plantilla)",
         "Descarga esta plantilla y llénala con tus datos para asegurarte de que "
         "subes la información con las columnas correctas. Son las únicas columnas "
         "obligatorias; el umbral, el exceso y las alertas se calculan solos.")
    descripcion_cols = {
        "ANP_CODI": "Código del ANP (texto). Ej.: BP01",
        "ANP": "Nombre del ANP. Ej.: RÍO NIEVA",
        "MES_EVALUADO": "Mes evaluado en formato AAAA-MM. Ej.: 2024-01",
        "PERDIDA_OBSERVADA_HA": "Hectáreas de pérdida observada (número)",
        "PREDICCION_HA": "Hectáreas de pérdida prevista por el modelo (número)",
        "RIESGO_ESTIMADO": "Riesgo del modelo: BAJO / MODERADO / ALTO / CRÍTICO",
        "NIVEL_RIESGO": "Riesgo observado/real: BAJO / MODERADO / ALTO / CRÍTICO",
    }
    orden_cols = list(descripcion_cols)
    st.dataframe(
        pd.DataFrame({"Columna": orden_cols,
                      "Obligatoria": ["Sí"] * len(orden_cols),
                      "Descripción": [descripcion_cols[c] for c in orden_cols]}),
        hide_index=True, width="stretch",
    )
    ejemplo = (monitoreo.sort_values(["ANP_CODI", "MES_EVALUADO"])
               .loc[:, orden_cols].head(2).copy())
    ejemplo["MES_EVALUADO"] = pd.to_datetime(
        ejemplo["MES_EVALUADO"]).dt.strftime("%Y-%m")
    plantilla_csv = ejemplo.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        "Descargar plantilla CSV (con 2 filas de ejemplo)",
        data=plantilla_csv, file_name="plantilla_monitoreo.csv",
        mime="text/csv",
        help="Modelo de columnas recomendado. Reemplaza las filas de ejemplo por "
             "tus datos y súbelo desde la barra lateral.",
    )

    _tit("Umbral de alerta recalculado en vivo",
         "El umbral de cada ANP se recalcula desde el histórico cada vez que "
         "cargas datos; no es un número fijo del archivo. Así, si subes un CSV "
         "o cambias la ventana, el umbral y las alertas se ajustan de verdad.")
    if umbral_recalculado and umbrales_vigentes is not None:
        anp_mon = set(monitoreo["ANP_CODI"])
        uv = umbrales_vigentes[umbrales_vigentes["ANP_CODI"].isin(anp_mon)]
        poco = int((~uv["CONFIABLE"]).sum())
        st.markdown(
            "- Regla: **percentil 75** de la pérdida mensual histórica, "
            "calculado por ANP y por temporada (seca / lluviosa).\n"
            f"- Histórico usado: **{_opcion_ventana}** (previo al período evaluado).\n"
            "- A partir del umbral se recalculan el exceso y los tipos de alerta."
        )
        if poco:
            st.warning(
                f"{poco} combinación(es) ANP-temporada tienen menos de "
                f"{U.MINIMO_MESES} meses de histórico: el umbral se calcula "
                "igual, pero queda marcado como poco confiable."
            )
            tabla = uv.loc[~uv["CONFIABLE"],
                           ["ANP_CODI", "TEMPORADA", "UMBRAL_ALERTA_HA", "N_HIST"]]
            st.dataframe(tabla.round(2), hide_index=True, width="stretch")
        else:
            st.caption(
                f"Todas las ANP del monitoreo tienen histórico suficiente "
                f"(>= {U.MINIMO_MESES} meses); los umbrales son confiables."
            )
    else:
        st.info("Umbral tomado del archivo subido (no hubo histórico para "
                "recalcularlo).")

    _tit("Validaciones que aplica el sistema",
         "Chequeos automáticos que corre el dashboard sobre cualquier CSV antes "
         "de usarlo, para evitar datos mal formados.")
    st.markdown(
        "- Columnas obligatorias presentes.\n"
        "- Fechas y valores numéricos con formato correcto.\n"
        "- Sin filas vacías ni duplicados (ANP + mes).\n"
        "- Niveles de riesgo y tipos de alerta dentro del catálogo."
    )

    _tit("Vista previa",
         "Primeras 20 filas de la fuente activa, para confirmar que los datos se "
         "cargaron como esperabas.")
    st.dataframe(monitoreo.head(20), hide_index=True, width="stretch")

    # Historial de cargas dentro de la sesión actual.
    if "historial_cargas" not in st.session_state:
        st.session_state["historial_cargas"] = []
    if archivo_subido is not None:
        registro = (archivo_subido.name, len(monitoreo))
        if registro not in st.session_state["historial_cargas"]:
            st.session_state["historial_cargas"].append(registro)

    _tit("Historial de cargas (sesión actual)",
         "Archivos que subiste durante esta visita. Se borra al cerrar; el "
         "guardado permanente requiere la base de datos.")
    if st.session_state["historial_cargas"]:
        hist = pd.DataFrame(st.session_state["historial_cargas"],
                            columns=["Archivo", "Registros"])
        st.dataframe(hist, hide_index=True, width="stretch")
    else:
        st.caption("Aún no has subido archivos en esta sesión.")
    st.caption(
        "Los datos que ves provienen **en vivo** de la API (PostgreSQL en "
        "Railway). El historial de archivos subidos es por sesión; su guardado "
        "permanente requeriría escribir de vuelta en la base, que hoy el "
        "dashboard solo lee."
    )


# --------------------------------------------------------------------------- #
# 07 - REPORTES                                                               #
# --------------------------------------------------------------------------- #
def vista_reportes():
    _sub("Reportes y exportación",
         "Descarga la información en CSV: el detalle mensual de una ANP, un "
         "resumen de todas, o las predicciones completas de los modelos.")

    _tit("Informe por ANP",
         "Tabla mes a mes de la ANP elegida (pérdida observada/prevista, umbral, "
         "riesgo y alerta) con botón para descargarla en CSV.")
    codigo = st.selectbox("ANP", nombres_anp.index.tolist(),
                          format_func=lambda c: f"{nombres_anp[c]} ({c})",
                          key="anp_reporte",
                          help="Elige la ANP cuyo informe mensual quieres ver y "
                               "descargar.")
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
        help="Descarga la tabla de arriba como CSV (separador estándar, codificación "
             "UTF-8 compatible con Excel).",
    )

    _tit("Resumen general",
         "Una fila por ANP con totales: meses cubiertos, pérdida prevista "
         "acumulada, meses con alerta y meses en riesgo crítico.")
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
        help="Descarga el cuadro resumen de todas las ANP como CSV.",
    )

    _tit("Exportar predicciones de los modelos finales",
         "Archivos crudos con todas las predicciones de cada modelo, tal como "
         "salieron del entrenamiento, para análisis externo.")
    c1, c2 = st.columns(2)
    try:
        with c1:
            st.download_button(
                "Predicciones Frente 1 (Random Forest)",
                data=RUTA_PRED_F1.read_bytes(),
                file_name="predicciones_frente1.csv", mime="text/csv",
                help="Hectáreas de pérdida previstas por el modelo de regresión, "
                     "por ANP y mes.")
        with c2:
            st.download_button(
                "Predicciones Frente 2 (CatBoost)",
                data=RUTA_PRED_F2.read_bytes(),
                file_name="predicciones_frente2.csv", mime="text/csv",
                help="Nivel de riesgo estimado por el modelo de clasificación, "
                     "por ANP y mes.")
    except OSError:
        st.caption("Archivos de predicciones no disponibles en esta ruta.")


# --------------------------------------------------------------------------- #
# 08 - AYUDA Y DETALLE TÉCNICO                                                 #
# --------------------------------------------------------------------------- #
def vista_ayuda():
    _sub("Ayuda y detalle técnico",
         "Guía de uso, glosario de términos, arquitectura del proyecto y las "
         "versiones de los modelos. Abre cada panel para leer el detalle.")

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
            "7. **Reportes:** descarga informes y predicciones.\n"
            "8. **Ayuda:** esta guía, glosario y detalle técnico.\n"
            "9. **Estado del sistema:** verifica en vivo que la API, la base de "
            "datos y los datos estén correctos."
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
            "- **Datos:** dataset mensual de 31 ANP (2019-2023) con "
            "deforestación, actividades ilegales y variables ambientales.\n"
            "- **Modelos:** `models/final/` (Random Forest y CatBoost + "
            "preprocesadores).\n"
            "- **Dashboard:** Streamlit + Plotly; consume los datos **en vivo** "
            "desde la API, con respaldo en el CSV local si la API no responde.\n"
            "- **API y base de datos:** FastAPI + PostgreSQL en Railway, "
            "desplegadas y **conectadas** (dashboard → API → base de datos)."
        )

    with st.expander("Versiones de los modelos", expanded=True):
        if metricas is not None:
            f1m = metricas.get("F1_regresion", {})
            f2m = metricas.get("F2_clasificacion", {})
            tabla = pd.DataFrame([
                {"Frente": "F1 - Regresión", "Modelo": f1m.get("modelo", "Random Forest"),
                 "Métrica principal": f"MAE {f1m.get('MAE', float('nan')):.2f} ha - "
                                      f"R² {f1m.get('R2', float('nan')):.2f}"},
                {"Frente": "F2 - Clasificación", "Modelo": f2m.get("modelo", "CatBoost"),
                 "Métrica principal": f"Accuracy {f2m.get('Accuracy', float('nan')):.1%} - "
                                      f"F1 macro {f2m.get('F1_Macro', float('nan')):.1%}"},
            ])
            st.dataframe(tabla, hide_index=True, width="stretch")
        else:
            st.caption("metricas_finales.json no disponible.")


# --------------------------------------------------------------------------- #
# 09 - ESTADO DEL SISTEMA                                                       #
# --------------------------------------------------------------------------- #
def vista_estado():
    _sub("Estado del sistema",
         "Verificación en vivo de la infraestructura: conexión con la API y la "
         "base de datos, inventario de tablas, integridad de los datos y modelos. "
         "Si algo sale en rojo, indica dónde revisar.")

    total = {"n": 0, "ok": 0}

    def chk(ok, titulo, detalle, tip=None):
        total["n"] += 1
        total["ok"] += 1 if ok else 0
        _check(ok, titulo, detalle, tip)

    # 1) Conectividad en tiempo real -----------------------------------------
    _tit("Conectividad",
         "Comprobación en tiempo real de la API (FastAPI) y la base de datos "
         "(PostgreSQL) en Railway.")
    api_ok = False
    if API_URL:
        try:
            t0 = time.perf_counter()
            with urllib.request.urlopen(f"{API_URL}/", timeout=12) as r:
                salud = json.loads(r.read().decode("utf-8"))
            latencia = (time.perf_counter() - t0) * 1000
            api_ok = salud.get("estado") == "activo"
            db_ok = "Conectada" in salud.get("base_de_datos", "")
            chk(api_ok, "API respondiendo",
                f"{salud.get('servicio', 'API')} - {latencia:.0f} ms",
                "La API FastAPI respondió correctamente a la petición de estado.")
            chk(db_ok, "Base de datos conectada",
                salud.get("base_de_datos", ""),
                "La API ejecutó SELECT 1 contra PostgreSQL con éxito.")
        except Exception as e:
            chk(False, "API respondiendo",
                f"sin respuesta ({type(e).__name__})",
                "No se pudo contactar la API; el dashboard usa el CSV de respaldo.")
    else:
        st.info("API_URL no configurada: el dashboard corre con datos locales (CSV).")

    etiqueta = {"api": "API en vivo (PostgreSQL en Railway)",
                "csv": "CSV local de respaldo",
                "subido": "archivo subido por el usuario"}[fuente_monitoreo]
    chk(fuente_monitoreo in ("api", "subido"),
        "Fuente de datos del dashboard", etiqueta,
        "De dónde está leyendo el dashboard ahora mismo.")

    # 2) Inventario de la base de datos --------------------------------------
    _tit("Inventario de la base de datos",
         "Número de filas por tabla y vista, consultado en vivo a la API. Verifica "
         "que la base tenga los datos esperados y sea coherente entre tablas.")
    if api_ok:
        try:
            with urllib.request.urlopen(f"{API_URL}/api/estado", timeout=12) as r:
                est = json.loads(r.read().decode("utf-8"))
            c = est.get("conteos", {})
            st.dataframe(
                pd.DataFrame([{"Tabla / vista": k, "Filas": v} for k, v in c.items()]),
                hide_index=True, width="stretch",
            )
            pred_ok = (c.get("predicciones_frente1") == c.get("predicciones_frente2")
                       == c.get("monitoreo_dashboard")
                       == c.get("vista_alertas_dashboard"))
            chk(pred_ok, "Predicciones coherentes",
                f"F1, F2, monitoreo y vista coinciden en "
                f"{c.get('predicciones_frente1')} filas",
                "Las dos predicciones, la tabla de monitoreo y la vista deben "
                "tener el mismo número de registros (ANP × mes).")
            chk(c.get("datos_historicos") == c.get("maestro_ml"),
                "Histórico coherente",
                f"datos_historicos y maestro_ml: {c.get('maestro_ml')} filas",
                "El histórico modelado y el maestro deben cubrir las mismas filas.")
            chk(c.get("anp", 0) >= 1, "Catálogo de ANP",
                f"{c.get('anp')} áreas registradas",
                "La tabla anp está poblada.")
        except Exception as e:
            st.warning(f"No se pudo obtener el inventario: {e}")
    else:
        st.info("Inventario no disponible sin conexión a la API.")

    # 3) Integridad del monitoreo en uso -------------------------------------
    _tit("Integridad de los datos de monitoreo",
         "Chequeos sobre los datos que el dashboard está usando en este momento.")
    n_anp = monitoreo["ANP_CODI"].nunique()
    n_meses = monitoreo["MES_EVALUADO"].nunique()
    n_reg = len(monitoreo)
    chk(n_reg == n_anp * n_meses, "Rejilla completa ANP × mes",
        f"{n_anp} ANP × {n_meses} meses = {n_anp * n_meses}; registros: {n_reg}",
        "Debe existir un registro por cada ANP y cada mes evaluado.")
    cols_clave = ["PERDIDA_OBSERVADA_HA", "PREDICCION_HA", "UMBRAL_ALERTA_HA",
                  "EXCESO_HA", "RIESGO_ESTIMADO", "NIVEL_RIESGO", "TIPO_ALERTA"]
    chk(not monitoreo[cols_clave].isna().any().any(),
        "Sin valores faltantes", "columnas clave completas",
        "Ninguna columna crítica tiene celdas vacías.")
    chk(monitoreo["RIESGO_ESTIMADO"].isin(D.ORDEN_RIESGO).all()
        and monitoreo["NIVEL_RIESGO"].isin(D.ORDEN_RIESGO).all(),
        "Niveles de riesgo válidos", "todos en BAJO/MODERADO/ALTO/CRÍTICO",
        "Los niveles de riesgo respetan el catálogo.")
    chk(monitoreo["TIPO_ALERTA"].isin(D.TIPOS_ALERTA + [D.SIN_ALERTA]).all(),
        "Tipos de alerta válidos", "dentro del catálogo",
        "Todos los tipos de alerta son reconocidos.")
    chk(umbral_recalculado,
        "Umbral recalculado en vivo",
        f"p75 por ANP y temporada - histórico: {_opcion_ventana}"
        if umbral_recalculado else "se usó el umbral del archivo (sin histórico)",
        "El umbral se recalcula desde el histórico con src/calcular_umbrales.py; "
        "no es un valor fijo del CSV.")
    if umbrales_vigentes is not None:
        _anp_mon = set(monitoreo["ANP_CODI"])
        _uv = umbrales_vigentes[umbrales_vigentes["ANP_CODI"].isin(_anp_mon)]
        _poco = int((~_uv["CONFIABLE"]).sum())
        chk(_poco == 0, "Umbrales con histórico suficiente",
            f"{len(_uv) - _poco}/{len(_uv)} combinaciones ANP-temporada con "
            f">= {U.MINIMO_MESES} meses",
            "Cada umbral debe apoyarse en un mínimo de meses de histórico para "
            "considerarse confiable.")

    # 4) Modelos --------------------------------------------------------------
    _tit("Modelos entrenados",
         "Verifica que las métricas finales de los modelos estén disponibles.")
    if metricas is not None:
        f1m = metricas.get("F1_regresion", {})
        f2m = metricas.get("F2_clasificacion", {})
        chk(True, "Métricas de modelos cargadas", "metricas_finales.json",
            "El archivo con el desempeño final de los modelos se leyó bien.")
        chk(True, f"Frente 1 - {f1m.get('modelo', 'Random Forest')}",
            f"MAE {f1m.get('MAE', float('nan')):.2f} ha - "
            f"R² {f1m.get('R2', float('nan')):.2f}",
            "Modelo de regresión de pérdida de bosque.")
        chk(True, f"Frente 2 - {f2m.get('modelo', 'CatBoost')}",
            f"Accuracy {f2m.get('Accuracy', float('nan')):.1%} - "
            f"F1 macro {f2m.get('F1_Macro', float('nan')):.1%}",
            "Modelo de clasificación de nivel de riesgo.")
    else:
        chk(False, "Métricas de modelos", "metricas_finales.json no disponible",
            "No se encontró el archivo de métricas.")

    # 5) Coordenadas ----------------------------------------------------------
    _tit("Coordenadas geográficas",
         "Verifica que las coordenadas de las ANP estén cargadas y dentro del "
         "territorio peruano.")
    if coords is not None:
        dentro = (coords["lat"].between(-19, 1).all()
                  and coords["lon"].between(-82, -68).all())
        chk(True, "Coordenadas cargadas",
            f"{len(coords)} ANP georreferenciadas",
            "El archivo coordenadas_anp.csv se leyó correctamente.")
        chk(dentro, "Dentro del territorio peruano",
            "todas dentro del recuadro de Perú (lat −19...1, lon −82...−68)",
            "Ninguna coordenada cae fuera del Perú.")
    else:
        chk(False, "Coordenadas", "coordenadas_anp.csv no disponible",
            "No se encontró el archivo de coordenadas.")

    # Resumen global (al final) ----------------------------------------------
    todo = total["ok"] == total["n"]
    cfondo = "#173D32" if todo else "#9B263B"
    titulo_estado = "Sistema operativo" if todo else "Requiere revisión"
    st.markdown(
        f'<div style="background:{cfondo};color:#FFFFFF;border-radius:14px;'
        'padding:1.2rem 1.5rem;margin-top:1.2rem;">'
        '<div style="font-size:0.8rem;color:#D4E9DF;letter-spacing:0.05em;">'
        'RESUMEN DE LA VERIFICACIÓN</div>'
        f'<div style="font-size:1.7rem;font-weight:700;margin:0.1rem 0;">'
        f'{titulo_estado}</div>'
        f'<div style="font-size:0.95rem;color:#D4E9DF;">'
        f'{total["ok"]} de {total["n"]} verificaciones correctas, en tiempo real.'
        '</div></div>',
        unsafe_allow_html=True,
    )
    st.caption("Esta sección consulta la infraestructura en tiempo real cada vez "
               "que la abres o la recargas.")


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
    SECCIONES[8]: vista_estado,
}
VISTAS[seccion]()
