import pytest

import services.ml_predictor as ml

pytestmark = pytest.mark.skipif(ml.MODEL is None, reason="Модель не обучена")


def sample(age=50, sex="male", activity="medium", systolic=120, diastolic=80):
    return {
        "age": age, "sex": sex, "activity": activity,
        "systolic": systolic, "diastolic": diastolic,
    }


def test_age_out_of_range():
    result = ml.predict_cardio(sample(age=20), 24.0)
    assert result["status"] == "out_of_range"


def test_no_pressure():
    result = ml.predict_cardio(sample(systolic=None, diastolic=None), 24.0)
    assert result["status"] == "no_pressure"


def test_probability_in_range():
    result = ml.predict_cardio(sample(), 25.0)
    assert result["status"] == "ok"
    assert 0.0 <= result["probability"] <= 1.0


def test_higher_values_give_higher_probability():
    low = ml.predict_cardio(sample(age=45, systolic=105, diastolic=70), 22.0)
    high = ml.predict_cardio(sample(age=60, systolic=170, diastolic=100), 32.0)
    assert high["probability"] > low["probability"] + 0.3
    assert low["band"] == "ниже среднего"
    assert high["band"] == "выше среднего"


def test_explanation_mentions_pressure():
    result = ml.predict_cardio(sample(age=60, systolic=170, diastolic=100), 32.0)
    assert "верхнее давление" in result["raising"]


def test_metrics_are_realistic():
    # Если точность слишком высокая, возможна утечка данных
    assert ml.META["metrics_test"]["accuracy"] < 0.9
    assert ml.META["metrics_test"]["roc_auc"] > 0.7