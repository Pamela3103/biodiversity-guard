"""Regenera dashboard/datos_dashboard.csv con las predicciones de los MODELOS
FINALES, conservando lo que ya es real y estaba validado:

- El umbral de alerta por ANP (UMBRAL_ALERTA_HA, ORIGEN_UMBRAL, N_HIST), que se
  calculó del histórico de cada ANP.
- La pérdida observada real (PERDIDA_OBSERVADA_HA) y el nivel de riesgo real
  (NIVEL_RIESGO) del conjunto de prueba 2023.

Solo se reemplazan las SALIDAS del modelo y las banderas que dependen de ellas:

- PREDICCION_HA  <- Frente 1 (Random Forest final, data/predictions/predicciones_frente1.csv)
- RIESGO_ESTIMADO <- Frente 2 (CatBoost final, data/predictions/predicciones_frente2.csv)
- EXCESO_HA = PREDICCION_HA - UMBRAL_ALERTA_HA
- ALERTA_DEFORESTACION = PREDICCION_HA > UMBRAL_ALERTA_HA
- PERDIDA_OBSERVADA_SUPERA_UMBRAL = PERDIDA_OBSERVADA_HA > UMBRAL_ALERTA_HA
- ALERTA_RIESGO_CRITICO = RIESGO_ESTIMADO == "CRÍTICO"
- TIPO_ALERTA = combinación de las dos alertas

Las reglas anteriores se verificaron contra el CSV original (coincidencia 100%).
No se inventa ningún valor: todo sale del histórico real o de los modelos finales.
"""
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
RUTA_DASH = REPO / "dashboard" / "datos_dashboard.csv"
RUTA_F1 = REPO / "data" / "predictions" / "predicciones_frente1.csv"
RUTA_F2 = REPO / "data" / "predictions" / "predicciones_frente2.csv"

CRITICO = "CRÍTICO"


def _mes(serie):
    return pd.to_datetime(serie).dt.strftime("%Y-%m")


def main():
    dash = pd.read_csv(RUTA_DASH, encoding="utf-8-sig", dtype={"ANP_CODI": str})
    columnas_originales = list(dash.columns)

    f1 = pd.read_csv(RUTA_F1, dtype={"anp_codi": str})
    f2 = pd.read_csv(RUTA_F2, dtype={"anp_codi": str})

    dash["_m"] = _mes(dash["MES_EVALUADO"])
    f1 = f1.assign(_m=_mes(f1["fecha_objetivo"]))
    f2 = f2.assign(_m=_mes(f2["fecha_observacion"]))

    pred_f1 = f1.set_index(["anp_codi", "_m"])["hectareas_estimadas"]
    pred_f2 = f2.set_index(["anp_codi", "_m"])["nivel_riesgo_estimado"]

    claves = pd.MultiIndex.from_arrays([dash["ANP_CODI"], dash["_m"]])
    nueva_pred = pred_f1.reindex(claves).to_numpy()
    nuevo_riesgo = pred_f2.reindex(claves).to_numpy()

    faltan_f1 = pd.isna(nueva_pred).sum()
    faltan_f2 = pd.isna(nuevo_riesgo).sum()
    if faltan_f1 or faltan_f2:
        raise ValueError(
            f"Faltan predicciones finales para algunas filas "
            f"(F1: {faltan_f1}, F2: {faltan_f2}). No se regenera para no inventar."
        )

    # Reemplazar salidas del modelo.
    dash["PREDICCION_HA"] = pd.to_numeric(nueva_pred).round(8)
    dash["RIESGO_ESTIMADO"] = nuevo_riesgo

    umbral = pd.to_numeric(dash["UMBRAL_ALERTA_HA"])
    observada = pd.to_numeric(dash["PERDIDA_OBSERVADA_HA"])

    # Recalcular banderas derivadas con las mismas reglas del CSV original.
    dash["EXCESO_HA"] = (dash["PREDICCION_HA"] - umbral).round(8)
    dash["ALERTA_DEFORESTACION"] = dash["PREDICCION_HA"] > umbral
    dash["PERDIDA_OBSERVADA_SUPERA_UMBRAL"] = observada > umbral
    dash["ALERTA_RIESGO_CRITICO"] = dash["RIESGO_ESTIMADO"].eq(CRITICO)

    def tipo(fila):
        defo = fila["ALERTA_DEFORESTACION"]
        crit = fila["ALERTA_RIESGO_CRITICO"]
        if defo and crit:
            return "Ambas alertas"
        if crit:
            return "Riesgo crítico estimado"
        if defo:
            return "Pérdida prevista sobre el umbral"
        return "Sin alerta"

    dash["TIPO_ALERTA"] = dash.apply(tipo, axis=1)

    dash = dash[columnas_originales]
    dash.to_csv(RUTA_DASH, index=False, encoding="utf-8-sig")

    resumen = dash["TIPO_ALERTA"].value_counts()
    print(f"Regenerado {RUTA_DASH.relative_to(REPO)} con modelos finales.")
    print(f"Filas: {len(dash)} | ANP: {dash['ANP_CODI'].nunique()}")
    print("Distribución de alertas:")
    for k, v in resumen.items():
        print(f"  {k:34} {v}")


if __name__ == "__main__":
    main()
