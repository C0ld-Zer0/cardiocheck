import os
from flask import Flask, render_template, request, jsonify, session
from config import DISCLAIMER, CHOICES
from services.validators import validate_form
from services.bmi_calculator import calculate_bmi, get_bmi_category
from services.risk_assessor import assess_risks, build_summary
from services.recommendations import get_tip
from services.rule_assistant import ask_assistant

app = Flask(__name__)
# Секретная строка нужна, чтобы Flask подписывал сессию
app.secret_key = os.getenv("SECRET_KEY", "dev-only-change-me")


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

        # Запоминаем результаты по факторам для помощника (без личных данных)
        session["assistant_items"] = [
            {
                "key": item["key"],
                "name": item["name"],
                "level": item["level"],
                "level_title": item["level_title"],
                "status": item["status"],
            }
            for item in risk_items
        ]

        return render_template(
            "result.html",
            data=data,
            bmi=bmi,
            bmi_category=bmi_category,
            risk_items=risk_items,
            summary=summary,
        )

    return render_template(
        "assessment.html",
        errors={},
        values={},
        choices=CHOICES,
    )


@app.route("/api/assistant", methods=["POST"])
def api_assistant():
    payload = request.get_json(silent=True) or {}
    mode = payload.get("mode")
    question = (payload.get("question") or "").strip()
    items = session.get("assistant_items")

    if not items:
        return jsonify({"error": "Сначала пройдите анкету."}), 400
    if mode not in ("explain", "plan", "chat"):
        return jsonify({"error": "Неизвестный режим."}), 400
    if mode == "chat" and not question:
        return jsonify({"error": "Введите вопрос."}), 400

    answer = ask_assistant(mode, question, items)
    return jsonify({"answer": answer})


if __name__ == "__main__":
    app.run(debug=True)