"""
Кинопуть: изучение английского языка (A1-C2) по фрагментам фильмов и мультфильмов.

Запуск:  streamlit run app.py
"""
import json
import random
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from modules import storage
from modules.exercises import check_exercise
from modules.lessons import LEVELS, get_lesson, lessons_by_level, load_lessons
from modules.scoring import SKILL_NAMES, lesson_scores

BASE_DIR = Path(__file__).resolve().parent
CLIPS_DIR = BASE_DIR / "media" / "clips"

LEVEL_TITLES = {
    "A1": "A1 - начальный",
    "A2": "A2 - базовый",
    "B1": "B1 - средний",
    "B2": "B2 - выше среднего",
    "C1": "C1 - продвинутый",
    "C2": "C2 - профессиональный",
}
STAGES = ["watch", "guess", "reveal", "exercises", "result"]
STAGE_TITLES = {
    "watch": "1. Просмотр",
    "guess": "2. Как я понял фразу",
    "reveal": "3. Проверка и разбор",
    "exercises": "4. Упражнения",
    "result": "5. Итоги",
}

st.set_page_config(page_title="Кинопуть", page_icon="🎬", layout="centered")


@st.cache_data
def get_all_lessons():
    return load_lessons()


# ---------------------------------------------------------------- вспомогательное

def speak_button(lines, label="Озвучить голосом браузера"):
    """Кнопка, которая читает английский текст голосом браузера (SpeechSynthesis)."""
    payload = json.dumps(lines, ensure_ascii=False)
    html = f"""
    <button id="say" style="padding:8px 14px;font-size:15px;cursor:pointer">🔊 {label}</button>
    <script>
      const lines = {payload};
      document.getElementById('say').onclick = () => {{
        window.speechSynthesis.cancel();
        lines.forEach(t => {{
          const u = new SpeechSynthesisUtterance(t);
          u.lang = 'en-US'; u.rate = 0.9;
          window.speechSynthesis.speak(u);
        }});
      }};
    </script>
    """
    components.html(html, height=50)


def show_video(lesson):
    """Показывает видео из media/clips или по ссылке. Если ничего нет, объясняет, что делать."""
    video = lesson.get("video", {})
    local = CLIPS_DIR / video.get("file", "")
    if video.get("file") and local.is_file():
        st.video(str(local))
        return True
    if video.get("url"):
        st.video(video["url"])
        return True
    st.info(
        "Видео для этого урока ещё не подключено. Положите разрешённый видеофрагмент в "
        f"папку media/clips под именем {video.get('file', 'lesson.mp4')} "
        "или впишите ссылку в поле video.url файла data/lessons.json. "
        "Пока можно послушать реплики голосом браузера."
    )
    return False


def reset_lesson_state():
    for key in list(st.session_state.keys()):
        if key.startswith("lesson_"):
            del st.session_state[key]


def go(stage):
    st.session_state["lesson_stage"] = stage
    st.rerun()


# ---------------------------------------------------------------- страницы

def page_home():
    st.title("🎬 Кинопуть")
    st.subheader("Английский по фрагментам фильмов и мультфильмов, от A1 до C2")
    st.write(
        "Вы смотрите короткую сцену, сначала сами пытаетесь понять реплику, потом сверяете "
        "её с оригиналом и выполняете упражнения. Ошибка здесь часть обучения: после неё "
        "приложение объясняет, что именно могло сбить с толку."
    )
    st.markdown(
        "**Порядок работы над уроком:**\n\n"
        "1. услышал: смотрим сцену без субтитров;\n"
        "2. предположил: записываем, как поняли ключевую фразу;\n"
        "3. проверил: открываем оригинал, перевод и контекст;\n"
        "4. разобрал: лексика, грамматика, произношение, подтекст;\n"
        "5. применил: упражнения и своё предложение."
    )
    st.markdown(
        "**Оценка за урок:** 4 критерия по 0-2 балла (понимание на слух, интерпретация, "
        "лексика, применение), максимум 8. Результат одного урока не определяет "
        "официальный уровень CEFR."
    )
    st.caption("Выберите «Уроки» или «Викторина» в меню слева.")


def page_lessons():
    lessons = get_all_lessons()
    st.title("Уроки")

    level = st.selectbox("Уровень", LEVELS, format_func=lambda x: LEVEL_TITLES[x], key="pick_level")
    available = lessons_by_level(lessons, level)
    if not available:
        st.warning("Для этого уровня пока нет уроков.")
        return
    lesson = st.selectbox(
        "Урок", available,
        format_func=lambda x: f"{x['topic']}: {x['title']} ({x['kind']})",
        key="pick_lesson",
    )

    # при смене урока начинаем заново
    if st.session_state.get("lesson_id") != lesson["id"]:
        reset_lesson_state()
        st.session_state["lesson_id"] = lesson["id"]
        st.session_state["lesson_stage"] = "watch"

    stage = st.session_state["lesson_stage"]
    st.progress((STAGES.index(stage) + 1) / len(STAGES), text=STAGE_TITLES[stage])
    st.caption(lesson["suggested_source"])

    {"watch": stage_watch, "guess": stage_guess, "reveal": stage_reveal,
     "exercises": stage_exercises, "result": stage_result}[stage](lesson)


def stage_watch(lesson):
    st.subheader("Посмотрите сцену без субтитров")
    st.write(f"Тема: **{lesson['topic']}**. Постарайтесь понять, кто говорит и о чём.")
    has_video = show_video(lesson)
    if not has_video:
        speak_button([line["text"] for line in lesson["scene"]], "Послушать всю сцену")
    st.caption("Субтитры пока скрыты. Они появятся на третьем шаге.")
    if st.button("Дальше: как я понял фразу", type="primary"):
        go("guess")


def stage_guess(lesson):
    key_line = lesson["scene"][lesson["key_line"]]
    st.subheader("Как я понял эту фразу?")
    show_video(lesson)
    speak_button([key_line["text"]], "Послушать ключевую реплику")
    st.write(f"Ключевую реплику произносит: **{key_line['speaker']}**.")

    if lesson["level"] in ("A1", "A2"):
        options = [i["text"] for i in lesson["interpretations"]]
        rnd = random.Random(lesson["id"])
        rnd.shuffle(options)
        guess = st.radio("Выберите, что, по-вашему, значит фраза:", options, index=None,
                         key="lesson_guess_radio")
    else:
        guess = st.text_area("Запишите своими словами, как вы поняли реплику:",
                             key="lesson_guess_text", height=100)

    if st.button("Проверить по субтитрам", type="primary"):
        st.session_state["lesson_my_understanding"] = (guess or "").strip()
        go("reveal")


def stage_reveal(lesson):
    user_id = st.session_state["user_id"]
    key_idx = lesson["key_line"]
    key_line = lesson["scene"][key_idx]

    st.subheader("Оригинал, перевод и контекст")
    for i, line in enumerate(lesson["scene"]):
        mark = "**" if i == key_idx else ""
        st.markdown(f"{mark}{line['speaker']}: {line['text']}{mark}  \n"
                    f"<span style='color:gray'>{line['ru']}</span>", unsafe_allow_html=True)
    st.write(f"**Контекст.** {lesson['context']}")

    mine = st.session_state.get("lesson_my_understanding", "")
    st.markdown("#### Ваше понимание и варианты толкования")
    st.write(f"Вы ответили: «{mine}»" if mine else "Вы не записали своё понимание.")
    marks = {"yes": "✅ подходит", "maybe": "🤔 возможно в другом контексте", "no": "❌ не подходит"}
    for item in lesson["interpretations"]:
        st.markdown(f"- {marks[item['fits']]}: **{item['text']}**. {item['note']}")

    st.markdown("#### Разбор")
    for block in lesson["analysis"]:
        st.markdown(f"**{block['title']}.** {block['text']}")

    st.markdown("#### Выражения урока")
    for i, v in enumerate(lesson["vocabulary"]):
        c1, c2 = st.columns([4, 1])
        c1.markdown(f"**{v['expr']}**: {v['ru']}  \n*{v['example']}*")
        if c2.button("В словарь", key=f"lesson_addv_{i}"):
            new = storage.add_vocab(user_id, v["expr"], v["ru"], v["example"], lesson["id"])
            st.toast("Добавлено в словарь" if new else "Уже есть в словаре")

    if st.button("К упражнениям", type="primary"):
        go("exercises")


def render_exercise(ex, lesson_id):
    """Рисует одно упражнение внутри формы и возвращает введённый ответ."""
    k = f"lesson_ex_{lesson_id}_{ex['id']}"
    t = ex["type"]
    st.markdown(f"**{ex['prompt']}**")
    if ex.get("hint"):
        st.caption(f"Подсказка: {ex['hint']}")

    if t == "choice":
        return st.radio("Ответ", ex["options"], index=None, key=k, label_visibility="collapsed")
    if t == "truefalse":
        value = st.radio("Ответ", ["True", "False"], index=None, key=k, label_visibility="collapsed")
        return None if value is None else value == "True"
    if t == "fill":
        return st.text_input("Ответ", key=k, label_visibility="collapsed")
    if t == "order":
        shuffled = list(ex["items"])
        random.Random(lesson_id + ex["id"]).shuffle(shuffled)
        picks = []
        for i in range(len(ex["items"])):
            picks.append(st.selectbox(f"Позиция {i + 1}", shuffled, index=None, key=f"{k}_{i}"))
        if None in picks or len(set(picks)) != len(picks):
            return None
        return picks
    if t == "open":
        return st.text_area("Ответ", key=k, height=100, label_visibility="collapsed")
    if t == "selfcheck":
        text = st.text_area("Ваш текст", key=k, height=120)
        st.caption("Оцените себя честно: отметьте только то, что действительно выполнено.")
        marks = [st.checkbox(c, key=f"{k}_c{i}") for i, c in enumerate(ex["criteria"])]
        return marks if text.strip() else [False] * len(marks)
    return None


def stage_exercises(lesson):
    st.subheader("Упражнения")
    with st.form("exercise_form"):
        answers = {}
        for ex in lesson["exercises"]:
            answers[ex["id"]] = render_exercise(ex, lesson["id"])
            st.divider()
        submitted = st.form_submit_button("Завершить урок", type="primary")

    if submitted:
        results = {ex["id"]: check_exercise(ex, answers[ex["id"]]) for ex in lesson["exercises"]}
        fractions = {eid: r["fraction"] for eid, r in results.items()}
        scores = lesson_scores(lesson["exercises"], fractions)
        storage.save_attempt(
            st.session_state["user_id"], lesson["id"], lesson["level"],
            st.session_state.get("lesson_my_understanding", ""), scores,
        )
        st.session_state["lesson_results"] = results
        st.session_state["lesson_scores"] = scores
        go("result")


def stage_result(lesson):
    scores = st.session_state["lesson_scores"]
    results = st.session_state["lesson_results"]

    st.subheader("Итоги урока")
    st.metric("Общий результат", f"{scores['total']} из {scores['max']}")
    for skill, pts in scores["skills"].items():
        st.progress(pts / 2, text=f"{SKILL_NAMES[skill]}: {pts} из 2")

    st.markdown("#### Разбор ответов")
    for ex in lesson["exercises"]:
        r = results[ex["id"]]
        icon = "✅" if r["correct"] else ("🟡" if r["fraction"] > 0 else "❌")
        st.markdown(f"{icon} **{ex['prompt']}**  \n{r['feedback']}")

    st.caption("Баллы показывают, что стоит повторить. Это не оценка официального уровня CEFR.")
    c1, c2 = st.columns(2)
    if c1.button("Пройти урок заново"):
        reset_lesson_state()
        st.session_state["lesson_id"] = lesson["id"]
        go("watch")
    if c2.button("К списку уроков"):
        reset_lesson_state()
        st.rerun()


def page_quiz():
    lessons = get_all_lessons()
    st.title("Викторина")
    level = st.selectbox("Уровень", LEVELS, format_func=lambda x: LEVEL_TITLES[x], key="quiz_level")
    upto = LEVELS.index(level)

    pool = []
    for les in lessons:
        if LEVELS.index(les["level"]) <= upto:
            pool.extend((les["id"], q) for q in les["quiz"])

    new_quiz = st.button("Новая викторина")
    if new_quiz or st.session_state.get("quiz_for") != level:
        st.session_state["quiz_for"] = level
        st.session_state["quiz_items"] = random.sample(pool, min(8, len(pool)))
        st.session_state.pop("quiz_done", None)
        for key in [k for k in st.session_state if k.startswith("quiz_q_")]:
            del st.session_state[key]

    items = st.session_state["quiz_items"]
    st.caption(f"Вопросов: {len(items)} (из уроков уровней A1-{level})")

    with st.form("quiz_form"):
        answers = []
        for i, (_, q) in enumerate(items):
            st.markdown(f"**{i + 1}. {q['q']}**")
            answers.append(st.radio("Ответ", q["options"], index=None, key=f"quiz_q_{i}",
                                    label_visibility="collapsed"))
        submitted = st.form_submit_button("Проверить", type="primary")

    if submitted:
        correct = sum(1 for a, (_, q) in zip(answers, items) if a == q["answer"])
        storage.save_quiz(st.session_state["user_id"], level, correct, len(items))
        st.session_state["quiz_done"] = (correct, answers)

    if "quiz_done" in st.session_state:
        correct, answers = st.session_state["quiz_done"]
        st.success(f"Результат: {correct} из {len(items)}")
        for a, (_, q) in zip(answers, items):
            icon = "✅" if a == q["answer"] else "❌"
            st.markdown(f"{icon} **{q['q']}** Правильный ответ: {q['answer']}. {q['explanation']}")


def page_vocab():
    st.title("Мой словарь")
    user_id = st.session_state["user_id"]
    items = storage.list_vocab(user_id)
    if not items:
        st.info("Словарь пока пуст. Добавляйте выражения кнопкой «В словарь» на шаге разбора.")
        return
    st.caption("Коробка 0 это новое выражение, 5 это хорошо выученное. Сначала идут самые слабые.")
    for v in items:
        with st.expander(f"{v['expr']}  (коробка {v['box']})"):
            st.write(f"{v['ru']}")
            st.write(f"*{v['example']}*")
            c1, c2, c3 = st.columns(3)
            if c1.button("Знал", key=f"v_ok_{v['id']}"):
                storage.review_vocab(v["id"], True)
                st.rerun()
            if c2.button("Не знал", key=f"v_no_{v['id']}"):
                storage.review_vocab(v["id"], False)
                st.rerun()
            if c3.button("Удалить", key=f"v_del_{v['id']}"):
                storage.delete_vocab(v["id"])
                st.rerun()


def page_history():
    st.title("История результатов")
    user_id = st.session_state["user_id"]
    attempts = storage.list_attempts(user_id)
    if not attempts:
        st.info("Пока нет пройденных уроков.")
    else:
        rows = [{
            "Дата": a["created_at"], "Уровень": a["level"], "Урок": a["lesson_id"],
            "Слух": a["listening"], "Интерпретация": a["interpretation"],
            "Лексика": a["vocabulary"], "Применение": a["application"],
            "Итого": f"{a['total']} из {a['max_total']}",
        } for a in attempts]
        st.dataframe(rows, use_container_width=True, hide_index=True)
    quizzes = storage.list_quizzes(user_id)
    if quizzes:
        st.markdown("#### Викторины")
        st.dataframe([{"Дата": q["created_at"], "Уровень": q["level"],
                       "Результат": f"{q['correct']} из {q['total']}"} for q in quizzes],
                     use_container_width=True, hide_index=True)


# ---------------------------------------------------------------- запуск

def main():
    storage.init_db()
    with st.sidebar:
        st.header("🎬 Кинопуть")
        name = st.text_input("Ваше имя", value="Гость")
        page = st.radio("Раздел", ["Главная", "Уроки", "Викторина", "Мой словарь", "История"])
    st.session_state["user_id"] = storage.get_or_create_user(name)

    {"Главная": page_home, "Уроки": page_lessons, "Викторина": page_quiz,
     "Мой словарь": page_vocab, "История": page_history}[page]()


main()
