import sqlite3

import pytest

import database.db as db


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    """Каждый тест работает с отдельной временной базой."""
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    db.init_db()


DATA = {
    "age": 50, "sex": "male", "height_cm": 170.0, "weight_kg": 80.0,
    "smoking": "no", "activity": "low", "diet": "average",
    "systolic": 140, "diastolic": 90, "stress": 3,
}

ITEMS = [
    {"key": "smoking", "name": "Курение", "level": "ok",
     "level_title": "Хорошо", "status": "s", "tip": "t"},
    {"key": "activity", "name": "Физическая активность", "level": "attention",
     "level_title": "Обратить внимание", "status": "s", "tip": "t"},
]

ML = {"status": "ok", "band": "выше среднего"}


def save(client="a"):
    return db.save_assessment(client, DATA, 27.7, "выше ориентира", ITEMS, "сводка", ML)


def test_save_and_get():
    assessment_id = save()
    record = db.get_assessment(assessment_id, "a")
    assert record is not None
    assert record["result"]["bmi"] == 27.7
    assert record["result"]["ml"]["band"] == "выше среднего"


def test_other_client_cannot_read():
    assessment_id = save("a")
    assert db.get_assessment(assessment_id, "b") is None


def test_list_only_own_records():
    save("a")
    save("b")
    items = db.list_assessments("a")
    assert len(items) == 1
    assert items[0]["attention_count"] == 1
    assert items[0]["ml_band"] == "выше среднего"


def test_delete_own_and_not_foreign():
    assessment_id = save("a")
    assert db.delete_assessment(assessment_id, "b") is False
    assert db.delete_assessment(assessment_id, "a") is True
    assert db.get_assessment(assessment_id, "a") is None


def test_delete_all():
    save("a")
    save("a")
    save("b")
    assert db.delete_all("a") == 2
    assert len(db.list_assessments("b")) == 1


def test_no_personal_columns():
    connection = sqlite3.connect(db.DB_PATH)
    columns = [row[1] for row in connection.execute("PRAGMA table_info(assessments)")]
    connection.close()
    for forbidden in ("name", "email", "phone", "ip"):
        assert forbidden not in columns