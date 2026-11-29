import pandas as pd

from dashboard.services.api_client import (
    obtener_alertas,
    obtener_predicciones_frente1
)
# ============================================================
# PROCESAMIENTO DE DATOS DEL DASHBOARD
# ============================================================

def obtener_resumen_general():
    """
    Prepara los datos del último periodo monitoreado
    y el pronóstico F1 del siguiente mes.
    """

    # 1. Consultar alertas históricas de F1 y F2
    alertas = obtener_alertas()

    if not alertas:
        return None

    df_alertas = pd.DataFrame(alertas)

    # 2. Identificar el último periodo evaluado
    df_alertas["fecha_evaluada"] = pd.to_datetime(
        df_alertas["fecha_evaluada"]
    )

    ultimo_periodo = df_alertas["fecha_evaluada"].max()

    # 3. Filtrar los registros del último periodo
    df_ultimo = df_alertas[
        df_alertas["fecha_evaluada"] == ultimo_periodo
    ].copy()

    # 4. Determinar el mes objetivo del pronóstico F1
    fecha_objetivo = (
        ultimo_periodo + pd.DateOffset(months=1)
    ).replace(day=1)

    fecha_objetivo_str = fecha_objetivo.strftime("%Y-%m-%d")

    # 5. Consultar las predicciones F1 para el siguiente mes
    predicciones_f1 = obtener_predicciones_frente1(
        mes=fecha_objetivo_str
    )

    if not predicciones_f1:
        return None

    df_f1 = pd.DataFrame(predicciones_f1)

    return {
        "fecha_evaluada": ultimo_periodo,
        "fecha_objetivo": fecha_objetivo,
        "alertas": df_ultimo,
        "predicciones_f1": df_f1
    }
