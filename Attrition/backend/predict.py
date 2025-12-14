import os
import pickle
import numpy as np
import pandas as pd
from sklearn.preprocessing import LabelEncoder

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.join(BASE_DIR, "outputs", "models")

# -------------------------------------------------
# FILE PATHS
# -------------------------------------------------
XGB_MODEL_PKL = os.path.join(MODEL_DIR, "xgb_model.pkl")
SCALER_PKL = os.path.join(MODEL_DIR, "scaler.pkl")
MODEL_META_PKL = os.path.join(MODEL_DIR, "model_meta.pkl")

# Validate files
_missing = [p for p in (XGB_MODEL_PKL, SCALER_PKL, MODEL_META_PKL) if not os.path.exists(p)]
if _missing:
    raise FileNotFoundError(f"Missing model files: {_missing}")

# -------------------------------------------------
# LOAD META
# -------------------------------------------------
with open(MODEL_META_PKL, "rb") as f:
    meta = pickle.load(f)

feature_columns = meta["feature_columns"]
num_cols = meta["num_cols"]
cat_cols = meta["cat_cols"]
label_raw = meta["label_encoders"]

# -------------------------------------------------
# LOAD MODEL & SCALER
# -------------------------------------------------
with open(XGB_MODEL_PKL, "rb") as f:
    model = pickle.load(f)

with open(SCALER_PKL, "rb") as f:
    scaler = pickle.load(f)

# -------------------------------------------------
# BUILD LABEL ENCODERS
# -------------------------------------------------
def _build_encoders(raw):
    enc = {}
    for col, val in raw.items():
        le = LabelEncoder()

        if not isinstance(val, LabelEncoder):
            classes = [str(v) for v in val]
        else:
            classes = [str(v) for v in val.classes_]

        if "__UNKNOWN__" not in classes:
            classes.append("__UNKNOWN__")

        le.classes_ = np.array(classes, dtype=object)
        enc[col] = le

    return enc


label_encoders = _build_encoders(label_raw)

# -------------------------------------------------
# SAFE ENCODING
# -------------------------------------------------
def _safe_encode(col, series):
    if col not in label_encoders:
        return series.astype(str)

    le = label_encoders[col]
    allowed = set(le.classes_)

    mapped = series.fillna("__MISSING__").astype(str)
    mapped = mapped.apply(lambda x: x if x in allowed else "__UNKNOWN__")

    return le.transform(mapped)

# -------------------------------------------------
# PREPARE DATA FOR MODEL ONLY
# -------------------------------------------------
def _prepare_df(df_raw):
    df = df_raw.copy()
    df.columns = [str(c) for c in df.columns]

    for col in feature_columns:
        if col not in df:
            df[col] = 0

    for col in cat_cols:
        df[col] = _safe_encode(col, df[col])

    for col in num_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    if num_cols:
        df[num_cols] = scaler.transform(df[num_cols])

    X = df[feature_columns].values.astype(float)
    return X   # ✅ ONLY model input

# -------------------------------------------------
# BULK (MULTI-USER) PREDICTION  ✅ FIXED
# -------------------------------------------------
def predict_bulk(df):
    df_original = df.copy()      # ✅ keep original values
    X = _prepare_df(df)

    preds = model.predict(X)
    df_original["Prediction"] = ["Yes" if p == 1 else "No" for p in preds]

    return df_original           # ✅ return clean table

# -------------------------------------------------
# SINGLE USER PREDICTION (UNCHANGED BEHAVIOR)
# -------------------------------------------------
def predict_single(data: dict):
    df = pd.DataFrame([data])
    result = predict_bulk(df)
    return result["Prediction"].iloc[0]
