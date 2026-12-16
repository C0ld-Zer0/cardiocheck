from config import BMI_UNDERWEIGHT, BMI_NORMAL_MAX, BMI_OVERWEIGHT_MAX


def calculate_bmi(height_cm, weight_kg):
    """Считает ИМТ = вес / (рост в метрах в квадрате), округляет до 0.1."""
    height_m = height_cm / 100
    return round(weight_kg / (height_m ** 2), 1)


def get_bmi_category(bmi):
    """Возвращает нейтральное описание, без диагнозов."""
    if bmi < BMI_UNDERWEIGHT:
        return "ниже ориентира"
    if bmi < BMI_NORMAL_MAX:
        return "в пределах ориентира"
    if bmi < BMI_OVERWEIGHT_MAX:
        return "выше ориентира"
    return "значительно выше ориентира"