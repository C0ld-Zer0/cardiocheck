import json
import os
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_FILE = ROOT / "database" / "schema.sql"

_db_path = Path(os.getenv("DATABASE_PATH", "database/cardiocheck.db"))
DB_PATH = _db_path if _db_path.is_absolute() else ROOT / _db_path


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row   # строки можно читать по названию колонки
    return connection


def init_db():
    """Создаёт файл базы и таблицу, если их ещё нет."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with closing(get_connection()) as connection:
        connection.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))
        connection.commit()


def _label(created_at):
    """2026-12-01 10:30:00 -> 01.12.2026 10:30"""
    return datetime.strptime(created_at, "%Y-%m-%d %H:%M:%S").strftime("%d.%m.%Y %H:%M")


def save_assessment(client_id, data, bmi, bmi_category, risk_items, summary, ml_result):
    """Сохраняет одно прохождение и возвращает его номер."""
    attention = sum(1 for item in risk_items if item["level"] in ("attention", "doctor"))
    improve = sum(1 for item in risk_items if item["level"] == "improve")
    ml_band = ml_result.get("band") if ml_result.get("status") == "ok" else None

    result = {
        "bmi": bmi,
        "bmi_category": bmi_category,
        "risk_items": risk_items,
        "summary": summary,
        "ml": ml_result,
    }

    with closing(get_connection()) as connection:
        cursor = connection.execute(
            """
            INSERT INTO assessments (
                client_id, created_at, age, sex, height_cm, weight_kg, bmi,
                smoking, activity, diet, systolic, diastolic, stress,
                attention_count, improve_count, ml_band, result_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                client_id,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                data["age"], data["sex"], data["height_cm"], data["weight_kg"], bmi,
                data["smoking"], data["activity"], data["diet"],
                data["systolic"], data["diastolic"], data["stress"],
                attention, improve, ml_band,
                json.dumps(result, ensure_ascii=False),
            ),
        )
        connection.commit()
        return cursor.lastrowid


def list_assessments(client_id, limit=50):
    """Список прохождений этого пользователя, новые сверху."""
    with closing(get_connection()) as connection:
        rows = connection.execute(
            """
            SELECT id, created_at, bmi, attention_count, improve_count, ml_band
            FROM assessments
            WHERE client_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (client_id, limit),
        ).fetchall()
    return [{**dict(row), "created_label": _label(row["created_at"])} for row in rows]


def get_assessment(assessment_id, client_id):
    """Одна запись. Чужую запись получить нельзя: вернётся None."""
    with closing(get_connection()) as connection:
        row = connection.execute(
            "SELECT id, created_at, result_json FROM assessments WHERE id = ? AND client_id = ?",
            (assessment_id, client_id),
        ).fetchone()
    if row is None:
        return None
    return {
        "id": row["id"],
        "created_label": _label(row["created_at"]),
        "result": json.loads(row["result_json"]),
    }


def delete_assessment(assessment_id, client_id):
    with closing(get_connection()) as connection:
        cursor = connection.execute(
            "DELETE FROM assessments WHERE id = ? AND client_id = ?",
            (assessment_id, client_id),
        )
        connection.commit()
        return cursor.rowcount > 0


def delete_all(client_id):
    with closing(get_connection()) as connection:
        cursor = connection.execute("DELETE FROM assessments WHERE client_id = ?", (client_id,))
        connection.commit()
        return cursor.rowcount