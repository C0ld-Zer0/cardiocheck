from pathlib import Path

import pandas as pd
import matplotlib

matplotlib.use("Agg")  # рисуем графики в файл, без окон
import matplotlib.pyplot as plt

# Пути считаем от корня проекта, поэтому скрипт можно запускать откуда угодно
ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "raw" / "cardio_train.csv"
REPORTS = ROOT / "reports"
REPORTS.mkdir(exist_ok=True)

df = pd.read_csv(DATA_FILE, sep=";")

# Добавляем удобные столбцы (исходный файл не меняем)
df["age_years"] = (df["age"] / 365.25).round(1)
df["bmi"] = (df["weight"] / (df["height"] / 100) ** 2).round(1)

print("=== 1. Размер таблицы ===")
print("Строк и столбцов:", df.shape)

print("\n=== 2. Столбцы и типы ===")
print(df.dtypes)

print("\n=== 3. Пропуски и дубликаты ===")
print(df.isna().sum())
columns_without_id = [c for c in df.columns if c not in ("id", "age_years", "bmi")]
print("Полных дубликатов строк:", df.duplicated(subset=columns_without_id).sum())

print("\n=== 4. Целевая переменная cardio (1 = отметка о ССЗ) ===")
print(df["cardio"].value_counts())
print(df["cardio"].value_counts(normalize=True).round(3))

print("\n=== 5. Возраст в годах ===")
print(df["age_years"].describe().round(1))

print("\n=== 6. Проверка кодировки пола (средний рост) ===")
print(df.groupby("gender")["height"].mean().round(1))
print("Группа с большим средним ростом — мужчины.")

print("\n=== 7. Подозрительные значения ===")
checks = {
    "верхнее давление < 70": df["ap_hi"] < 70,
    "верхнее давление > 250": df["ap_hi"] > 250,
    "нижнее давление < 40": df["ap_lo"] < 40,
    "нижнее давление > 150": df["ap_lo"] > 150,
    "верхнее <= нижнего": df["ap_hi"] <= df["ap_lo"],
    "рост < 100 см": df["height"] < 100,
    "рост > 250 см": df["height"] > 250,
    "вес < 30 кг": df["weight"] < 30,
    "вес > 300 кг": df["weight"] > 300,
    "ИМТ < 12 или > 70": (df["bmi"] < 12) | (df["bmi"] > 70),
}
for name, mask in checks.items():
    print(f"{name}: {int(mask.sum())} строк ({mask.mean() * 100:.2f}%)")

print("\n=== 8. Доля cardio=1 в группах ===")
for column in ["gender", "smoke", "active"]:
    print(f"\nПо столбцу {column}:")
    print(df.groupby(column)["cardio"].mean().round(3))
print("\nПо возрасту:")
age_groups = pd.cut(df["age_years"], [0, 40, 45, 50, 55, 60, 70])
print(df.groupby(age_groups, observed=True)["cardio"].mean().round(3))

# ---------- Графики для отчёта ----------
fig, axes = plt.subplots(1, 3, figsize=(14, 4))
df["age_years"].hist(ax=axes[0], bins=30)
axes[0].set_title("Возраст (лет)")
df.loc[df["bmi"].between(10, 60), "bmi"].hist(ax=axes[1], bins=40)
axes[1].set_title("ИМТ")
df.loc[df["ap_hi"].between(60, 250), "ap_hi"].hist(ax=axes[2], bins=40)
axes[2].set_title("Верхнее давление")
plt.tight_layout()
plt.savefig(REPORTS / "distributions.png", dpi=120)
plt.close()

print("\nГрафик сохранён: reports/distributions.png")