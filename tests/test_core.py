import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from modules import storage
from modules.exercises import check_exercise, normalize
from modules.lessons import LEVELS, load_lessons, validate_lesson
from modules.scoring import lesson_scores, points_from_fraction

LESSONS = load_lessons()


def correct_answer(ex):
    t = ex["type"]
    if t in ("choice", "truefalse"):
        return ex["answer"]
    if t == "fill":
        return ex["accepted"][0]
    if t == "order":
        return list(ex["items"])
    if t == "open":
        return ex["model_answer"] + " " + " ".join(g[0] for g in ex["groups"]) + " " + "слово " * ex["min_words"]
    if t == "selfcheck":
        return [True] * len(ex["criteria"])


def test_all_levels_present():
    assert [x["level"] for x in LESSONS] == LEVELS


@pytest.mark.parametrize("lesson", LESSONS, ids=lambda x: x["id"])
def test_lesson_valid(lesson):
    assert validate_lesson(lesson) == []


@pytest.mark.parametrize("lesson", LESSONS, ids=lambda x: x["id"])
def test_perfect_answers_give_max(lesson):
    fractions = {}
    for ex in lesson["exercises"]:
        r = check_exercise(ex, correct_answer(ex))
        assert r["fraction"] == 1.0, (lesson["id"], ex["id"], r)
        fractions[ex["id"]] = r["fraction"]
    scores = lesson_scores(lesson["exercises"], fractions)
    assert scores["total"] == 8 and scores["max"] == 8


@pytest.mark.parametrize("lesson", LESSONS, ids=lambda x: x["id"])
def test_empty_answers_give_zero(lesson):
    fractions = {ex["id"]: check_exercise(ex, None)["fraction"] for ex in lesson["exercises"]}
    assert lesson_scores(lesson["exercises"], fractions)["total"] == 0


def test_normalize():
    assert normalize("  It’s   UP to you! ") == "it's up to you"


def test_fill_ignores_case_and_punctuation():
    ex = {"type": "fill", "accepted": ["name"], "explanation": ""}
    assert check_exercise(ex, " Name. ")["correct"]
    assert not check_exercise(ex, "nam")["correct"]


def test_truefalse_false_answer():
    ex = {"type": "truefalse", "answer": False, "explanation": ""}
    assert check_exercise(ex, False)["correct"]
    assert not check_exercise(ex, True)["correct"]
    assert not check_exercise(ex, None)["correct"]


def test_order_partial():
    ex = {"type": "order", "items": ["a", "b", "c", "d"], "explanation": ""}
    r = check_exercise(ex, ["a", "b", "d", "c"])
    assert r["fraction"] == 0.5 and not r["correct"]


def test_open_needs_min_words_and_keywords():
    ex = {"type": "open", "groups": [["my name is"]], "min_words": 4,
          "model_answer": "My name is Tom.", "explanation": ""}
    assert check_exercise(ex, "My name is Ibrahim")["correct"]
    assert check_exercise(ex, "My name is")["fraction"] == 0.0   # слишком коротко
    assert check_exercise(ex, "I am a student here")["fraction"] == 0.0  # нет выражения


def test_points_thresholds():
    assert [points_from_fraction(x) for x in (0, 0.39, 0.4, 0.79, 0.8, 1)] == [0, 0, 1, 1, 2, 2]


def test_storage_roundtrip(tmp_path):
    db = tmp_path / "t.db"
    storage.init_db(db)
    uid = storage.get_or_create_user("Тест", db)
    assert storage.get_or_create_user("Тест", db) == uid
    scores = {"skills": {"listening": 2, "interpretation": 1, "vocabulary": 0, "application": 2},
              "total": 5, "max": 8}
    storage.save_attempt(uid, "a1-01", "A1", "моё понимание", scores, db)
    rows = storage.list_attempts(uid, db)
    assert len(rows) == 1 and rows[0]["total"] == 5 and rows[0]["max_total"] == 8

    assert storage.add_vocab(uid, "Fair enough", "Резонно", "Fair enough.", "b2-01", db) is True
    assert storage.add_vocab(uid, "Fair enough", "Резонно", "Fair enough.", "b2-01", db) is False
    vid = storage.list_vocab(uid, db)[0]["id"]
    storage.review_vocab(vid, True, db)
    storage.review_vocab(vid, True, db)
    assert storage.list_vocab(uid, db)[0]["box"] == 2
    storage.review_vocab(vid, False, db)
    assert storage.list_vocab(uid, db)[0]["box"] == 0
    storage.delete_vocab(vid, db)
    assert storage.list_vocab(uid, db) == []

    storage.save_quiz(uid, "B1", 6, 8, db)
    assert storage.list_quizzes(uid, db)[0]["correct"] == 6


def test_users_are_separate(tmp_path):
    db = tmp_path / "t.db"
    storage.init_db(db)
    a, b = storage.get_or_create_user("A", db), storage.get_or_create_user("B", db)
    storage.add_vocab(a, "x", "y", "z", "l", db)
    assert storage.list_vocab(b, db) == []
