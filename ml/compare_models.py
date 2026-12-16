import json
import time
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
    RocCurveDisplay,
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_val_score, train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "processed" / "cardio_clean.csv"
MODELS = ROOT / "models"
REPORTS = ROOT / "reports"
MODELS.mkdir(exist_ok=True)
REPORTS.mkdir(exist_ok=True)

TARGET = "cardio"
FEATURES = ["age_years", "male", "bmi", "ap_hi", "ap_lo", "active"]
RANDOM_STATE = 42

# True = быстрый режим: в каждом списке настроек пробуются только первые 2 значения
QUICK = False

pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 20)
pd.set_option("display.max_colwidth", 70)


def build_candidates():
    """Возвращает {название: (модель, сетка настроек или None)}."""
    return {
        "Baseline (самый частый класс)": (DummyClassifier(strategy="most_frequent"), None),
        "Логистическая регрессия": (
            make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)),
            {"logisticregression__C": [0.01, 0.1, 1, 10]},
        ),
        "Дерево решений": (
            DecisionTreeClassifier(random_state=RANDOM_STATE),
            {"max_depth": [3, 5, 7, 9], "min_samples_leaf": [20, 100]},
        ),
        "k ближайших соседей": (
            make_pipeline(StandardScaler(), KNeighborsClassifier()),
            {"kneighborsclassifier__n_neighbors": [15, 31, 61]},
        ),
        "Наивный Байес": (make_pipeline(StandardScaler(), GaussianNB()), None),
        "Случайный лес": (
            RandomForestClassifier(n_estimators=150, random_state=RANDOM_STATE, n_jobs=1),
            {"max_depth": [6, 8, 10], "min_samples_leaf": [20, 50]},
        ),
        "Градиентный бустинг": (
            HistGradientBoostingClassifier(random_state=RANDOM_STATE),
            {"max_depth": [2, 3, 4], "learning_rate": [0.05, 0.1], "max_iter": [100, 200]},
        ),
    }


def main():
    df = pd.read_csv(DATA_FILE)
    train_df, test_df = train_test_split(
        df, test_size=0.2, stratify=df[TARGET], random_state=RANDOM_STATE)
    X_train, y_train = train_df[FEATURES], train_df[TARGET]
    X_test, y_test = test_df[FEATURES], test_df[TARGET]
    print(f"Обучающая выборка: {len(train_df)}, тестовая: {len(test_df)}")
    print("Режим:", "быстрый" if QUICK else "полный (5–10 минут)")

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    rows, probas, fitted = [], {}, {}

    for name, (estimator, grid) in build_candidates().items():
        print(f"Обучаю: {name} ...", flush=True)
        started = time.time()

        if grid:
            if QUICK:
                grid = {key: values[:2] for key, values in grid.items()}
            search = GridSearchCV(estimator, grid, cv=cv, scoring="roc_auc", n_jobs=-1)
            search.fit(X_train, y_train)
            model = search.best_estimator_
            cv_score = search.best_score_
            params = {key.split("__")[-1]: value for key, value in search.best_params_.items()}
        else:
            scores = cross_val_score(estimator, X_train, y_train, cv=cv, scoring="roc_auc", n_jobs=-1)
            estimator.fit(X_train, y_train)
            model, cv_score, params = estimator, scores.mean(), {}

        seconds = time.time() - started

        proba = model.predict_proba(X_test)[:, 1]
        pred = (proba >= 0.5).astype(int)
        probas[name] = proba
        fitted[name] = model
        rows.append({
            "Модель": name,
            "CV ROC-AUC": round(cv_score, 3),
            "accuracy": round(accuracy_score(y_test, pred), 3),
            "precision": round(precision_score(y_test, pred, zero_division=0), 3),
            "recall": round(recall_score(y_test, pred, zero_division=0), 3),
            "F1": round(f1_score(y_test, pred, zero_division=0), 3),
            "ROC-AUC (тест)": round(roc_auc_score(y_test, proba), 3),
            "время, с": round(seconds, 1),
            "Параметры": str(params) if params else "—",
        })

    results = pd.DataFrame(rows).set_index("Модель").sort_values("CV ROC-AUC", ascending=False)

    print("\n=== Сравнение моделей (по убыванию CV ROC-AUC) ===")
    print("CV — на обучающей части, остальные метрики — на тестовой.")
    print(results.drop(columns=["Параметры"]))
    print("\n=== Подобранные настройки ===")
    print(results["Параметры"].to_string())

    best_name = results["CV ROC-AUC"].idxmax()
    best_cv = results.loc[best_name, "CV ROC-AUC"]
    lr_cv = results.loc["Логистическая регрессия", "CV ROC-AUC"]
    print(f"\nЛучшая по CV ROC-AUC: {best_name} ({best_cv})")
    print(f"Отрыв от логистической регрессии: {best_cv - lr_cv:.3f}")

    # ---------- Графики ----------
    ax = results[["CV ROC-AUC", "ROC-AUC (тест)"]].sort_values("CV ROC-AUC").plot(
        kind="barh", figsize=(9, 5))
    ax.set_xlim(0.45, 0.85)
    ax.set_title("Сравнение моделей (ось начинается с 0,45)")
    plt.tight_layout()
    plt.savefig(REPORTS / "models_comparison.png", dpi=120)
    plt.close()

    fig, ax = plt.subplots(figsize=(7, 6))
    for name, proba in probas.items():
        RocCurveDisplay.from_predictions(y_test, proba, name=name, ax=ax)
    ax.plot([0, 1], [0, 1], "--", color="gray")
    ax.set_title("ROC-кривые всех моделей (тестовая выборка)")
    plt.tight_layout()
    plt.savefig(REPORTS / "roc_all_models.png", dpi=120)
    plt.close()

    # ---------- Сохранение ----------
    results.to_csv(REPORTS / "model_comparison_extended.csv", encoding="utf-8-sig")
    joblib.dump(fitted[best_name], MODELS / "best_model.joblib")
    meta = {
        "best_model": best_name,
        "selection_rule": "максимум ROC-AUC на кросс-валидации обучающей части",
        "features": FEATURES,
        "params": results.loc[best_name, "Параметры"],
        "cv_roc_auc": float(best_cv),
        "metrics_test": {
            "accuracy": float(results.loc[best_name, "accuracy"]),
            "precision": float(results.loc[best_name, "precision"]),
            "recall": float(results.loc[best_name, "recall"]),
            "f1": float(results.loc[best_name, "F1"]),
            "roc_auc": float(results.loc[best_name, "ROC-AUC (тест)"]),
        },
        "trained_at": date.today().isoformat(),
        "sklearn_version": sklearn.__version__,
        "note": "Тестовая выборка использована только для итоговой оценки, не для выбора.",
    }
    with open(MODELS / "best_model_meta.json", "w", encoding="utf-8") as file:
        json.dump(meta, file, ensure_ascii=False, indent=2)

    print("\nСохранено: models/best_model.joblib, models/best_model_meta.json,")
    print("reports/model_comparison_extended.csv, models_comparison.png, roc_all_models.png")


if __name__ == "__main__":
    main()