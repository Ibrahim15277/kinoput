"""Загрузка и проверка учебных данных из lessons.json."""
import json
from pathlib import Path

LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"]
SKILLS = ["listening", "interpretation", "vocabulary", "application"]
EXERCISE_TYPES = {"choice", "truefalse", "fill", "order", "open", "selfcheck"}

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "lessons.json"


def load_lessons(path=DATA_FILE):
    """Читает файл с уроками и возвращает список уроков."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data["lessons"]


def lessons_by_level(lessons, level):
    return [x for x in lessons if x["level"] == level]


def get_lesson(lessons, lesson_id):
    for x in lessons:
        if x["id"] == lesson_id:
            return x
    raise KeyError(lesson_id)


def validate_lesson(lesson):
    """Возвращает список ошибок в описании урока (пустой список = всё хорошо)."""
    errors = []
    lid = lesson.get("id", "?")
    for key in ("id", "level", "topic", "title", "scene", "key_line", "context",
                "interpretations", "exercises", "vocabulary", "quiz"):
        if key not in lesson:
            errors.append(f"{lid}: нет поля {key}")
    if errors:
        return errors
    if lesson["level"] not in LEVELS:
        errors.append(f"{lid}: неизвестный уровень {lesson['level']}")
    if not 0 <= lesson["key_line"] < len(lesson["scene"]):
        errors.append(f"{lid}: key_line вне диапазона")

    ids = set()
    skills = set()
    for ex in lesson["exercises"]:
        eid = ex.get("id", "?")
        if eid in ids:
            errors.append(f"{lid}/{eid}: повторяющийся id")
        ids.add(eid)
        if ex.get("type") not in EXERCISE_TYPES:
            errors.append(f"{lid}/{eid}: неизвестный тип {ex.get('type')}")
            continue
        if ex.get("skill") not in SKILLS:
            errors.append(f"{lid}/{eid}: неизвестный навык {ex.get('skill')}")
        skills.add(ex.get("skill"))
        t = ex["type"]
        if t == "choice":
            if ex.get("answer") not in ex.get("options", []):
                errors.append(f"{lid}/{eid}: ответ не входит в options")
        elif t == "truefalse":
            if not isinstance(ex.get("answer"), bool):
                errors.append(f"{lid}/{eid}: answer должен быть true/false")
        elif t == "fill":
            if not ex.get("accepted"):
                errors.append(f"{lid}/{eid}: нет accepted")
        elif t == "order":
            if len(ex.get("items", [])) < 2:
                errors.append(f"{lid}/{eid}: мало items")
        elif t == "open":
            if "groups" not in ex or "min_words" not in ex:
                errors.append(f"{lid}/{eid}: нужны groups и min_words")
        elif t == "selfcheck":
            if not ex.get("criteria"):
                errors.append(f"{lid}/{eid}: нет criteria")
    missing = set(SKILLS) - skills
    if missing:
        errors.append(f"{lid}: нет упражнений для навыков {sorted(missing)}")

    for q in lesson["quiz"]:
        if q.get("answer") not in q.get("options", []):
            errors.append(f"{lid}: в викторине ответ не входит в options ({q.get('q')})")
    return errors
