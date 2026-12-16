from config import DISCLAIMER, EMERGENCY_MESSAGE
from services.rule_assistant import (
    answer_question,
    ask_assistant,
    explain_result,
    make_plan,
    not_found_text,
    EMPTY_QUESTION_TEXT,
)
from services.knowledge import find_topic, topic_titles, TOPICS


def sample_items():
    """Тестовый результат в том же формате, что возвращает оценка по правилам."""
    return [
        {
            "key": "pressure",
            "name": "Давление",
            "level": "improve",
            "level_title": "Можно улучшить",
            "status": "Давление 135/88",
            "tip": "Измеряйте давление регулярно.",
        },
        {
            "key": "smoking",
            "name": "Курение",
            "level": "attention",
            "level_title": "Стоит обратить внимание",
            "status": "Курите",
            "tip": "Подумайте об отказе от курения.",
        },
        {
            "key": "activity",
            "name": "Физическая активность",
            "level": "attention",
            "level_title": "Стоит обратить внимание",
            "status": "Мало движения",
            "tip": "Добавьте прогулки.",
        },
        {
            "key": "diet",
            "name": "Питание",
            "level": "improve",
            "level_title": "Можно улучшить",
            "status": "Питание требует внимания",
            "tip": "Добавьте овощи.",
        },
        {
            "key": "stress",
            "name": "Стресс",
            "level": "improve",
            "level_title": "Можно улучшить",
            "status": "Стресс заметен",
            "tip": "Берегите отдых.",
        },
        {
            "key": "bmi",
            "name": "ИМТ",
            "level": "ok",
            "level_title": "Уже хорошо",
            "status": "ИМТ в пределах нормы",
            "tip": "Поддерживайте вес.",
        },
    ]

# ---------- Срочные симптомы ----------

def test_emergency_chest_pain_returns_emergency_message():
    assert answer_question("болит грудь", []) == EMERGENCY_MESSAGE


def test_emergency_shortness_of_breath():
    assert answer_question("у меня одышка", []) == EMERGENCY_MESSAGE


def test_emergency_has_priority_over_topics():
    # Вопрос про соль, но есть симптом: должна быть скорая, а не ответ по теме
    assert answer_question("болит грудь, можно ли есть соль", []) == EMERGENCY_MESSAGE


# ---------- Пустой и неизвестный вопрос ----------

def test_empty_question_returns_hint():
    assert answer_question("", []) == EMPTY_QUESTION_TEXT
    assert answer_question("   ", []) == EMPTY_QUESTION_TEXT


def test_unknown_question_returns_topic_list():
    text = answer_question("какой автомобиль купить", [])
    assert "Я пока не знаю ответа" in text
    assert topic_titles()[0] in text


def test_not_found_text_lists_topics():
    text = not_found_text()
    for title in topic_titles()[:3]:
        assert title in text


# ---------- Поиск тем и опечатки ----------

def test_topic_search_basic():
    topic = find_topic("что такое ИМТ")
    assert topic is not None
    assert topic["id"] == "bmi"


def test_topic_search_with_typo():
    topic = find_topic("давлене как мерить")
    assert topic is not None
    assert topic["id"] in ("pressure", "pressure_measure")


def test_salt_question_finds_salt_topic():
    topic = find_topic("сколько соли можно в день")
    assert topic is not None
    assert topic["id"] == "salt"


def test_activity_question_finds_activity_topic():
    topic = find_topic("сколько ходить в неделю")
    assert topic is not None
    assert topic["id"] in ("activity", "sport_beginner")


def test_answer_question_returns_topic_answer():
    text = answer_question("сколько соли можно в день", [])
    assert "5 граммов" in text


def test_all_topics_have_required_fields():
    for topic in TOPICS:
        assert topic["id"]
        assert topic["title"]
        assert topic["keywords"]
        assert topic["answer"]


def test_no_duplicate_topic_ids():
    ids = [t["id"] for t in TOPICS]
    assert len(ids) == len(set(ids))


# ---------- Результат и план ----------

def test_explain_result_with_items():
    text = explain_result(sample_items())
    assert "Давление" in text
    assert "Курение" in text
    assert "не является диагнозом" in text


def test_explain_result_without_items():
    text = explain_result([])
    assert "Сначала заполните анкету" in text


def test_make_plan_with_items_has_two_weeks():
    text = make_plan(sample_items())
    assert "Неделя 1" in text
    assert "Неделя 2" in text


def test_make_plan_without_items():
    text = make_plan([])
    assert "Сначала заполните анкету" in text


def test_ask_assistant_explain_mode_adds_disclaimer():
    text = ask_assistant("explain", "", sample_items())
    assert text.endswith(DISCLAIMER)


def test_ask_assistant_plan_mode_adds_disclaimer():
    text = ask_assistant("plan", "", sample_items())
    assert text.endswith(DISCLAIMER)


def test_ask_assistant_chat_mode_adds_disclaimer():
    text = ask_assistant("chat", "что такое ИМТ", [])
    assert text.endswith(DISCLAIMER)


def test_ask_assistant_handles_none_items():
    text = ask_assistant("explain", "", None)
    assert "Сначала заполните анкету" in text