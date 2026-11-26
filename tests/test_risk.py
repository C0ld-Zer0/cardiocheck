from services.risk_assessor import (
    assess_blood_pressure,
    assess_smoking,
    assess_stress,
    assess_risks,
    build_summary,
)


def test_pressure_unknown():
    assert assess_blood_pressure(None, None)[0] == "unknown"


def test_pressure_ok():
    assert assess_blood_pressure(118, 76)[0] == "ok"


def test_pressure_improve():
    assert assess_blood_pressure(135, 80)[0] == "improve"
    assert assess_blood_pressure(120, 88)[0] == "improve"


def test_pressure_doctor():
    assert assess_blood_pressure(145, 85)[0] == "doctor"
    assert assess_blood_pressure(125, 92)[0] == "doctor"


def test_smoking():
    assert assess_smoking("no")[0] == "ok"
    assert assess_smoking("former")[0] == "ok"
    assert assess_smoking("yes")[0] == "attention"


def test_stress():
    assert assess_stress(1)[0] == "ok"
    assert assess_stress(3)[0] == "improve"
    assert assess_stress(5)[0] == "attention"


def test_summary_mentions_doctor_for_high_pressure():
    data = {
        "smoking": "no", "activity": "high", "diet": "good",
        "systolic": 150, "diastolic": 95, "stress": 1,
    }
    items = assess_risks(data, "в пределах ориентира")
    assert "обсудить с врачом" in build_summary(items)


def test_summary_has_no_diagnosis_words():
    data = {
        "smoking": "yes", "activity": "low", "diet": "poor",
        "systolic": 150, "diastolic": 95, "stress": 5,
    }
    summary = build_summary(assess_risks(data, "выше ориентира")).lower()
    assert "диагноз" not in summary
    assert "гипертони" not in summary