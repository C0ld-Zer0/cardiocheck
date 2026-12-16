import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_FILE = ROOT / "data" / "raw" / "cardio_train.csv"
PROCESSED_DIR = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

# Границы такие же, как в services/validators.py на сайте:
# модель учится на тех данных, которые сайт вообще способен принять.
LIMITS = {
    "height": (100, 250),
    "weight": (30, 300),
    "ap_hi": (70, 250),
    "ap_lo": (40, 150),
}
BMI_LIMITS = (12, 70)

# Признаки, которые есть И в датасете, И в нашей анкете
FEATURES = ["age_years", "male", "bmi", "ap_hi", "ap_lo", "smoke", "active"]
TARGET = "cardio"


def load_and_clean():
    """Читает исходный датасет, чистит его и возвращает (таблица, отчёт)."""
    df = pd.read_csv(RAW_FILE, sep=";")
    report = {"rows_raw": int(len(df))}

    # 1. Столбец id нужен только для нумерации
    df = df.drop(columns=["id"], errors="ignore")

    # 2. Удаляем полные дубликаты
    before = len(df)
    df = df.drop_duplicates()
    report["duplicates_removed"] = int(before - len(df))

    # 3. Новые признаки
    df["age_years"] = (df["age"] / 365.25).astype(int)    # полных лет
    df["male"] = (df["gender"] == 2).astype(int)           # 1 = мужчина, 0 = женщина
    df["bmi"] = df["weight"] / (df["height"] / 100) ** 2

    # 4. Убираем невозможные значения (по очереди, чтобы в отчёте
    #    каждая строка считалась только один раз)
    rules = [
        ("рост вне 100–250 см", lambda d: d["height"].between(*LIMITS["height"])),
        ("вес вне 30–300 кг", lambda d: d["weight"].between(*LIMITS["weight"])),
        ("верхнее давление вне 70–250", lambda d: d["ap_hi"].between(*LIMITS["ap_hi"])),
        ("нижнее давление вне 40–150", lambda d: d["ap_lo"].between(*LIMITS["ap_lo"])),
        ("верхнее давление не больше нижнего", lambda d: d["ap_hi"] > d["ap_lo"]),
        ("ИМТ вне 12–70", lambda d: d["bmi"].between(*BMI_LIMITS)),
    ]
    removed = {}
    for name, rule in rules:
        keep = rule(df)
        removed[name] = int((~keep).sum())
        df = df[keep]
    report["removed_by_rule"] = removed

    # 5. Оставляем только нужные столбцы
    df = df[FEATURES + [TARGET]].copy().reset_index(drop=True)
    df["bmi"] = df["bmi"].round(1)

    report["rows_clean"] = int(len(df))
    report["rows_removed_total"] = report["rows_raw"] - report["rows_clean"]
    report["age_min"] = int(df["age_years"].min())
    report["age_max"] = int(df["age_years"].max())
    report["share_cardio_1"] = round(float(df[TARGET].mean()), 3)
    return df, report


if __name__ == "__main__":
    data, info = load_and_clean()

    print("=== Отчёт об очистке ===")
    print("Строк в исходном файле:", info["rows_raw"])
    print("Удалено дубликатов:", info["duplicates_removed"])
    for rule_name, count in info["removed_by_rule"].items():
        print(f"Удалено ({rule_name}): {count}")
    print("Строк после очистки:", info["rows_clean"])
    share = info["rows_removed_total"] / info["rows_raw"] * 100
    print(f"Всего удалено: {info['rows_removed_total']} ({share:.1f}%)")
    print("Возраст после очистки:", info["age_min"], "-", info["age_max"])
    print("Доля cardio=1:", info["share_cardio_1"])

    print("\n=== Первые строки ===")
    print(data.head())

    print("\n=== Статистика признаков ===")
    print(data.describe().round(1).T)

    print("\n=== Корреляция признаков с cardio ===")
    print(data.corr()[TARGET].drop(TARGET).round(3))

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(exist_ok=True)
    data.to_csv(PROCESSED_DIR / "cardio_clean.csv", index=False)
    with open(REPORTS / "cleaning_report.json", "w", encoding="utf-8") as file:
        json.dump(info, file, ensure_ascii=False, indent=2)
    print("\nСохранено: data/processed/cardio_clean.csv, reports/cleaning_report.json")