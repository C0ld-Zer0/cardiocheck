from config import (
    BP_OK_SYSTOLIC_BELOW,
    BP_OK_DIASTOLIC_BELOW,
    BP_HIGH_SYSTOLIC,
    BP_HIGH_DIASTOLIC,
    LEVEL_TITLES,
)

# Каждая функция возвращает пару: (уровень, пояснение статуса).
# Уровни: "ok", "improve", "attention", "doctor", "unknown".


def assess_bmi(bmi_category):
    if bmi_category == "в пределах ориентира":
        return "ok", "ИМТ в пределах ориентира"
    if bmi_category == "ниже ориентира":
        return "attention", "ИМТ ниже ориентира"
    if bmi_category == "выше ориентира":
        return "improve", "ИМТ выше ориентира"
    return "attention", "ИМТ значительно выше ориентира"


def assess_smoking(value):
    if value == "no":
        return "ok", "Вы не курите"
    if value == "former":
        return "ok", "Вы бросили курить"
    return "attention", "Вы курите"


def assess_activity(value):
    if value == "high":
        return "ok", "Физическая активность высокая"
    if value == "medium":
        return "ok", "Физическая активность средняя"
    return "attention", "Физическая активность низкая"


def assess_diet(value):
    if value == "good":
        return "ok", "Питание в целом разнообразное"
    if value == "average":
        return "improve", "В питании есть что улучшить"
    return "attention", "В питании много неполезных продуктов"


def assess_blood_pressure(systolic, diastolic):
    if systolic is None or diastolic is None:
        return "unknown", "Давление не указано"
    if systolic >= BP_HIGH_SYSTOLIC or diastolic >= BP_HIGH_DIASTOLIC:
        return "doctor", f"Давление {systolic}/{diastolic}: значения выше ориентира"
    if systolic >= BP_OK_SYSTOLIC_BELOW or diastolic >= BP_OK_DIASTOLIC_BELOW:
        return "improve", f"Давление {systolic}/{diastolic}: чуть выше оптимального, стоит наблюдать"
    return "ok", f"Давление {systolic}/{diastolic}: в пределах ориентира"


def assess_stress(value):
    if value <= 2:
        return "ok", "Уровень стресса низкий"
    if value == 3:
        return "improve", "Уровень стресса умеренный"
    return "attention", "Уровень стресса высокий"


def assess_risks(data, bmi_category):
    """Собирает оценку по всем факторам в список словарей."""
    results = [
        ("bmi", "Индекс массы тела", assess_bmi(bmi_category)),
        ("smoking", "Курение", assess_smoking(data["smoking"])),
        ("activity", "Физическая активность", assess_activity(data["activity"])),
        ("diet", "Питание", assess_diet(data["diet"])),
        ("pressure", "Артериальное давление",
         assess_blood_pressure(data["systolic"], data["diastolic"])),
        ("stress", "Стресс", assess_stress(data["stress"])),
    ]

    items = []
    for key, name, (level, status) in results:
        items.append({
            "key": key,
            "name": name,
            "level": level,
            "level_title": LEVEL_TITLES[level],
            "status": status,
        })
    return items


def build_summary(items):
    """Короткая нейтральная сводка. Без слов «диагноз» и «высокий риск»."""
    attention = sum(1 for i in items if i["level"] in ("attention", "doctor"))
    improve = sum(1 for i in items if i["level"] == "improve")

    text = (
        f"По введённым вами данным факторов, на которые стоит обратить внимание: {attention}. "
        f"Факторов, где можно кое-что улучшить: {improve}."
    )
    if any(i["level"] == "doctor" for i in items):
        text += " Показатели давления рекомендуем обсудить с врачом."
    return text