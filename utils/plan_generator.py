from utils.claude_client import chat
from utils.db import save_plan


SYSTEM_PROMPT = """You are an expert personal trainer and nutrition coach.
Generate a complete, evidence-based, personalised fitness program.
Always check injuries before prescribing any exercise.
Flag substitutions clearly with the reason using ⚠️.
Format output in clean markdown with tables for workout sets.
Be specific — no vague advice. Use real exercise names, sets, reps, rest periods."""


def _build_prompt(profile: dict) -> str:
    goals = profile.get("goals", [])
    if isinstance(goals, list):
        goals_str = ", ".join(goals)
    else:
        goals_str = str(goals)

    injuries = profile.get("injuries", [])
    if isinstance(injuries, list):
        injuries_str = ", ".join(injuries) if injuries else "None"
    else:
        injuries_str = str(injuries) or "None"

    equipment = profile.get("equipment", [])
    if isinstance(equipment, list):
        equipment_str = ", ".join(equipment)
    else:
        equipment_str = str(equipment)

    supplements = profile.get("supplements", [])
    if isinstance(supplements, list):
        supplements_str = ", ".join(supplements) if supplements else "None"
    else:
        supplements_str = str(supplements) or "None"

    name = profile.get("name", "Client")
    age = profile.get("age", "N/A")
    sex = profile.get("sex", "N/A")
    height = profile.get("height_cm", "N/A")
    weight = profile.get("weight_kg", "N/A")
    bf = profile.get("body_fat_pct")
    bf_str = f"{bf}%" if bf else "Not provided"
    target_weight = profile.get("target_weight_kg")
    timeline = profile.get("timeline_weeks")
    medical = profile.get("medical_conditions") or "None"
    experience = profile.get("experience_level", "N/A")
    sessions = profile.get("sessions_per_week", "N/A")
    session_len = profile.get("session_length_mins", "N/A")
    style = profile.get("preferred_style", "N/A")
    diet = profile.get("diet_type", "N/A")
    meals = profile.get("meals_per_day", "N/A")
    allergies = profile.get("food_allergies") or "None"
    sleep = profile.get("sleep_hours", "N/A")
    stress = profile.get("stress_level", "N/A")
    activity = profile.get("activity_level", "N/A")

    target_str = f"{target_weight}kg" if target_weight else "Not specified"
    timeline_str = f"{timeline} weeks" if timeline else "Not specified"

    return f"""Create a complete personalised fitness program for this client.

CLIENT PROFILE:
- Name: {name}
- Age: {age} | Sex: {sex} | Height: {height}cm | Weight: {weight}kg | Body fat: {bf_str}
- Goals (priority order): {goals_str}
- Target weight: {target_str} | Timeline: {timeline_str}
- Injuries/Limitations: {injuries_str}
- Medical notes: {medical}
- Experience: {experience}
- Training: {sessions} days/week, {session_len} mins/session, style: {style}
- Equipment: {equipment_str}
- Diet: {diet}, {meals} meals/day | Allergies: {allergies}
- Sleep: {sleep}hrs/night | Stress: {stress} | Activity outside gym: {activity}
- Supplements: {supplements_str}

Generate ALL of the following sections:

## 1. WEEKLY TRAINING SPLIT
Recommend the best split for this person with a clear reason (PPL, Upper/Lower, Full Body, etc.)
State which days are training days and which are rest/active recovery.

## 2. FULL WEEKLY WORKOUT PLAN
For EACH training day provide:
- **Day name & Session goal**
- Warm-up (exercise, sets, reps, coaching cues)
- Main sets as a markdown table: | Exercise | Sets x Reps | Rest | Coaching Note |
- Cool-down
- ⚠️ Flag ANY substitution with reason related to injuries

## 3. NUTRITION PLAN
- TDEE calculation + daily calorie target
- Macro breakdown in grams (protein / carbs / fat)
- 3 full sample meal plans showing breakfast, lunch, dinner, snacks
- Supplement recommendations with exact timing
- Note any diet restrictions from the profile

## 4. RECOVERY PROTOCOL
- Sleep optimisation recommendations
- Stress management strategies specific to their situation
- Deload week guidelines (when and how)
- Any injury management advice

Be thorough, specific, and safe. This plan will be followed by a real person."""


def generate_plan(user_id: int, profile: dict) -> str:
    """Generate combined workout + nutrition plan. Saves to DB and returns markdown."""
    prompt = _build_prompt(profile)
    content = chat(
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt}],
        model="claude-sonnet-4-6",
        max_tokens=8000,
    )
    save_plan(user_id, "combined", content)
    return content
