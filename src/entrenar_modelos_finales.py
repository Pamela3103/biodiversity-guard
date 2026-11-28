"""Reproduce fielmente el pipeline final de Pamela (notebook 02) desde data/raw.
Guarda modelos finales, preprocesadores, metricas y predicciones en el repo.
"""
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import joblib

from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OrdinalEncoder, OneHotEncoder
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import (
    mean_absolute_error, mean_squared_error, r2_score,
    accuracy_score, balanced_accuracy_score, f1_score, classification_report,
)
from imblearn.over_sampling import SMOTENC
from catboost import CatBoostClassifier

RANDOM_STATE = 42
REPO = Path(__file__).resolve().parents[1]
RUTA_DATASET = REPO / "data/raw/Master_Dataset_ANP_Final_ML.csv"
RUTA_MODELOS = REPO / "models/final"
RUTA_PRED = REPO / "data/predictions"
RUTA_MODELOS.mkdir(parents=True, exist_ok=True)

# --- Carga ---
datos = pd.read_csv(RUTA_DATASET)
datos["FECHA"] = pd.to_datetime(datos["FECHA"])
datos = datos.sort_values(["FECHA", "anp_codi"]).reset_index(drop=True)

# --- Panel de ANP con 60 meses completos ---
anp_completas = datos.groupby("anp_codi")["FECHA"].nunique()
anp_completas = anp_completas[anp_completas == 60].index
datos_panel = datos[datos["anp_codi"].isin(anp_completas)].copy()
datos_panel = datos_panel.sort_values(["anp_codi", "FECHA"]).reset_index(drop=True)

# --- ILEGAL_HA ---
datos_panel["ILEGAL_HA"] = datos_panel[["MINERIA ILEGAL_HA", "TALA ILEGAL_HA"]].sum(axis=1, min_count=2)
datos_panel = datos_panel.rename(columns={"anp_codi": "ANP_CODI"})

# --- Variables historicas ---
df = datos_panel.sort_values(["ANP_CODI", "FECHA"]).reset_index(drop=True).copy()
df["_MES_ABSOLUTO"] = df["FECHA"].dt.year * 12 + df["FECHA"].dt.month
grupo = df.groupby("ANP_CODI", sort=False)

mes_anterior = grupo["_MES_ABSOLUTO"].shift(1)
area_anterior = grupo["AREA_DEFO_TOTAL"].shift(1)
anterior_consecutivo = (df["_MES_ABSOLUTO"] - mes_anterior).eq(1)
df["AREA_MES_ANTERIOR"] = area_anterior.where(anterior_consecutivo)

mes_dos_antes = grupo["_MES_ABSOLUTO"].shift(2)
area_dos_antes = grupo["AREA_DEFO_TOTAL"].shift(2)
tres = anterior_consecutivo & (df["_MES_ABSOLUTO"] - mes_dos_antes).eq(2)
df["AREA_PROM_3M"] = ((df["AREA_DEFO_TOTAL"] + area_anterior + area_dos_antes) / 3).where(tres)

mes_actual = df["FECHA"].dt.month
mes_siguiente = (mes_actual % 12) + 1
df["SECA_MES_ACTUAL"] = mes_actual.between(5, 10).astype(int)
df["SECA_MES_SIGUIENTE"] = mes_siguiente.between(5, 10).astype(int)

mes_obs_sig = grupo["_MES_ABSOLUTO"].shift(-1)
area_sig = grupo["AREA_DEFO_TOTAL"].shift(-1)
siguiente_consecutivo = (mes_obs_sig - df["_MES_ABSOLUTO"]).eq(1)
df["AREA_DEFO_MES_SIGUIENTE"] = area_sig.where(siguiente_consecutivo)
df["FECHA_OBJETIVO_F1"] = (df["FECHA"].dt.to_period("M") + 1).dt.to_timestamp()

panel = df.copy()
datos_f1 = panel.dropna(subset=["AREA_MES_ANTERIOR", "AREA_PROM_3M", "AREA_DEFO_MES_SIGUIENTE"]).copy()
datos_f2 = panel.dropna(subset=["AREA_MES_ANTERIOR", "NIVEL_RIESGO"]).copy()

# --- Split temporal ---
corte = pd.Timestamp("2023-01-01")
f1_dev = datos_f1[datos_f1["FECHA_OBJETIVO_F1"] < corte].copy()
f1_test = datos_f1[datos_f1["FECHA_OBJETIVO_F1"] >= corte].copy()
f2_dev = datos_f2[datos_f2["FECHA"] < corte].copy()
f2_test = datos_f2[datos_f2["FECHA"] >= corte].copy()

predictoras_f1 = ["AREA_DEFO_TOTAL", "AREA_MES_ANTERIOR", "AREA_PROM_3M", "ILEGAL_HA", "NUM_EVENTOS",
                  "TEMP_MEDIA", "HR_MEDIA", "PRECIPITACION_MENSUAL", "SECA_MES_ACTUAL", "SECA_MES_SIGUIENTE",
                  "DISTANCIA_VIAS_ACCESO_KM", "POBLACION_CERCANA", "COBERTURA_BOSQUE_HA", "CATEGORIA"]
objetivo_f1 = "AREA_DEFO_MES_SIGUIENTE"
predictoras_f2 = ["AREA_MES_ANTERIOR", "ILEGAL_HA", "NUM_EVENTOS", "TEMP_MEDIA", "HR_MEDIA",
                  "PRECIPITACION_MENSUAL", "SECA_MES_ACTUAL", "POBLACION_CERCANA", "COBERTURA_BOSQUE_HA", "CATEGORIA"]
objetivo_f2 = "NIVEL_RIESGO"

X_f1_train, y_f1_train = f1_dev[predictoras_f1].copy(), f1_dev[objetivo_f1].copy()
X_f1_test, y_f1_test = f1_test[predictoras_f1].copy(), f1_test[objetivo_f1].copy()
X_f2_train, y_f2_train = f2_dev[predictoras_f2].copy(), f2_dev[objetivo_f2].copy()
X_f2_test, y_f2_test = f2_test[predictoras_f2].copy(), f2_test[objetivo_f2].copy()

# --- Preprocesadores ---
categoricas_f1 = ["CATEGORIA"]
numericas_f1 = [c for c in predictoras_f1 if c not in categoricas_f1]
preprocesador_f1 = ColumnTransformer([
    ("num", SimpleImputer(strategy="median"), numericas_f1),
    ("cat", Pipeline([("imputador", SimpleImputer(strategy="most_frequent")),
                      ("codificador", OneHotEncoder(handle_unknown="ignore"))]), categoricas_f1),
], remainder="drop")
X_f1_train_p = preprocesador_f1.fit_transform(X_f1_train)
X_f1_test_p = preprocesador_f1.transform(X_f1_test)

categoricas_f2 = ["SECA_MES_ACTUAL", "CATEGORIA"]
numericas_f2 = [c for c in predictoras_f2 if c not in categoricas_f2]
preprocesador_f2 = ColumnTransformer([
    ("num", Pipeline([("imputador", SimpleImputer(strategy="median")),
                      ("escalador", StandardScaler())]), numericas_f2),
    ("cat", Pipeline([("imputador", SimpleImputer(strategy="most_frequent")),
                      ("codificador", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1))]),
     categoricas_f2),
], remainder="drop")
X_f2_train_p = preprocesador_f2.fit_transform(X_f2_train)
X_f2_test_p = preprocesador_f2.transform(X_f2_test)

idx_cat_f2 = list(range(len(numericas_f2), len(numericas_f2) + len(categoricas_f2)))
smotenc = SMOTENC(categorical_features=idx_cat_f2, random_state=42)
X_f2_bal, y_f2_bal = smotenc.fit_resample(X_f2_train_p, y_f2_train)

X_f2_train_cb = pd.DataFrame(X_f2_bal, columns=numericas_f2 + categoricas_f2)
for col in categoricas_f2:
    X_f2_train_cb[col] = X_f2_train_cb[col].astype(int).astype(str)
X_f2_test_cb = pd.DataFrame(X_f2_test_p, columns=numericas_f2 + categoricas_f2)
for col in categoricas_f2:
    X_f2_test_cb[col] = X_f2_test_cb[col].astype(int).astype(str)

# --- Modelos finales ---
modelo_f1 = RandomForestRegressor(n_estimators=300, max_depth=2, min_samples_leaf=20,
                                  max_features=1.0, random_state=42, n_jobs=2)
modelo_f1.fit(X_f1_train_p, y_f1_train)

modelo_f2 = CatBoostClassifier(iterations=300, depth=6, learning_rate=0.05, loss_function="MultiClass",
                               random_seed=42, verbose=0, allow_writing_files=False, cat_features=categoricas_f2)
modelo_f2.fit(X_f2_train_cb, y_f2_bal)

# --- Predicciones y metricas ---
y_f1_pred = modelo_f1.predict(X_f1_test_p)
y_f2_pred = modelo_f2.predict(X_f2_test_cb).ravel()

mae = mean_absolute_error(y_f1_test, y_f1_pred)
rmse = float(np.sqrt(mean_squared_error(y_f1_test, y_f1_pred)))
r2 = r2_score(y_f1_test, y_f1_pred)
acc = accuracy_score(y_f2_test, y_f2_pred)
bacc = balanced_accuracy_score(y_f2_test, y_f2_pred)
f1m = f1_score(y_f2_test, y_f2_pred, average="macro")

print(f"F1  MAE={mae:.4f}  RMSE={rmse:.4f}  R2={r2:.4f}")
print(f"F2  Acc={acc:.4f}  BalAcc={bacc:.4f}  F1macro={f1m:.4f}")
print(classification_report(y_f2_test, y_f2_pred, labels=["BAJO", "MODERADO", "ALTO", "CRÍTICO"], zero_division=0))

# --- Guardar artefactos ---
joblib.dump(modelo_f1, RUTA_MODELOS / "modelo_f1_random_forest.pkl")
joblib.dump(preprocesador_f1, RUTA_MODELOS / "preprocesador_f1.pkl")
modelo_f2.save_model(str(RUTA_MODELOS / "modelo_f2_catboost.cbm"))
joblib.dump(preprocesador_f2, RUTA_MODELOS / "preprocesador_f2.pkl")
metricas = {
    "F1_regresion": {"modelo": "Random Forest", "MAE": float(mae), "RMSE": rmse, "R2": float(r2)},
    "F2_clasificacion": {"modelo": "CatBoost", "Accuracy": float(acc),
                         "Balanced_Accuracy": float(bacc), "F1_Macro": float(f1m)},
}
(RUTA_MODELOS / "metricas_finales.json").write_text(json.dumps(metricas, indent=4, ensure_ascii=False), encoding="utf-8")

# --- Predicciones CSV (mismo esquema que el repo) ---
pred_f1 = (pd.DataFrame({
    "anp_codi": f1_test["ANP_CODI"].values,
    "fecha_objetivo": f1_test["FECHA_OBJETIVO_F1"].dt.strftime("%Y-%m-%d").values,
    "hectareas_estimadas": y_f1_pred,
    "modelo_utilizado": "Random Forest",
}).sort_values(["fecha_objetivo", "anp_codi"]).reset_index(drop=True))
pred_f1.to_csv(RUTA_PRED / "predicciones_frente1.csv", index=False)

pred_f2 = (pd.DataFrame({
    "anp_codi": f2_test["ANP_CODI"].values,
    "fecha_observacion": f2_test["FECHA"].dt.strftime("%Y-%m-%d").values,
    "nivel_riesgo_estimado": y_f2_pred,
    "modelo_utilizado": "CatBoost",
}).sort_values(["fecha_observacion", "anp_codi"]).reset_index(drop=True))
pred_f2.to_csv(RUTA_PRED / "predicciones_frente2.csv", index=False)

print("\nArtefactos guardados en models/final y data/predictions")
print("Filas pred F1:", len(pred_f1), "| F2:", len(pred_f2))
