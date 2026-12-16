import json
from datetime import date
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import sklearn
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    RocCurveDisplay,
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "processed" / "cardio_clean.csv"
MODELS = ROOT / "models"
REPORTS = ROOT / "reports"
MODELS.mkdir(exist_ok=True)
REPORTS.mkdir(exist_ok=True)

TARGET = "cardio"
ALL_FEATURES = ["age_years", "male", "bmi", "ap_hi", "ap_lo", "smoke", "active"]
FINAL_FEATURES = ["age_years", "male", "bmi", "ap_hi", "ap_lo", "active"]  # без курения
RANDOM_STATE = 42

# Границы «уровней» для сайта (относительно датасета, а не реальной вероятности)
LOW_BORDER = 0.4
HIGH_BORDER = 0.6
BAND_LABELS = ["ниже среднего", "около среднего", "выше среднего"]

FINAL_NAME = "Логистическая регрессия, без курения"

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 20)


def logistic():
    # StandardScaler приводит признаки к одному масштабу, это нужно регрессии
    return make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))


candidates = {
    "Baseline (всегда самый частый класс)": (
        DummyClassifier(strategy="most_frequent"), ALL_FEATURES),
    "Логистическая регрессия, все признаки": (logistic(), ALL_FEATURES),
    FINAL_NAME: (logistic(), FINAL_FEATURES),
    "Случайный лес": (
        RandomForestClassifier(n_estimators=200, max_depth=8, min_samples_leaf=50,
                               random_state=RANDOM_STATE, n_jobs=-1),
        FINAL_FEATURES),
    "Градиентный бустинг": (
        HistGradientBoostingClassifier(max_depth=3, learning_rate=0.1, max_iter=150,
                                       random_state=RANDOM_STATE),
        FINAL_FEATURES),
}

# ---------- 1. Данные и разбиение ----------
df = pd.read_csv(DATA_FILE)
train_df, test_df = train_test_split(
    df, test_size=0.2, stratify=df[TARGET], random_state=RANDOM_STATE)
y_train = train_df[TARGET]
y_test = test_df[TARGET]
print(f"Обучающая выборка: {len(train_df)} строк, тестовая: {len(test_df)} строк")


def evaluate(model, features):
    """Обучает модель на train и считает метрики на test."""
    model.fit(train_df[features], y_train)
    proba = model.predict_proba(test_df[features])[:, 1]
    pred = (proba >= 0.5).astype(int)
    metrics = {
        "accuracy": accuracy_score(y_test, pred),
        "precision": precision_score(y_test, pred, zero_division=0),
        "recall": recall_score(y_test, pred, zero_division=0),
        "f1": f1_score(y_test, pred, zero_division=0),
        "roc_auc": roc_auc_score(y_test, proba),
    }
    return metrics, proba


# ---------- 2. Сравнение моделей ----------
print("\nОбучение и сравнение моделей (может занять 1–2 минуты)...")
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
rows = []
probas = {}
for name, (model, features) in candidates.items():
    cv_scores = cross_val_score(model, train_df[features], y_train, cv=cv, scoring="roc_auc")
    metrics, proba = evaluate(model, features)
    probas[name] = proba
    rows.append({
        "Модель": name,
        "CV ROC-AUC": round(cv_scores.mean(), 3),
        "± разброс": round(cv_scores.std(), 3),
        **{key: round(value, 3) for key, value in metrics.items()},
    })

results = pd.DataFrame(rows).set_index("Модель")
print("\n=== Сравнение моделей ===")
print("(CV — на обучающей части, остальные колонки — на тестовой)")
print(results)

# ---------- 3. Что «думает» логистическая регрессия ----------
def coefficients(model, features):
    lr = model.named_steps["logisticregression"]
    return pd.Series(lr.coef_[0], index=features).sort_values(key=abs, ascending=False)


print("\n=== Коэффициенты: все признаки (плюс = повышает оценку) ===")
print(coefficients(candidates["Логистическая регрессия, все признаки"][0], ALL_FEATURES).round(3))

final_model = candidates[FINAL_NAME][0]
final_proba = probas[FINAL_NAME]
final_coefs = coefficients(final_model, FINAL_FEATURES)
print("\n=== Коэффициенты: итоговая модель ===")
print(final_coefs.round(3))

# ---------- 4. Уровни для сайта ----------
bands = pd.cut(final_proba, [0, LOW_BORDER, HIGH_BORDER, 1.0],
               labels=BAND_LABELS, include_lowest=True)
band_table = (
    pd.DataFrame({"band": bands, "y": y_test.values})
    .groupby("band", observed=True)
    .agg(people=("y", "size"), cardio_share=("y", "mean"))
)
band_table["cardio_share"] = band_table["cardio_share"].round(3)
print("\n=== Уровни на тестовой выборке ===")
print("(cardio_share — какая доля людей в этом уровне реально имеет отметку ССЗ)")
print(band_table)

# ---------- 5. Графики ----------
pred_final = (final_proba >= 0.5).astype(int)
fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
ConfusionMatrixDisplay.from_predictions(
    y_test, pred_final, ax=axes[0],
    display_labels=["нет отметки", "есть отметка"], colorbar=False)
axes[0].set_title("Матрица ошибок (тестовая выборка)")
RocCurveDisplay.from_predictions(y_test, final_proba, ax=axes[1], name="Итоговая модель")
axes[1].plot([0, 1], [0, 1], "--", color="gray")
axes[1].set_title("ROC-кривая")
plt.tight_layout()
plt.savefig(REPORTS / "model_quality.png", dpi=120)
plt.close()

plt.figure(figsize=(7, 4))
final_coefs.sort_values().plot(kind="barh")
plt.title("Влияние признаков на оценку модели")
plt.xlabel("коэффициент (признаки приведены к одному масштабу)")
plt.tight_layout()
plt.savefig(REPORTS / "coefficients.png", dpi=120)
plt.close()

# ---------- 6. Сохранение модели и описания ----------
joblib.dump(final_model, MODELS / "cardio_model.joblib")

final_metrics = {k: round(float(v), 3) for k, v in results.loc[FINAL_NAME].items()}
meta = {
    "model": FINAL_NAME,
    "dataset": "Cardiovascular Disease dataset (Kaggle), очищенная версия",
    "features": FINAL_FEATURES,
    "age_min": int(df["age_years"].min()),
    "age_max": int(df["age_years"].max()),
    "band_borders": [LOW_BORDER, HIGH_BORDER],
    "band_labels": BAND_LABELS,
    "band_stats_test": {
        label: {"people": int(row["people"]), "cardio_share": float(row["cardio_share"])}
        for label, row in band_table.iterrows()
    },
    "metrics_test": final_metrics,
    "coefficients": {k: round(float(v), 3) for k, v in final_coefs.items()},
    "trained_at": date.today().isoformat(),
    "sklearn_version": sklearn.__version__,
    "note": ("Учебная модель. Отметка cardio в датасете означает наличие ССЗ, "
             "классы сбалансированы, поэтому вероятности модели не равны реальному риску."),
}
with open(MODELS / "model_meta.json", "w", encoding="utf-8") as file:
    json.dump(meta, file, ensure_ascii=False, indent=2)
results.to_csv(REPORTS / "model_comparison.csv", encoding="utf-8-sig")

print("\nСохранено: models/cardio_model.joblib, models/model_meta.json,")
print("reports/model_quality.png, reports/coefficients.png, reports/model_comparison.csv")