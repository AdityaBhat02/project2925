# train_model.py
import os
import pickle
import pandas as pd
import numpy as np

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score, classification_report,
    confusion_matrix, roc_curve, auc
)
import matplotlib.pyplot as plt
import seaborn as sns
from xgboost import XGBClassifier

# ------------ USER SETTINGS -------------
DATA_PATH = "employer_data1.csv"
TARGET_COL = "Attrition"
TEST_SIZE = 0.2
RANDOM_STATE = 42
OUTPUT_DIR = "outputs"
VIS_DIR = os.path.join(OUTPUT_DIR, "visualizations")
MODELS_DIR = os.path.join(OUTPUT_DIR, "models")
# -----------------------------------------

os.makedirs(VIS_DIR, exist_ok=True)
os.makedirs(MODELS_DIR, exist_ok=True)

df = pd.read_csv(DATA_PATH)
print("Dataset loaded:", df.shape)

# Split features and target
X = df.drop(columns=[TARGET_COL])
y = df[TARGET_COL]

# Encode target (Attrition = Yes/No or 1/0)
if y.dtype == object or y.dtype.name == "category":
    y = y.map(lambda v: 1 if str(v).strip().lower() in ["yes", "1", "true"] else 0)

# Train/Test split
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=y
)

# ---------- CATEGORICAL ENCODING ----------
cat_cols = X_train.select_dtypes(include=['object', 'category']).columns.tolist()
le_dict = {}

for col in cat_cols:
    le = LabelEncoder()
    X_train[col] = le.fit_transform(X_train[col].astype(str))
    # Handle unseen test data
    X_test[col] = X_test[col].astype(str).map(lambda x: x if x in le.classes_ else "__UNKNOWN__")
    if "__UNKNOWN__" not in le.classes_:
        le.classes_ = np.append(le.classes_, "__UNKNOWN__")
    X_test[col] = le.transform(X_test[col])
    le_dict[col] = le

# ---------- SCALING NUMERIC ----------
num_cols = X_train.select_dtypes(include=[np.number]).columns.tolist()
scaler = StandardScaler()
X_train[num_cols] = scaler.fit_transform(X_train[num_cols])
X_test[num_cols] = scaler.transform(X_test[num_cols])

# ---------- BALANCED XGBOOST MODEL ----------
# Reduce bias so model does not predict always 1
scale_pos_weight = len(y_train[y_train == 0]) / len(y_train[y_train == 1])

model = XGBClassifier(
    eval_metric="logloss",
    random_state=RANDOM_STATE,
    n_estimators=350,
    learning_rate=0.05,
    max_depth=4,
    min_child_weight=5,
    subsample=0.75,
    colsample_bytree=0.75,
    reg_lambda=2.0,
    reg_alpha=1.0,
    gamma=0.2,
    scale_pos_weight=scale_pos_weight,
    use_label_encoder=False
)

model.fit(X_train.values, y_train)

# ---------- PREDICTIONS ----------
y_train_pred = model.predict(X_train.values)
y_test_pred = model.predict(X_test.values)
y_test_proba = model.predict_proba(X_test.values)[:, 1]

# ---------- METRICS ----------
def evaluate(y_true, y_pred, name):
    print(f"\n----- {name} METRICS -----")
    print(classification_report(y_true, y_pred, zero_division=0))
    return {
        "accuracy": accuracy_score(y_true, y_pred),
        "precision": precision_score(y_true, y_pred),
        "recall": recall_score(y_true, y_pred),
        "f1": f1_score(y_true, y_pred)
    }

train_scores = evaluate(y_train, y_train_pred, "TRAIN")
test_scores = evaluate(y_test, y_test_pred, "TEST")

# ---------- VISUALIZATIONS ----------
def save_and_close(fig, path):
    fig.savefig(path)
    plt.close(fig)

# Confusion Matrix
cm = confusion_matrix(y_test, y_test_pred)
fig, ax = plt.subplots(figsize=(6,5))
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', ax=ax)
plt.title("Confusion Matrix (Test)")
save_and_close(fig, os.path.join(VIS_DIR, "confusion_matrix.png"))

# ROC Curve
fpr, tpr, _ = roc_curve(y_test, y_test_proba)
roc_auc = auc(fpr, tpr)
fig, ax = plt.subplots(figsize=(6,5))
ax.plot(fpr, tpr, lw=2, label=f"AUC = {roc_auc:.4f}")
ax.plot([0,1],[0,1], '--')
plt.title("ROC Curve (Test)")
plt.legend()
save_and_close(fig, os.path.join(VIS_DIR, "roc_curve.png"))

# Feature Importances
importances = model.feature_importances_
fi_df = pd.DataFrame({"feature": X.columns, "importance": importances}).sort_values(by="importance", ascending=False)
fig, ax = plt.subplots(figsize=(8,6))
sns.barplot(x="importance", y="feature", data=fi_df.head(30), ax=ax)
plt.title("Top Feature Importances")
save_and_close(fig, os.path.join(VIS_DIR, "feature_importances.png"))

# ---------- SAVE MODEL ----------
with open(os.path.join(MODELS_DIR, "xgb_model.pkl"), "wb") as f:
    pickle.dump(model, f)
with open(os.path.join(MODELS_DIR, "scaler.pkl"), "wb") as f:
    pickle.dump(scaler, f)

meta = {
    "feature_columns": X.columns.tolist(),
    "num_cols": num_cols,
    "cat_cols": cat_cols,
    "label_encoders": le_dict
}
with open(os.path.join(MODELS_DIR, "model_meta.pkl"), "wb") as f:
    pickle.dump(meta, f)

print("\n✅ Training and Testing completed successfully!")
print("Model and artifacts saved to:", MODELS_DIR)
print("Visualizations saved to:", VIS_DIR)
