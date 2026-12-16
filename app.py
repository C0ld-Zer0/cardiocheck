import os
import secrets
from datetime import timedelta

from flask import Flask, abort, jsonify, redirect, render_template, request, session, url_for

from config import DISCLAIMER, CHOICES
from database.db import (
    delete_all,
    delete_assessment,
    get_assessment,
    init_db,
    list_assessments,
    save_assessment,
)
from services.validators import validate_form
from services.bmi_calculator import calculate_bmi, get_bmi_category
from services.risk_assessor import assess_risks, build_summary
from services.recommendations import get_tip
from services.rule_assistant import ask_assistant
from services.ml_predictor import predict_cardio

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-only-change-me")
app.permanent_session_lifetime = timedelta(days=365)  # история не пропадает при закрытии браузера

init_db()  # создаёт базу, если её ещё нет


def get_client_id():
    """Случайный номер браузера. По нему определяем, чья это история."""
    if "client_id" not in session:
        session.permanent = True
        session["client_id"] = secrets.token_hex(16)
    return session["client_id"]


def assistant_items_from(risk_items):
    """Данные для помощника (без личной информации)."""
    return [
        {
            "key": item["key"],
            "name": item["name"],
            "level": item["level"],
            "level_title": item["level_title"],
            "status": item["status"],
        }
        for item in risk_items
    ]


@app.context_processor
def add_disclaimer():
    return {"disclaimer": DISCLAIMER}


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/assessment", methods=["GET", "POST"])
def assessment():
    if request.method == "POST":
        data, errors = validate_form(request.form)

        if errors:
            return render_template(
                "assessment.html",
                errors=errors,
                values=request.form,
                choices=CHOICES,
            )

        bmi = calculate_bmi(data["height_cm"], data["weight_kg"])
        bmi_category = get_bmi_category(bmi)

        risk_items = assess_risks(data, bmi_category)
        for item in risk_items:
            item["tip"] = get_tip(item["key"], item["level"])

        summary = build_summary(risk_items)
        ml_result = predict_cardio(data, bmi)

        assessment_id = save_assessment(
            get_client_id(), data, bmi, bmi_category, risk_items, summary, ml_result
        )
        # Переходим на страницу результата: при обновлении страницы запись не дублируется
        return redirect(url_for("result", assessment_id=assessment_id))

    return render_template(
        "assessment.html",
        errors={},
        values={},
        choices=CHOICES,
    )


@app.route("/result/<int:assessment_id>")
def result(assessment_id):
    record = get_assessment(assessment_id, get_client_id())
    if record is None:
        abort(404)

    saved = record["result"]
    session["assistant_items"] = assistant_items_from(saved["risk_items"])

    return render_template(
        "result.html",
        bmi=saved["bmi"],
        bmi_category=saved["bmi_category"],
        risk_items=saved["risk_items"],
        summary=saved["summary"],
        ml=saved["ml"],
        created_at=record["created_label"],
    )


@app.route("/history")
def history():
    items = list_assessments(get_client_id())
    return render_template("history.html", items=items)


@app.route("/history/delete/<int:assessment_id>", methods=["POST"])
def history_delete(assessment_id):
    delete_assessment(assessment_id, get_client_id())
    return redirect(url_for("history"))


@app.route("/history/clear", methods=["POST"])
def history_clear():
    delete_all(get_client_id())
    return redirect(url_for("history"))


@app.route("/api/assistant", methods=["POST"])
def api_assistant():
    payload = request.get_json(silent=True) or {}
    mode = payload.get("mode")
    question = (payload.get("question") or "").strip()
    items = session.get("assistant_items")

    if not items:
        return jsonify({"error": "Сначала пройдите анкету или откройте результат из истории."}), 400
    if mode not in ("explain", "plan", "chat"):
        return jsonify({"error": "Неизвестный режим."}), 400
    if mode == "chat" and not question:
        return jsonify({"error": "Введите вопрос."}), 400

    answer = ask_assistant(mode, question, items)
    return jsonify({"answer": answer})


if __name__ == "__main__":
    app.run(debug=True)