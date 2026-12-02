
import streamlit as st


COLORS = {
    "primary": "#173D32",
    "secondary": "#347653",
    "accent": "#6A9B78",
    "background": "#F5F7F4",
    "surface": "#FFFFFF",
    "border": "#E3E9E3",
    "text": "#25372E",
    "text_secondary": "#718078",
    "success": "#347653",
    "warning": "#D99A36",
    "danger": "#C94E49",
}


def apply_global_styles():

    st.markdown(
        f"""
        <style>

        /* ==================================
           CONTENIDO PRINCIPAL
        ================================== */

        .stApp {{
            background-color: {COLORS["background"]};
            color: {COLORS["text"]};
        }}

        .block-container {{
            padding-top: 2rem;
            padding-bottom: 3rem;
            max-width: 1500px;
        }}

        h1, h2, h3 {{
            color: {COLORS["primary"]};
            font-weight: 650;
        }}

        .subtitle {{
            color: {COLORS["text_secondary"]};
            font-size: 0.95rem;
            margin-top: -10px;
        }}


        /* ==================================
           SIDEBAR - FONDO
        ================================== */

        [data-testid="stSidebar"] {{
            background-color: #173D32 !important;
        }}

        [data-testid="stSidebar"] > div {{
            background-color: #173D32 !important;
        }}


        /* ==================================
           SIDEBAR - TEXTOS
        ================================== */

        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3 {{
            color: #FFFFFF !important;
        }}

        [data-testid="stSidebar"] p,
        [data-testid="stSidebar"] span,
        [data-testid="stSidebar"] label {{
            color: #E1ECE4 !important;
        }}

        [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {{
            color: #A9C8B4 !important;
            font-size: 0.72rem;
            letter-spacing: 0.8px;
        }}


        /* ==================================
           SIDEBAR - NAVEGACIÓN
        ================================== */

        [data-testid="stSidebar"] [data-testid="stPageLink"] a {{
            color: #E1ECE4 !important;
            border-radius: 8px;
        }}

        [data-testid="stSidebar"] [data-testid="stPageLink"] a:hover {{
            background-color: #285442 !important;
            color: #FFFFFF !important;
        }}

        [data-testid="stSidebar"] [data-testid="stPageLink"] svg {{
            fill: #A9D4B3 !important;
            color: #A9D4B3 !important;
        }}

        [data-testid="stSidebar"] [data-testid="stPageLink"] span {{
            color: #E1ECE4 !important;
        }}


        /* ==================================
           SIDEBAR - SEPARADORES
        ================================== */

        [data-testid="stSidebar"] hr {{
            border-color: #416052 !important;
        }}


        /* ==================================
           TARJETAS Y MÉTRICAS
        ================================== */

        [data-testid="stMetric"] {{
            background-color: #FFFFFF;
            border: 1px solid #E3E9E3;
            border-radius: 12px;
            padding: 18px;
        }}


        /* ==================================
           BOTONES
        ================================== */

        .stButton > button {{
            background-color: #347653;
            color: #FFFFFF;
            border: none;
            border-radius: 8px;
            font-weight: 600;
        }}

        .stButton > button:hover {{
            background-color: #173D32;
            color: #FFFFFF;
        }}


        /* ==================================
           SEPARADORES
        ================================== */

        hr {{
            border-color: #E3E9E3;
        }}


        /* ==================================
           NAVEGACION (mas fluida)
        ================================== */

        [data-testid="stSidebar"] [data-testid="stPageLink"] a {{
            padding: 9px 12px;
            margin: 2px 0;
            transition: background-color 0.15s ease, padding-left 0.15s ease;
        }}

        [data-testid="stSidebar"] [data-testid="stPageLink"] a:hover {{
            padding-left: 16px;
        }}


        /* ==================================
           SEGURIDAD DE LAYOUT (todo encaja)
        ================================== */

        /* tablas e imagenes nunca desbordan */
        [data-testid="stDataFrame"], [data-testid="stTable"] {{
            overflow-x: auto;
        }}
        img {{ max-width: 100%; height: auto; }}

        /* plotly siempre al ancho del contenedor */
        .js-plotly-plot, .stPlotlyChart {{ width: 100% !important; }}


        /* ==================================
           RESPONSIVE - TABLET
        ================================== */

        @media (max-width: 992px) {{
            .block-container {{
                padding-left: 1.2rem;
                padding-right: 1.2rem;
                padding-top: 1.4rem;
            }}
        }}


        /* ==================================
           RESPONSIVE - MOVIL
        ================================== */

        @media (max-width: 640px) {{
            .block-container {{
                padding-left: 0.9rem;
                padding-right: 0.9rem;
                padding-top: 0.8rem;
                padding-bottom: 1.5rem;
            }}

            h1 {{ font-size: 1.6rem !important; line-height: 1.22; }}
            h2 {{ font-size: 1.3rem !important; }}
            h3 {{ font-size: 1.08rem !important; }}
            .subtitle {{ font-size: 0.85rem; }}

            /* columnas y tarjetas se apilan a ancho completo */
            [data-testid="stHorizontalBlock"] {{
                flex-wrap: wrap;
                gap: 0.6rem;
            }}
            [data-testid="column"] {{
                min-width: 100% !important;
                flex: 1 1 100% !important;
            }}

            [data-testid="stMetric"] {{ padding: 13px; }}

            /* sidebar abierto deja ver algo del contenido para cerrarlo */
            [data-testid="stSidebar"] {{ min-width: 86vw !important; }}
        }}

        </style>
        """,
        unsafe_allow_html=True
    )
