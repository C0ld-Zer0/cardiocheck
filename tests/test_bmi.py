from services.bmi_calculator import calculate_bmi, get_bmi_category


def test_calculate_bmi():
    assert calculate_bmi(170, 70) == 24.2


def test_category_normal():
    assert get_bmi_category(24.2) == "в пределах ориентира"


def test_category_below():
    assert get_bmi_category(calculate_bmi(160, 45)) == "ниже ориентира"


def test_category_above():
    assert get_bmi_category(calculate_bmi(180, 81)) == "выше ориентира"


def test_category_much_above():
    assert get_bmi_category(calculate_bmi(170, 100)) == "значительно выше ориентира"