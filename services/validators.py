from config import CHOICES

# Допустимые границы при вводе. Они нужны только чтобы поймать опечатки,
# это НЕ медицинские нормы.
LIMITS = {
    "age": (18, 100),
    "height_cm": (100, 250),
    "weight_kg": (30, 300),
    "systolic": (70, 250),
    "diastolic": (40, 150),
}


def to_number(value):
    """Превращает текст в число. Если не получилось, возвращает None."""
    if value is None:
        return None
    value = value.strip().replace(",", ".")
    if value == "":
        return None
    try:
        return float(value)
    except ValueError:
        return None


def validate_form(form):
    """Проверяет анкету. Возвращает (data, errors).
    data   - очищенные данные,
    errors - словарь ошибок (пустой, если всё хорошо).
    """
    data = {}
    errors = {}

    # 1. Обязательные числа: возраст, рост, вес
    required_numbers = {
        "age": "Возраст",
        "height_cm": "Рост",
        "weight_kg": "Вес",
    }
    for field, label in required_numbers.items():
        number = to_number(form.get(field))
        low, high = LIMITS[field]
        if number is None:
            errors[field] = f"{label}: введите число."
        elif not (low <= number <= high):
            errors[field] = f"{label}: введите значение от {low} до {high}."
        else:
            data[field] = number
    if "age" in data:
        data["age"] = int(data["age"])

    # 2. Давление: необязательно, но если вводят, то оба числа
    raw_s = (form.get("systolic") or "").strip()
    raw_d = (form.get("diastolic") or "").strip()
    if raw_s == "" and raw_d == "":
        data["systolic"] = None
        data["diastolic"] = None
    elif raw_s == "" or raw_d == "":
        errors["pressure"] = "Давление: заполните оба числа или оставьте оба поля пустыми."
    else:
        systolic = to_number(raw_s)
        diastolic = to_number(raw_d)
        if systolic is None or diastolic is None:
            errors["pressure"] = "Давление: введите числа."
        elif not (LIMITS["systolic"][0] <= systolic <= LIMITS["systolic"][1]) or \
                not (LIMITS["diastolic"][0] <= diastolic <= LIMITS["diastolic"][1]):
            errors["pressure"] = "Давление: проверьте значения, похоже на опечатку."
        elif systolic <= diastolic:
            errors["pressure"] = "Давление: верхнее число должно быть больше нижнего."
        else:
            data["systolic"] = int(systolic)
            data["diastolic"] = int(diastolic)

    # 3. Поля с выбором: пол, курение, активность, питание, стресс
    for field, choices in CHOICES.items():
        value = form.get(field)
        if value in choices:
            data[field] = value
        else:
            errors[field] = "Выберите один из вариантов в списке."
    if "stress" in data:
        data["stress"] = int(data["stress"])

    # 4. Согласие
    if form.get("consent") != "on":
        errors["consent"] = "Поставьте галочку, что вы прочитали дисклеймер."

    return data, errors