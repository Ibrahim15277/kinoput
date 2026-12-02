"""Проверка упражнений. Каждая функция возвращает долю верного от 0 до 1."""
import re


def normalize(text):
    """Приводит строку к простому виду: регистр, апострофы, лишние знаки и пробелы."""
    text = str(text).casefold()
    text = text.replace("’", "'").replace("‘", "'")
    text = re.sub(r"[^\w\s']", " ", text, flags=re.UNICODE)
    return " ".join(text.split())


def count_words(text):
    return len(normalize(text).split())


def check_exercise(ex, answer):
    t = ex["type"]
    if t == "choice":
        ok = answer == ex["answer"]
        return _result(1.0 if ok else 0.0, ex, f"Правильный ответ: {ex['answer']}")

    if t == "truefalse":
        ok = answer is not None and bool(answer) == ex["answer"]
        right = "True (верно)" if ex["answer"] else "False (неверно)"
        return _result(1.0 if ok else 0.0, ex, f"Правильный ответ: {right}")

    if t == "fill":
        given = normalize(answer or "")
        ok = given in [normalize(a) for a in ex["accepted"]]
        return _result(1.0 if ok else 0.0, ex, f"Правильный ответ: {ex['accepted'][0]}")

    if t == "order":
        correct = ex["items"]
        given = list(answer or [])
        if len(given) != len(correct):
            return _result(0.0, ex, "Порядок не задан.")
        hits = sum(1 for g, c in zip(given, correct) if g == c)
        return _result(hits / len(correct), ex, "Верный порядок: " + " > ".join(correct))

    if t == "open":
        text = (answer or "").strip()
        if count_words(text) < ex["min_words"]:
            return _result(0.0, ex, f"Ответ слишком короткий (нужно от {ex['min_words']} слов). "
                                    f"Образец: {ex['model_answer']}")
        norm = normalize(text)
        groups = ex["groups"]
        hit = sum(1 for g in groups if any(normalize(w) in norm for w in g))
        frac = hit / len(groups) if groups else 1.0
        return _result(frac, ex, f"Образец: {ex['model_answer']}")

    if t == "selfcheck":
        # answer: список из True/False по каждому критерию
        marks = list(answer or [])
        total = len(ex["criteria"])
        hit = sum(1 for m in marks[:total] if m)
        return _result(hit / total, ex, f"Образец: {ex['model_answer']}")

    raise ValueError(f"Неизвестный тип упражнения: {t}")


def _result(fraction, ex, tail):
    correct = fraction >= 0.999
    base = ex.get("explanation", "")
    if correct:
        feedback = "Верно! " + base
    elif fraction > 0:
        feedback = "Частично верно. " + base + " " + tail
    else:
        feedback = "Пока не так. " + base + " " + tail
    return {"fraction": fraction, "correct": correct, "feedback": feedback.strip()}
