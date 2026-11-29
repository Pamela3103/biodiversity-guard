
import os
import requests
import streamlit as st


# ============================================================
# CONFIGURACIÓN
# ============================================================

API_URL = os.getenv(
    "API_URL",
    "http://127.0.0.1:8000"
).rstrip("/")


# ============================================================
# CLIENTE HTTP
# ============================================================

def consultar_api(endpoint: str, params: dict = None):
    """
    Realiza una solicitud GET a la API de Biodiversity Guard.
    """

    url = f"{API_URL}{endpoint}"

    try:
        response = requests.get(
            url,
            params=params,
            timeout=30
        )

        response.raise_for_status()

        return response.json()

    except requests.exceptions.ConnectionError:
        st.error(
            "No se pudo conectar con la API de Biodiversity Guard."
        )

    except requests.exceptions.Timeout:
        st.error(
            "La API tardó demasiado en responder."
        )

    except requests.exceptions.HTTPError as e:
        st.error(
            f"Error HTTP al consultar la API: {e}"
        )

    except requests.exceptions.RequestException as e:
        st.error(
            f"Error de comunicación con la API: {e}"
        )

    return None


# ============================================================
# FUNCIONES DE CONSULTA
# ============================================================

def obtener_historico(anp_codi=None, anio=None):

    params = {}

    if anp_codi:
        params["anp_codi"] = anp_codi

    if anio:
        params["anio"] = anio

    return consultar_api(
        "/api/historico",
        params
    )


def obtener_predicciones_frente1(
    anp_codi=None,
    mes=None
):

    params = {}

    if anp_codi:
        params["anp_codi"] = anp_codi

    if mes:
        params["mes"] = mes

    return consultar_api(
        "/api/predicciones/frente1",
        params
    )


def obtener_predicciones_frente2(
    anp_codi=None,
    nivel_riesgo=None
):

    params = {}

    if anp_codi:
        params["anp_codi"] = anp_codi

    if nivel_riesgo:
        params["nivel_riesgo"] = nivel_riesgo

    return consultar_api(
        "/api/predicciones/frente2",
        params
    )


def obtener_alertas(anp_codi=None, nivel_riesgo=None):

    params = {}

    if anp_codi:
        params["anp_codi"] = anp_codi

    if nivel_riesgo:
        params["nivel_riesgo"] = nivel_riesgo

    return consultar_api(
        "/api/dashboard/alertas",
        params
    )


def verificar_api():

    return consultar_api("/")

def obtener_anp():
    return consultar_api("/api/anp")
