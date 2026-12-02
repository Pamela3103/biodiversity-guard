import pandas as pd
from pathlib import Path

from services.api_client import (
    obtener_alertas,
    obtener_historico,
    obtener_predicciones_frente1,
    obtener_predicciones_frente2,
    obtener_umbrales_activos
)
# ============================================================
# ANP CONSIDERADAS POR LOS MODELOS
# ============================================================

ANP_MODELO = [
    "BP01", "BP02", "BP04",
    "PN01", "PN02", "PN04", "PN05", "PN10",
    "RC01", "RC02", "RC05", "RC06", "RC07", "RC08", "RC10",
    "RN01", "RN02", "RN03",
    "SN01", "SN03"
]


# ============================================================
# RESUMEN GENERAL
# ============================================================
def obtener_resumen_general():
    """
    Prepara la información del último periodo con datos históricos
    y el pronóstico F1 del siguiente mes.

    F2: clasificación de riesgo del periodo evaluado.
    F1: hectáreas pronosticadas para el mes siguiente.
    """

    # ========================================================
    # 1. IDENTIFICAR EL ÚLTIMO MES CON DATOS HISTÓRICOS
    # ========================================================

    historico = obtener_historico()

    if not historico:
        return None

    df_historico = pd.DataFrame(historico)

    # Validar columnas necesarias
    if not all(
        columna in df_historico.columns
        for columna in ["anp_codi", "fecha"]
    ):
        return None

    # Considerar únicamente las 20 ANP utilizadas por los modelos
    df_historico = df_historico[
        df_historico["anp_codi"].isin(ANP_MODELO)
    ].copy()

    # Convertir fechas
    df_historico["fecha"] = pd.to_datetime(
        df_historico["fecha"],
        errors="coerce"
    )

    df_historico = df_historico.dropna(subset=["fecha"])

    if df_historico.empty:
        return None

    # Normalizar las fechas al primer día de cada mes
    df_historico["fecha"] = (
        df_historico["fecha"].dt.to_period("M").dt.to_timestamp()
    )

    # Obtener el último mes con datos históricos
    ultimo_periodo = df_historico["fecha"].max()

    # ========================================================
    # 2. OBTENER LAS ALERTAS Y PREDICCIONES
    # ========================================================

    alertas = obtener_alertas(ultimo_periodo=False)

    if not alertas:
        return None

    df_alertas = pd.DataFrame(alertas)
    print("\n===== DEBUG RESUMEN GENERAL =====")

    print("COLUMNAS ALERTAS:")
    print(df_alertas.columns.tolist())

    print("\nÚLTIMOS REGISTROS:")
    print(df_alertas.tail(10).to_string())

    print("\nMESES EVALUADOS:")
    print(df_alertas["fecha_evaluada"].value_counts())

    print("=================================")

    # ========================================================
    # 3. VALIDAR LAS COLUMNAS NECESARIAS
    # ========================================================

    columnas_requeridas = [
        "anp_codi",
        "fecha_evaluada",
        "fecha_objetivo",
        "hectareas_estimadas",
        "nivel_riesgo_estimado",
        "umbral_p75_ha",
        "supera_umbral_p75",
        "prioridad_operativa"
    ]

    if not all(
        columna in df_alertas.columns
        for columna in columnas_requeridas
    ):
        return None

    # ========================================================
    # 4. PREPARAR Y LIMPIAR LAS FECHAS
    # ========================================================

    df_alertas["fecha_evaluada"] = pd.to_datetime(
        df_alertas["fecha_evaluada"],
        errors="coerce"
    )

    df_alertas["fecha_objetivo"] = pd.to_datetime(
        df_alertas["fecha_objetivo"],
        errors="coerce"
    )

    # Normalizar las fechas al primer día de cada mes
    df_alertas["fecha_evaluada"] = (
        df_alertas["fecha_evaluada"]
        .dt.to_period("M")
        .dt.to_timestamp()
    )

    df_alertas["fecha_objetivo"] = (
        df_alertas["fecha_objetivo"]
        .dt.to_period("M")
        .dt.to_timestamp()
    )

    # ========================================================
    # 5. CONSERVAR SOLO EL ÚLTIMO MES HISTÓRICO
    # ========================================================

    df_alertas = df_alertas[
        (df_alertas["fecha_evaluada"] == ultimo_periodo)
        & (df_alertas["anp_codi"].isin(ANP_MODELO))
    ].copy()

    if df_alertas.empty:
        return None

    # ========================================================
    # 6. CONVERTIR LOS VALORES NUMÉRICOS
    # ========================================================

    df_alertas["hectareas_estimadas"] = pd.to_numeric(
        df_alertas["hectareas_estimadas"],
        errors="coerce"
    )

    df_alertas["umbral_p75_ha"] = pd.to_numeric(
        df_alertas["umbral_p75_ha"],
        errors="coerce"
    )

    # Eliminar registros con fechas inválidas
    df_alertas = df_alertas.dropna(
        subset=["fecha_evaluada", "fecha_objetivo"]
    )

    if df_alertas.empty:
        return None

    # ========================================================
    # 7. IDENTIFICAR EL MES PRONOSTICADO POR F1
    # ========================================================

    fecha_objetivo = df_alertas["fecha_objetivo"].max()

    # ========================================================
    # 8. VALIDAR QUE EXISTAN 20 ANP ÚNICAS
    # ========================================================

    if df_alertas["anp_codi"].nunique() != 20:
        return None

    # ========================================================
    # 9. VALIDAR LA RELACIÓN TEMPORAL F2 → F1
    # ========================================================

    fecha_esperada = (
        ultimo_periodo + pd.DateOffset(months=1)
    )

    if fecha_objetivo != fecha_esperada:
        return None

    # ========================================================
    # 10. PREPARAR LAS ALERTAS F2
    # ========================================================

    df_ultimo = df_alertas.copy()

    # ========================================================
    # 11. PREPARAR LAS PREDICCIONES F1
    # ========================================================

    df_f1 = df_ultimo[
        [
            "anp_codi",
            "anp_nombre",
            "fecha_objetivo",
            "hectareas_estimadas",
            "umbral_p75_ha",
            "supera_umbral_p75"
        ]
    ].copy()

    # ========================================================
    # 12. RETORNAR LA INFORMACIÓN DEL DASHBOARD
    # ========================================================

    return {
        "fecha_evaluada": ultimo_periodo,
        "fecha_objetivo": fecha_objetivo,
        "alertas": df_ultimo,
        "predicciones_f1": df_f1
    }

def obtener_coordenadas_anp():
    """
    Lee las coordenadas geográficas de las ANP
    y filtra únicamente las 20 utilizadas por los modelos.
    """

    ruta_csv = (
        Path(__file__).resolve().parents[2]
        / "database"
        / "coordenadas_anp.csv"
    )

    if not ruta_csv.exists():
        raise FileNotFoundError(
            f"No se encontró el archivo de coordenadas: {ruta_csv}"
        )

    df = pd.read_csv(ruta_csv)

    columnas_requeridas = [
        "anp_codi",
        "lat",
        "lon",
        "fuente",
        "confianza"
    ]

    if not all(columna in df.columns for columna in columnas_requeridas):
        raise ValueError(
            "El CSV de coordenadas no contiene todas las columnas requeridas."
        )

    # Filtrar las 20 ANP utilizadas por los modelos
    df = df[
        df["anp_codi"].isin(ANP_MODELO)
    ].copy()

    # Convertir coordenadas a valores numéricos
    df["lat"] = pd.to_numeric(df["lat"], errors="coerce")
    df["lon"] = pd.to_numeric(df["lon"], errors="coerce")

    # Eliminar registros sin coordenadas válidas
    df = df.dropna(subset=["lat", "lon"])

    # Validar rangos geográficos
    df = df[
        df["lat"].between(-90, 90)
        & df["lon"].between(-180, 180)
    ].copy()

    # Evitar registros duplicados
    df = df.drop_duplicates(subset=["anp_codi"])

    return df.reset_index(drop=True)


def obtener_datos_mapa():
    """
    Combina las coordenadas geográficas de las ANP
    con las alertas del último periodo monitoreado.
    """

    coordenadas = obtener_coordenadas_anp()
    resumen = obtener_resumen_general()

    if resumen is None:
        return None

    alertas = resumen["alertas"].copy()

    # Combinar mediante el código de ANP
    df_mapa = coordenadas.merge(
        alertas,
        on="anp_codi",
        how="inner"
    )

    # Verificar que las 20 ANP tengan información
    if df_mapa["anp_codi"].nunique() != 20:
        print(
            "Advertencia: no todas las ANP tienen "
            "coordenadas y alertas disponibles."
        )

    return df_mapa



# ============================================================
# MONITOREO HISTÓRICO Y PREDICCIONES POR ANP
# ============================================================


def obtener_monitoreo_anp(
    anp_codi,
    fecha_desde=None,
    fecha_hasta=None
):
    """
    Recupera el histórico y las predicciones F1 y F2
    de una ANP específica.

    Cada conjunto utiliza su propia fecha:
    - Histórico: fecha
    - F1: fecha_objetivo
    - F2: fecha_observacion

    Además, incorpora los umbrales P75 de la configuración
    activa, relacionados por ANP y mes.
    """

    # ========================================================
    # 1. CONSULTAR LOS CONJUNTOS DE DATOS
    # ========================================================

    historico = obtener_historico(anp_codi=anp_codi)

    predicciones_f1 = obtener_predicciones_frente1(
        anp_codi=anp_codi
    )

    predicciones_f2 = obtener_predicciones_frente2(
        anp_codi=anp_codi
    )

    # Consultar configuración activa de umbrales
    configuracion_umbrales = obtener_umbrales_activos()

    # ========================================================
    # 2. VALIDAR RESPUESTAS
    # ========================================================

    if (
        historico is None
        or predicciones_f1 is None
        or predicciones_f2 is None
    ):
        return None

    df_historico = pd.DataFrame(historico)
    df_f1 = pd.DataFrame(predicciones_f1)
    df_f2 = pd.DataFrame(predicciones_f2)
    print("\n===== VALIDACIÓN DE PREDICCIONES =====")

    print("F1:")
    print(
        df_f1.groupby("fecha_objetivo").size()
    )

    print("\nF2:")
    print(
        df_f2.groupby("fecha_observacion").size()
    )

    print("======================================")

    # ========================================================
    # 3. VALIDAR COLUMNAS TEMPORALES
    # ========================================================

    columnas_fecha = {
        "historico": (df_historico, "fecha"),
        "predicciones_f1": (df_f1, "fecha_objetivo"),
        "predicciones_f2": (df_f2, "fecha_observacion")
    }

    for nombre, (df, columna) in columnas_fecha.items():

        if not df.empty and columna not in df.columns:

            raise ValueError(
                f"La respuesta de {nombre} no contiene "
                f"la columna {columna}."
            )

    # ========================================================
    # 4. CONVERTIR FECHAS
    # ========================================================

    if not df_historico.empty:

        df_historico["fecha"] = pd.to_datetime(
            df_historico["fecha"],
            errors="coerce"
        )

    if not df_f1.empty:

        df_f1["fecha_objetivo"] = pd.to_datetime(
            df_f1["fecha_objetivo"],
            errors="coerce"
        )

    if not df_f2.empty:

        df_f2["fecha_observacion"] = pd.to_datetime(
            df_f2["fecha_observacion"],
            errors="coerce"
        )

    # ========================================================
    # 5. FILTRAR POR CÓDIGO DE ANP
    # ========================================================

    for df in [df_historico, df_f1, df_f2]:

        if not df.empty and "anp_codi" in df.columns:

            df.drop(
                df[
                    df["anp_codi"].astype(str).str.strip()
                    != str(anp_codi).strip()
                ].index,
                inplace=True
            )

    # ========================================================
    # 5.1. CONSERVAR LA ÚLTIMA EJECUCIÓN POR MES
    # ========================================================

    def seleccionar_ultima_ejecucion(df, columna_periodo):

        if df.empty:
            return df

        columnas_requeridas = [
            "anp_codi",
            columna_periodo,
            "fecha_ejecucion"
        ]

        if not all(
            columna in df.columns
            for columna in columnas_requeridas
        ):
            raise ValueError(
                "No se puede seleccionar la última ejecución. "
                f"Faltan columnas: {columnas_requeridas}"
            )

        df = df.copy()

        # Convertir fecha de ejecución
        df["fecha_ejecucion"] = pd.to_datetime(
            df["fecha_ejecucion"],
            errors="coerce",
            utc=True
        )

        # Eliminar registros sin fechas válidas
        df = df.dropna(
            subset=[columna_periodo, "fecha_ejecucion"]
        )

        # Desempatar ejecuciones con el ID, si está disponible
        if "id" in df.columns:

            df["_id_orden"] = pd.to_numeric(
                df["id"],
                errors="coerce"
            )

            columnas_orden = [
                "fecha_ejecucion",
                "_id_orden"
            ]

        else:
            columnas_orden = ["fecha_ejecucion"]

        # Ordenar desde la ejecución más antigua
        df = df.sort_values(columnas_orden)

        # Conservar la última ejecución de cada mes
        df = df.drop_duplicates(
            subset=["anp_codi", columna_periodo],
            keep="last"
        )

        # Retirar columna auxiliar
        df.drop(
            columns=["_id_orden"],
            inplace=True,
            errors="ignore"
        )

        return df

    # F1: última ejecución para cada mes pronosticado
    df_f1 = seleccionar_ultima_ejecucion(
        df_f1,
        "fecha_objetivo"
    )

    # F2: última ejecución para cada mes evaluado
    df_f2 = seleccionar_ultima_ejecucion(
        df_f2,
        "fecha_observacion"
    )

    # ========================================================
    # 6. INCORPORAR UMBRALES P75
    # ========================================================

    # Inicializar la columna para que siempre exista.
    # Si no se consigue consultar el umbral, quedará como NaN.

    if not df_f1.empty:

        df_f1["umbral_p75_ha"] = float("nan")

    if (
        not df_f1.empty
        and configuracion_umbrales is not None
        and isinstance(configuracion_umbrales, dict)
    ):

        registros_umbrales = configuracion_umbrales.get(
            "umbrales", []
        )

        if registros_umbrales:

            df_umbrales = pd.DataFrame(registros_umbrales)

            columnas_umbrales = [
                "anp_codi",
                "mes",
                "umbral_p75_ha"
            ]

            if all(
                columna in df_umbrales.columns
                for columna in columnas_umbrales
            ):

                # Normalizar código del ANP
                df_umbrales["anp_codi"] = (
                    df_umbrales["anp_codi"]
                    .astype(str)
                    .str.strip()
                )

                # Normalizar mes
                df_umbrales["mes"] = pd.to_numeric(
                    df_umbrales["mes"],
                    errors="coerce"
                )

                # Normalizar umbral
                df_umbrales["umbral_p75_ha"] = pd.to_numeric(
                    df_umbrales["umbral_p75_ha"],
                    errors="coerce"
                )

                # Conservar únicamente el ANP seleccionado
                df_umbrales = df_umbrales[
                    df_umbrales["anp_codi"]
                    == str(anp_codi).strip()
                ].copy()

                # Eliminar registros inválidos
                df_umbrales = df_umbrales.dropna(
                    subset=["mes", "umbral_p75_ha"]
                )

                # Evitar duplicados en la relación ANP-mes
                df_umbrales = df_umbrales.drop_duplicates(
                    subset=["anp_codi", "mes"]
                )

                if not df_umbrales.empty:

                    # Obtener el mes de cada pronóstico F1
                    df_f1["mes"] = (
                        df_f1["fecha_objetivo"].dt.month
                    )

                    # Relacionar predicciones y umbrales
                    # mediante el código del ANP y el mes.
                    df_f1 = df_f1.drop(
                        columns=["umbral_p75_ha"],
                        errors="ignore"
                    ).merge(
                        df_umbrales[
                            [
                                "anp_codi",
                                "mes",
                                "umbral_p75_ha"
                            ]
                        ],
                        on=["anp_codi", "mes"],
                        how="left",
                        validate="many_to_one"
                    )

                    # Retirar columna auxiliar
                    df_f1.drop(
                        columns=["mes"],
                        inplace=True,
                        errors="ignore"
                    )

    # ========================================================
    # 7. APLICAR RANGO DE FECHAS
    # ========================================================

    if fecha_desde is not None:

        fecha_desde = pd.Timestamp(fecha_desde)

        if not df_historico.empty:

            df_historico = df_historico[
                df_historico["fecha"] >= fecha_desde
            ]

        if not df_f1.empty:

            df_f1 = df_f1[
                df_f1["fecha_objetivo"] >= fecha_desde
            ]

        if not df_f2.empty:

            df_f2 = df_f2[
                df_f2["fecha_observacion"] >= fecha_desde
            ]

    if fecha_hasta is not None:

        fecha_hasta = pd.Timestamp(fecha_hasta)

        if not df_historico.empty:

            df_historico = df_historico[
                df_historico["fecha"] <= fecha_hasta
            ]

        if not df_f1.empty:

            df_f1 = df_f1[
                df_f1["fecha_objetivo"] <= fecha_hasta
            ]

        if not df_f2.empty:

            df_f2 = df_f2[
                df_f2["fecha_observacion"] <= fecha_hasta
            ]

    # ========================================================
    # 8. ELIMINAR FECHAS INVÁLIDAS Y ORDENAR
    # ========================================================

    if not df_historico.empty:

        df_historico = (
            df_historico
            .dropna(subset=["fecha"])
            .sort_values("fecha")
        )

    if not df_f1.empty:

        df_f1 = (
            df_f1
            .dropna(subset=["fecha_objetivo"])
            .sort_values("fecha_objetivo")
        )

    if not df_f2.empty:

        df_f2 = (
            df_f2
            .dropna(subset=["fecha_observacion"])
            .sort_values("fecha_observacion")
        )

    # ========================================================
    # 9. RETORNAR RESULTADOS
    # ========================================================

    return {
        "historico": df_historico.reset_index(drop=True),
        "predicciones_f1": df_f1.reset_index(drop=True),
        "predicciones_f2": df_f2.reset_index(drop=True)
    }



# ============================================================
# INDICADORES HISTÓRICOS
# ============================================================

def obtener_datos_historicos_indicadores(
    anps=None,
    fecha_desde=None,
    fecha_hasta=None
):
    """
    Obtiene y prepara los registros históricos de las
    20 ANP utilizadas por los modelos.

    Permite filtrar por ANP y rango de fechas.
    """

    historico = obtener_historico()

    if not historico:
        return None

    df = pd.DataFrame(historico)

    columnas_requeridas = [
        "fecha",
        "anp_codi",
        "area_defo_total",
        "num_eventos",
        "agricultura_ha",
        "infraestructura_ha",
        "mineria_ilegal_ha",
        "tala_ilegal_ha",
        "temp_media",
        "hr_media",
        "precipitacion_mensual"
    ]

    if not all(
        columna in df.columns
        for columna in columnas_requeridas
    ):
        return None

    # Filtrar las 20 ANP del modelo
    df = df[
        df["anp_codi"].isin(ANP_MODELO)
    ].copy()

    # Filtrar ANP seleccionadas
    if anps:
        df = df[
            df["anp_codi"].isin(anps)
        ].copy()

    # Convertir fechas
    df["fecha"] = pd.to_datetime(
        df["fecha"],
        errors="coerce"
    )

    # Convertir variables numéricas
    columnas_numericas = [
        "area_defo_total",
        "num_eventos",
        "agricultura_ha",
        "infraestructura_ha",
        "mineria_ilegal_ha",
        "tala_ilegal_ha",
        "temp_media",
        "hr_media",
        "precipitacion_mensual"
    ]

    for columna in columnas_numericas:
        df[columna] = pd.to_numeric(
            df[columna],
            errors="coerce"
        )

    df = df.dropna(
        subset=["fecha"]
    )

    # Aplicar rango de fechas
    if fecha_desde is not None:
        df = df[
            df["fecha"] >= pd.Timestamp(fecha_desde)
        ]

    if fecha_hasta is not None:
        df = df[
            df["fecha"] < (
                pd.Timestamp(fecha_hasta)
                + pd.Timedelta(days=1)
            )
        ]

    # Ordenar registros
    df = df.sort_values(
        ["fecha", "anp_codi"]
    ).reset_index(drop=True)

    if df.empty:
        return None

    return df


# ============================================================
# EVOLUCIÓN MENSUAL DE DEFORESTACIÓN
# ============================================================

def obtener_serie_historica(
    anps=None,
    fecha_desde=None,
    fecha_hasta=None
):
    """
    Agrupa mensualmente la deforestación y los eventos
    registrados en las ANP seleccionadas.
    """

    df = obtener_datos_historicos_indicadores(
        anps=anps,
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta
    )

    if df is None:
        return None

    df_mensual = (
        df.groupby(
            pd.Grouper(
                key="fecha",
                freq="MS"
            )
        )
        .agg(
            Hectareas=("area_defo_total", "sum"),
            Eventos=("num_eventos", "sum")
        )
        .reset_index()
    )

    df_mensual.rename(
        columns={"fecha": "Mes"},
        inplace=True
    )

    return df_mensual
