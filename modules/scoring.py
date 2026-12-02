SKILL_NAMES = {
    "listening": "Понимание на слух",
    "interpretation": "Интерпретация фразы",
    "vocabulary": "Работа с лексикой",
    "application": "Применение",
}

def points_from_fraction(fraction):
    if fraction >= 0.8:
        return 2
    if fraction >= 0.4:
        return 1
    return 0

def lesson_scores(exercises, fractions):
    by_skill = {s: [] for s in SKILL_NAMES}
    for ex in exercises:
        by_skill[ex["skill"]].append(fractions.get(ex["id"], 0.0))
    skills = {}
    for skill, values in by_skill.items():
        if values:
            skills[skill] = points_from_fraction(sum(values) / len(values))
    return {"skills": skills, "total": sum(skills.values()), "max": 2 * len(skills)}
