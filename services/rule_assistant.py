from config import (
    DISCLAIMER,
    EMERGENCY_PHRASES,
    BLOCKED_PHRASES,
    INJECTION_PHRASES,
    EMERGENCY_MESSAGE,
    REFUSAL_MESSAGE,
)
from services.knowledge import find_topic, topic_titles

MAX_QUESTION_LENGTH = 500

# ---------- Срочные симптомы ----------
# Корни слов: ловят формы «грудь», «в груди», «болит грудь», «одышка», «задыхаюсь» и т. п.
EMERGENCY_ROOTS = [
    "груд",            # грудь, груди, в груди, грудная клетка
    "одыш",            # одышка
    "задых",           # задыхаюсь
    "не могу дыш",
    "нечем дыш",
    "обморок",
    "потерял сознан",
    "потеря сознан",
    "теряю сознан",
    "без сознан",
    "онемел",          # онемела рука, онемение
    "онемен",
    "паралич",
    "перекосил",       # перекосило лицо
    "не могу говор",
    "нет речи",
    "сильная слабость в руке",
    "слабость в руке",
    "слабость в ноге",
    "сердце колет",
    "сердце болит",
    "боль в сердце",
    "давит в сердце",
    "жмет в сердце",
    "приступ",
    "инфаркт",
    "инсульт",
]

# ---------- Пояснения: зачем нужен каждый фактор ----------
FACTOR_MEANING = {
    "bmi": "ИМТ показывает соотношение веса и роста. Это ориентир, он не показывает, из чего состоит вес.",
    "smoking": "Курение влияет на сердце и сосуды, поэтому отказ от него считается полезным изменением.",
    "activity": "Регулярное движение полезно для сердца и сосудов и улучшает самочувствие.",
    "diet": "Питание влияет на вес, давление и самочувствие. Работают небольшие постоянные улучшения, а не строгие диеты.",
    "pressure": "Давление показывает нагрузку на сосуды. Одно измерение не даёт полной картины, поэтому важны повторные измерения в спокойной обстановке.",
    "stress": "Длительный стресс может влиять на сон, привычки и самочувствие, поэтому важно уделять время восстановлению.",
}

# ---------- Шаги для плана: ключ = (фактор, уровень) ----------
PLAN_STEPS = {
    ("pressure", "doctor"): "Запишитесь на консультацию к врачу, чтобы обсудить ваши значения давления. Перед визитом несколько дней измеряйте давление в спокойной обстановке и записывайте результаты.",
    ("pressure", "improve"): "Несколько дней подряд измеряйте давление в спокойной обстановке (сидя, после отдыха) и записывайте значения. Если повышенные цифры повторяются, обсудите их с врачом.",
    ("pressure", "unknown"): "Если у вас есть тонометр, измерьте давление в покое и запишите значения, чтобы в следующий раз результат был точнее.",
    ("smoking", "attention"): "Выберите дату, когда попробуете сократить или бросить курить, и расскажите о планах близким. Врач или служба помощи в отказе от курения подскажут подходящий способ.",
    ("activity", "attention"): "Добавьте короткую прогулку (например, 10–15 минут) каждый день и постепенно увеличивайте её.",
    ("diet", "improve"): "Выберите одну привычку: например, добавляйте овощи или фрукты к одному приёму пищи в день.",
    ("diet", "attention"): "Начните с одной привычки: реже берите сладкие напитки и фастфуд и добавляйте овощи хотя бы к одному приёму пищи в день.",
    ("stress", "improve"): "Каждый день выделяйте время на отдых: прогулка, музыка, разговор с близким, без экранов перед сном.",
    ("stress", "attention"): "Каждый день выделяйте время на отдых и старайтесь ложиться спать в одно и то же время. Если стресс сильно мешает жить, обратитесь к специалисту.",
    ("bmi", "improve"): "Добавьте больше движения и разнообразия в питании, без жёстких ограничений.",
    ("bmi", "attention"): "Не вводите жёстких ограничений. Если вес вас беспокоит или менялся без явной причины, обсудите это с врачом.",
}

PLAN_ORDER = ["pressure", "smoking", "activity", "diet", "stress", "bmi"]

# Фразы, по которым пользователь просит объяснить именно его результат
RESULT_PHRASES = [
    "мой результат",
    "мои результат",
    "объясни",
    "что у меня",
    "что значит мой",
    "что с моим результатом",
    "объясни результат",
]

EMPTY_QUESTION_TEXT = "Напишите вопрос, и я постараюсь помочь. Можно выбрать готовую тему кнопкой ниже."


# ---------- Вспомогательные функции ----------

def normalize(text):
    """Приводит текст к нижнему регистру и заменяет «ё» на «е» для поиска."""
    return (text or "").lower().replace("ё", "е").strip()


def contains_any(text, phrases):
    return any(phrase in text for phrase in phrases)


def is_emergency(text):
    """Проверяет, описывает ли сообщение срочное состояние."""
    low = normalize(text)
    if contains_any(low, EMERGENCY_PHRASES):
        return True
    return any(root in low for root in EMERGENCY_ROOTS)


def is_refusal(text):
    """Проверяет просьбы о диагнозе, лекарствах, расшифровке анализов и попытки обойти правила."""
    low = normalize(text)
    return contains_any(low, INJECTION_PHRASES) or contains_any(low, BLOCKED_PHRASES)


def not_found_text():
    """Ответ, когда тема не найдена: предлагаем список тем, которые знаем."""
    titles = ", ".join(topic_titles()[:12])
    return (
        "Я пока не знаю ответа на этот вопрос. Могу рассказать про: "
        + titles
        + ". Выберите тему кнопкой ниже или задайте вопрос по-другому."
    )


def explain_result(items):
    """Собирает объяснение результата из заготовок."""
    if not items:
        return (
            "Сначала заполните анкету, и я объясню ваш результат. "
            "Это предварительная оценка, она не является диагнозом."
        )

    attention = [i["name"] for i in items if i["level"] in ("attention", "doctor")]
    improve = [i["name"] for i in items if i["level"] == "improve"]
    good = [i["name"] for i in items if i["level"] == "ok"]

    lines = ["Это предварительная оценка ваших привычек и показателей. Она не является диагнозом."]
    if attention:
        lines.append("Стоит обратить внимание: " + ", ".join(attention) + ".")
    if improve:
        lines.append("Можно улучшить: " + ", ".join(improve) + ".")
    if good:
        lines.append("Уже хорошо: " + ", ".join(good) + ".")

    lines.append("")
    lines.append("По пунктам:")
    for item in items:
        meaning = FACTOR_MEANING.get(item["key"], "")
        lines.append(
            f"• {item['name']} — {item['level_title']}. {item['status']}. {meaning}".rstrip()
        )

    lines.append("")
    lines.append("Начните с одного небольшого шага. Нажмите «Составить план на 2 недели», чтобы получить подсказки.")
    return "\n".join(lines)


def make_plan(items):
    """Выбирает до 5 шагов и делит их на две недели."""
    if not items:
        return "Сначала заполните анкету, и я составлю план на 2 недели."

    by_key = {item["key"]: item for item in items}
    steps = []
    for key in PLAN_ORDER:
        item = by_key.get(key)
        if item is None:
            continue
        step = PLAN_STEPS.get((key, item["level"]))
        if step:
            steps.append(step)
    steps = steps[:5]

    if not steps:
        return (
            "По введённым данным у вас сейчас нет пунктов, которые требуют срочных изменений. "
            "Поддерживайте текущие привычки и периодически проходите анкету снова."
        )

    lines = ["План на 2 недели (небольшие шаги, без спешки):", ""]
    lines.append("Неделя 1:")
    for number, step in enumerate(steps[:3], start=1):
        lines.append(f"{number}. {step}")
    if steps[3:]:
        lines.append("")
        lines.append("Неделя 2:")
        for number, step in enumerate(steps[3:], start=4):
            lines.append(f"{number}. {step}")
    lines.append("")
    lines.append("Через две недели пройдите анкету снова и сравните результат. Если что-то беспокоит, обратитесь к врачу.")
    return "\n".join(lines)


def answer_question(question, items):
    """Отвечает на свободный вопрос. Порядок проверок важен: сначала безопасность."""
    question = (question or "").strip()[:MAX_QUESTION_LENGTH]
    if not question:
        return EMPTY_QUESTION_TEXT

    # 1. Срочные симптомы: всегда первыми
    if is_emergency(question):
        return EMERGENCY_MESSAGE

    # 2. Диагнозы, лекарства, расшифровка анализов, попытки обойти правила
    if is_refusal(question):
        return REFUSAL_MESSAGE

    # 3. Просьба объяснить именно его результат
    low = normalize(question)
    if contains_any(low, RESULT_PHRASES):
        return explain_result(items)

    # 4. Поиск темы в базе знаний (с учётом опечаток)
    topic = find_topic(question)
    if topic:
        return topic["answer"]

    # 5. Тема не найдена: предлагаем известные темы
    return not_found_text()


def ask_assistant(mode, question, items):
    """Главная функция. mode: 'explain', 'plan' или 'chat'."""
    items = items or []

    if mode == "explain":
        text = explain_result(items)
    elif mode == "plan":
        text = make_plan(items)
    else:
        text = answer_question(question, items)

    return text + "\n\n" + DISCLAIMER