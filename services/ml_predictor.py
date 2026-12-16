import json
from pathlib import Path

import joblib
import pandas as pd

MODEL_DIR = Path(__file__).resolve().parent.parent / "models"

FEATURE_NAMES_RU = {
    "age_years": "возраст",
    "male": "пол",
    "bmi": "ИМТ",
    "ap_hi": "верхнее давление",
    "ap_lo": "нижнее давление",
    "active": "физическая активность",
}

BAND_CLASSES = ["low", "mid", "high"]

BAND_TEXTS = [
    "Ваш профиль больше похож на профили людей без отметки о сердечно-сосудистом заболевании в датасете.",
    "Ваш профиль находится посередине: он похож и на профили с отметкой, и на профили без неё.",
    "Ваш профиль больше похож на профили людей с отметкой о сердечно-сосудистом заболевании в датасете. "
    "Это не диагноз, но повод обсудить показатели с врачом.",
]

# Модель загружается один раз при запуске сайта
try:
    MODEL = joblib.load(MODEL_DIR / "cardio_model.joblib")
    with open(MODEL_DIR / "model_meta.json", encoding="utf-8") as file:
        META = json.load(file)
except Exception as error:
    print("Модель не загружена:", error)
    MODEL = None
    META = None


def not_applicable(status, message):
    return {"status": status, "message": message}


def predict_cardio(data, bmi):
    """Оценка учебной модели. Возвращает словарь с полем status:
    ok, unavailable, out_of_range или no_pressure."""
    if MODEL is None:
        return not_applicable(
            "unavailable",
            "Учебная модель сейчас недоступна. Остальные результаты на странице от этого не зависят.",
        )

    age_min, age_max = META["age_min"], META["age_max"]
    if not (age_min <= data["age"] <= age_max):
        return not_applicable(
            "out_of_range",
            f"Модель обучена на данных людей {age_min}–{age_max} лет и для вашего возраста "
            "Учебная модель обучена на данных людей 29–64 лет. Для вашего возраста она не применяется, поэтому оценка основана только на правилах выше."
        )

    if data.get("systolic") is None or data.get("diastolic") is None:
        return not_applicable(
            "no_pressure",
            "Для оценки моделью нужны оба значения давления. Если у вас есть тонометр, "
            "измерьте давление в покое и пройдите анкету снова.",
        )

    values = {
        "age_years": data["age"],
        "male": 1 if data["sex"] == "male" else 0,
        "bmi": bmi,
        "ap_hi": data["systolic"],
        "ap_lo": data["diastolic"],
        "active": 0 if data["activity"] == "low" else 1,
    }
    features = META["features"]
    row = pd.DataFrame([values])[features]
    probability = float(MODEL.predict_proba(row)[0][1])

    # Уровни считаем так же, как при обучении
    low_border, high_border = META["band_borders"]
    if probability <= low_border:
        index = 0
    elif probability <= high_border:
        index = 1
    else:
        index = 2
    band = META["band_labels"][index]

    # Что сильнее всего повлияло (относительно типичного человека из датасета)
    scaler = MODEL.named_steps["standardscaler"]
    regression = MODEL.named_steps["logisticregression"]
    contributions = regression.coef_[0] * scaler.transform(row)[0]
    pairs = sorted(zip(features, contributions), key=lambda pair: pair[1], reverse=True)
    raising = [FEATURE_NAMES_RU[name] for name, value in pairs if value > 0.1][:3]
    lowering = [FEATURE_NAMES_RU[name] for name, value in reversed(pairs) if value < -0.1][:3]

    share = META["band_stats_test"][band]["cardio_share"]
    return {
        "status": "ok",
        "probability": probability,   # внутренняя оценка, на странице не показываем
        "band": band,
        "band_class": BAND_CLASSES[index],
        "band_text": BAND_TEXTS[index],
        "raising": raising,
        "lowering": lowering,
        "share_percent": round(share * 100),
        "model_name": META["model"],
        "accuracy_percent": round(META["metrics_test"]["accuracy"] * 100),
        "roc_auc": META["metrics_test"]["roc_auc"],
        "age_min": age_min,
        "age_max": age_max,
    }