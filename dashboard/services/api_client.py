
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


def obtener_alertas(
    anp_codi=None,
    nivel_riesgo=None,
    ultimo_periodo=False
):
    params = {
        "ultimo_periodo": ultimo_periodo
    }

    if anp_codi:
        params["anp_codi"] = anp_codi

    if nivel_riesgo:
        params["nivel_riesgo"] = nivel_riesgo

    return consultar_api("/api/dashboard/alertas", params)


def verificar_api():

    return consultar_api("/")

def obtener_anp():
    return consultar_api("/api/anp")


def obtener_umbrales_activos():
    """
    Obtiene los umbrales P75 de la configuración activa.
    Devuelve los 240 umbrales asociados a las ANP y meses.
    """
    return consultar_api(
        "/api/umbrales/configuracion-activa"
    )

def obtener_evaluaciones():
    return consultar_api("/api/evaluaciones")
def cargar_archivo_csv(archivo, modo_prueba=True, es_prueba=True):
    url = f"{API_URL}/api/datos/cargar"

    try:
        response = requests.post(
            url,
            files={"archivo": (archivo.name, archivo.getvalue(), "text/csv")},
            params={
                "modo_prueba": modo_prueba,
                "es_prueba": es_prueba
            },
            timeout=120
        )
        response.raise_for_status()
        return response.json()

    except requests.exceptions.HTTPError:
        try:
            detalle = response.json().get("detail", response.text)
        except ValueError:
            detalle = response.text

        st.error(f"Error al procesar el CSV: {detalle}")

    except requests.exceptions.ConnectionError:
        st.error("No se pudo conectar con la API.")

    except requests.exceptions.Timeout:
        st.error("La operación tardó demasiado en responder.")

    except requests.exceptions.RequestException as e:
        st.error(f"Error de comunicación: {e}")

    return None


def ejecutar_modelos(fecha, carga_id):
    url = f"{API_URL}/api/predicciones/ejecutar"

    try:
        response = requests.post(
            url,
            json={
                "fecha": str(fecha),
                "carga_id": str(carga_id)
            },
            timeout=180
        )
        response.raise_for_status()
        return response.json()

    except requests.exceptions.HTTPError:
        try:
            detalle = response.json().get("detail", response.text)
        except ValueError:
            detalle = response.text

        st.error(f"Error al ejecutar los modelos: {detalle}")

    except requests.exceptions.RequestException as e:
        st.error(f"No se pudieron ejecutar los modelos: {e}")

    return None

def obtener_cargas():
    """
    Obtiene el historial de cargas registradas en Supabase.
    """
    return consultar_api("/api/datos/cargas")