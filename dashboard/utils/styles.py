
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

        </style>
        """,
        unsafe_allow_html=True
    )
