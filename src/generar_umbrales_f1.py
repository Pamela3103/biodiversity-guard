
"""
Generación de umbrales P75 para el Frente 1 de Biodiversity Guard.

Metodología:
- Histórico de referencia: 2019-2022.
- Agrupación: ANP y mes calendario.
- Variable: AREA_DEFO_TOTAL.
- Percentil: 75.
- Resultado esperado: 20 ANP x 12 meses = 240 umbrales.
"""

from pathlib import Path

import pandas as pd


# ============================================================
# 1. CONFIGURACIÓN DE RUTAS
# ============================================================

ROOT_DIR = Path(__file__).resolve().parents[1]

RUTA_HISTORICO = (
    ROOT_DIR / "data" / "raw" / "Master_Dataset_ANP_Final_ML.csv"
)

RUTA_PREDICCIONES = (
    ROOT_DIR / "data" / "predictions" / "predicciones_frente1.csv"
)

RUTA_SALIDA = (
    ROOT_DIR / "data" / "processed" / "umbrales_f1_p75.csv"
)


# ============================================================
# 2. PARÁMETROS
# ============================================================

ANIO_INICIO = 2019
ANIO_FIN = 2022

PERCENTIL = 0.75
COLUMNA_VALOR = "AREA_DEFO_TOTAL"

MESES_ESPERADOS = set(range(1, 13))


# ============================================================
# 3. CARGA DE DATOS
# ============================================================

def cargar_datos():

    print("\n[1/4] Cargando archivos...")

    historico = pd.read_csv(
        RUTA_HISTORICO,
        dtype={"anp_codi": str}
    )

    predicciones = pd.read_csv(
        RUTA_PREDICCIONES,
        dtype={"anp_codi": str}
    )

    historico["FECHA"] = pd.to_datetime(
        historico["FECHA"],
        errors="raise"
    )

    predicciones["fecha_objetivo"] = pd.to_datetime(
        predicciones["fecha_objetivo"],
        errors="raise"
    )

    return historico, predicciones


# ============================================================
# 4. VALIDACIÓN Y CÁLCULO DE UMBRALES
# ============================================================

def calcular_umbrales(historico, predicciones):

    print("\n[2/4] Validando información histórica...")

    # Las ANP consideradas serán las mismas que utiliza F1.
    anp_f1 = sorted(predicciones["anp_codi"].unique())

    datos = historico[
        historico["anp_codi"].isin(anp_f1)
        & historico["FECHA"].dt.year.between(
            ANIO_INICIO, ANIO_FIN
        )
    ].copy()

    # Comprobar duplicados.
    if datos.duplicated(["anp_codi", "FECHA"]).any():
        raise ValueError(
            "Existen registros duplicados en el histórico."
        )

    # Comprobar valores faltantes.
    if datos[COLUMNA_VALOR].isna().any():
        raise ValueError(
            f"Existen valores faltantes en {COLUMNA_VALOR}."
        )

    # Cada ANP debe tener 48 observaciones.
    conteo = datos.groupby("anp_codi").size()

    incompletas = conteo[conteo != 48]

    if not incompletas.empty or len(conteo) != len(anp_f1):
        raise ValueError(
            "El histórico no contiene exactamente "
            "48 observaciones para cada ANP de F1."
        )

    print(f"ANP consideradas: {len(anp_f1)}")
    print(f"Observaciones históricas: {len(datos)}")

    # Obtener mes calendario.
    datos["MES"] = datos["FECHA"].dt.month

    print("\n[3/4] Calculando percentil 75...")

    # Un umbral por ANP y mes calendario.
    umbrales = (
        datos.groupby(["anp_codi", "MES"])[COLUMNA_VALOR]
        .agg(
            UMBRAL_P75_HA=lambda x: x.quantile(PERCENTIL),
            N_OBSERVACIONES="count"
        )
        .reset_index()
    )

    # Incorporar información metodológica.
    umbrales["PERCENTIL"] = 75
    umbrales["ANIO_INICIO"] = ANIO_INICIO
    umbrales["ANIO_FIN"] = ANIO_FIN
    umbrales["METODO"] = "P75 por ANP y mes calendario"

    # Validar que existan 12 meses por ANP.
    meses_por_anp = (
        umbrales.groupby("anp_codi")["MES"]
        .apply(set)
    )

    for anp, meses in meses_por_anp.items():
        if meses != MESES_ESPERADOS:
            raise ValueError(
                f"La ANP {anp} no tiene los 12 meses."
            )

    if len(umbrales) != len(anp_f1) * 12:
        raise ValueError(
            "La cantidad de umbrales generados no es correcta."
        )

    return umbrales.sort_values(
        ["anp_codi", "MES"]
    ).reset_index(drop=True)


# ============================================================
# 5. GUARDAR RESULTADOS
# ============================================================

def guardar_umbrales(umbrales):

    print("\n[4/4] Guardando resultados...")

    RUTA_SALIDA.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    umbrales.to_csv(
        RUTA_SALIDA,
        index=False,
        encoding="utf-8-sig"
    )

    print(f"\nArchivo generado: {RUTA_SALIDA}")

    print("\nResumen de resultados:")
    print(f"Total de umbrales: {len(umbrales)}")
    print(f"ANP: {umbrales['anp_codi'].nunique()}")
    print(f"Meses: {umbrales['MES'].nunique()}")

    print("\nPrimeros registros:")
    print(umbrales.head(12).to_string(index=False))


# ============================================================
# 6. EJECUCIÓN PRINCIPAL
# ============================================================

def main():

    historico, predicciones = cargar_datos()

    umbrales = calcular_umbrales(
        historico,
        predicciones
    )

    guardar_umbrales(umbrales)

    print("\nProceso finalizado correctamente.")


if __name__ == "__main__":
    main()
