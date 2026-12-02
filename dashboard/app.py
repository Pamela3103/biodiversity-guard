import base64
import streamlit as st
from pathlib import Path

from utils.styles import apply_global_styles


# ============================================================
# CONFIGURACIÓN GENERAL
# ============================================================

st.set_page_config(
    page_title="Biodiversity Guard",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded"
)

apply_global_styles()


# ============================================================
# RUTAS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
LOGO_PATH = BASE_DIR / "assets" / "logo.png"


# ============================================================
# DEFINICIÓN DE PÁGINAS
# ============================================================

pages = [
    st.Page(
        "pages/01_Inicio.py",
        title="Inicio",
        icon=":material/home:",
        default=True
    ),
    st.Page(
        "pages/02_Mapa_Monitoreo.py",
        title="Mapa y monitoreo",
        icon=":material/map:"
    ),
    st.Page(
        "pages/03_Que_Hacer.py",
        title="¿Qué hacer?",
        icon=":material/crisis_alert:"
    ),
    st.Page(
        "pages/04_Indicadores.py",
        title="Indicadores",
        icon=":material/monitoring:"
    ),
    st.Page(
        "pages/05_Confianza_Modelo.py",
        title="Confianza del modelo",
        icon=":material/psychology:"
    ),
    st.Page(
        "pages/06_Datos_Carga.py",
        title="Datos y carga",
        icon=":material/database:"
    ),
    st.Page(
        "pages/07_Reportes.py",
        title="Reportes",
        icon=":material/description:"
    ),
    st.Page(
        "pages/08_Ayuda.py",
        title="Ayuda y detalle técnico",
        icon=":material/help:"
    )
]


# ============================================================
# NAVEGACIÓN
# ============================================================

navigation = st.navigation(
    pages,
    position="hidden"
)


# ============================================================
# SIDEBAR
# ============================================================


with st.sidebar:

    # LOGO
    # Logo centrado en todo el ancho del sidebar
    if LOGO_PATH.exists():

        with open(LOGO_PATH, "rb") as logo_file:
            logo_base64 = base64.b64encode(
                logo_file.read()
            ).decode()

        st.markdown(
            f"""
            <div style="
                display:flex;
                justify-content:center;
                align-items:center;
                width:100%;
                margin-bottom:8px;
            ">
                <img
                    src="data:image/png;base64,{logo_base64}"
                    style="
                        width:85px;
                        height:auto;
                        display:block;
                    "
                >
            </div>
            """,
            unsafe_allow_html=True
        )

    # IDENTIDAD
    st.markdown(
        '<div style="text-align:center; color:#FFFFFF; '
        'font-size:19px; font-weight:750; letter-spacing:1px;">'
        'BIODIVERSITY</div>',
        unsafe_allow_html=True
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

    st.markdown(
        '<div style="text-align:center; color:#A9D4B3; '
        'font-size:19px; font-weight:750; letter-spacing:1px;">'
        'GUARD</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div style="text-align:center; color:#B9CEC0; '
        'font-size:8px; letter-spacing:0.8px; margin-top:7px;">'
        'MONITOREO AMBIENTAL INTELIGENTE</div>',
        unsafe_allow_html=True
    )

    st.markdown("<br>", unsafe_allow_html=True)

    st.divider()

    # NAVEGACIÓN
    st.caption("NAVEGACIÓN PRINCIPAL")

    for page in pages:
        st.page_link(page)

    st.divider()

    # PIE
    st.caption("BIODIVERSITY GUARD · V1.0")



# ============================================================
# EJECUTAR PÁGINA ACTIVA
# ============================================================

navigation.run()
