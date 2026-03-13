import streamlit as st
from datetime import date
import re
from utils.auth import require_auth, logout
from utils.db import (
    get_profile, get_latest_plan, log_workout,
    get_workout_log_by_date,
)
from utils.video_library import get_watch_url

st.set_page_config(page_title="Today's Workout — FitCoach AI", page_icon="🏋️", layout="wide")
require_auth()

user_id = st.session_state.user_id
profile = st.session_state.get("profile") or get_profile(user_id)
today   = date.today().isoformat()

with st.sidebar:
    name = profile.get("name", st.session_state.username) if profile else st.session_state.username
    st.markdown(f"### 👋 {name}")
    selected_date = st.date_input("Select date", value=date.today())
    today = selected_date.isoformat()
    if st.button("Log out"):
        logout()

if not profile:
    st.warning("Please complete your profile first.")
    st.page_link("pages/1_Onboarding.py", label="➡️ Complete Profile")
    st.stop()

plan = get_latest_plan(user_id, "combined")
existing_log = get_workout_log_by_date(user_id, today)

st.title(f"🏋️ Workout — {today}")


# ─── Parse exercises from plan for today's weekday ────────────────────────────
def extract_day_section(plan_text: str, day: str) -> str:
    """Extract the plan section for a given weekday."""
    # Try to find the day's section
    pattern = re.compile(
        rf"(#{1,3}[^\n]*{day}[^\n]*\n)(.*?)(?=\n#{1,3}\s|\Z)",
        re.IGNORECASE | re.DOTALL,
    )
    m = pattern.search(plan_text)
    if m:
        return m.group(0)
    return ""


def parse_exercises_from_section(section: str) -> list[str]:
    """Extract exercise names from markdown table or bullet list."""
    exercises = []
    # Table rows: | Exercise name | ...
    table_pattern = re.compile(r"\|\s*([A-Za-z][A-Za-z\s/()-]{2,40})\s*\|")
    for match in table_pattern.finditer(section):
        name = match.group(1).strip()
        if name.lower() not in ("exercise", "sets x reps", "rest", "coaching note", "---"):
            exercises.append(name)
    # Bullet list fallback
    if not exercises:
        bullet_pattern = re.compile(r"^[\-\*]\s+([A-Za-z][A-Za-z\s/()-]{2,40})", re.MULTILINE)
        for match in bullet_pattern.finditer(section):
            exercises.append(match.group(1).strip())
    return list(dict.fromkeys(exercises))  # deduplicate preserving order


# ─── Show today's plan section ────────────────────────────────────────────────
weekday = selected_date.strftime("%A")
day_section = ""
if plan:
    day_section = extract_day_section(plan["content"], weekday)

if day_section:
    with st.expander(f"📋 Plan for {weekday}", expanded=True):
        st.markdown(day_section)
elif plan:
    st.info(f"No specific plan found for {weekday}. This may be a rest day.")
else:
    st.warning("No plan generated yet.")
    st.page_link("pages/1_Onboarding.py", label="→ Generate my plan")

st.divider()


# ─── Session info ─────────────────────────────────────────────────────────────
if existing_log:
    st.success(f"✅ Workout already logged for {today}")
    st.markdown(f"**Session goal:** {existing_log.get('session_goal', '—')}")
    st.markdown(f"**Energy:** {'⭐' * (existing_log.get('energy_level') or 0)}")
    if existing_log.get("notes"):
        st.markdown(f"**Notes:** {existing_log['notes']}")
    exercises = existing_log.get("exercises_json", [])
    if exercises:
        st.markdown("**Logged exercises:**")
        for ex in exercises:
            st.write(f"- **{ex.get('name')}** — {ex.get('sets')} sets × {ex.get('reps')} reps @ {ex.get('weight', 0)} kg  |  Notes: {ex.get('notes', '')}")
    if st.button("Edit this log"):
        st.session_state.editing_log = True
        st.rerun()
    if not st.session_state.get("editing_log"):
        st.stop()


# ─── Exercise video embeds ────────────────────────────────────────────────────
if day_section:
    exercises_in_plan = parse_exercises_from_section(day_section)
    if exercises_in_plan:
        st.subheader("🎬 Exercise Videos")
        video_cols = st.columns(min(3, len(exercises_in_plan)))
        shown = 0
        for ex in exercises_in_plan:
            url = get_watch_url(ex)
            if url and shown < 6:
                with video_cols[shown % 3]:
                    st.markdown(f"**{ex}**")
                    st.video(url)
                shown += 1
        st.divider()


# ─── Log workout form ─────────────────────────────────────────────────────────
st.subheader("📝 Log This Session")

with st.form("workout_log_form"):
    day_name    = st.text_input("Day / Session name", value=weekday)
    session_goal = st.text_input(
        "Session goal",
        value=re.search(r"goal[:\s]+(.+)", day_section, re.IGNORECASE).group(1).strip()
              if day_section and re.search(r"goal[:\s]+(.+)", day_section, re.IGNORECASE)
              else "",
        placeholder="e.g. Push day — chest & shoulders",
    )
    energy = st.slider("Energy level today", 1, 5, 3,
                       help="1 = exhausted, 5 = feeling great")

    st.markdown("#### Exercises")
    st.caption("Add each exercise you performed.")

    num_exercises = st.number_input("Number of exercises", 1, 20,
                                    value=min(len(parse_exercises_from_section(day_section)) or 5, 10),
                                    step=1)
    exercise_data = []
    default_names = parse_exercises_from_section(day_section)

    for i in range(int(num_exercises)):
        st.markdown(f"**Exercise {i+1}**")
        c1, c2, c3, c4 = st.columns([3, 1, 1, 1])
        default_name = default_names[i] if i < len(default_names) else ""
        ex_name   = c1.text_input("Exercise", value=default_name, key=f"ex_name_{i}")
        ex_sets   = c2.number_input("Sets", 1, 10, 3, key=f"ex_sets_{i}")
        ex_reps   = c3.text_input("Reps", value="10", key=f"ex_reps_{i}")
        ex_weight = c4.number_input("kg", 0.0, 500.0, 0.0, step=2.5, key=f"ex_weight_{i}")
        ex_notes  = st.text_input("Notes (optional)", key=f"ex_notes_{i}",
                                  placeholder="e.g. felt strong, left knee twinge")
        exercise_data.append({
            "name": ex_name, "sets": int(ex_sets),
            "reps": ex_reps, "weight": float(ex_weight),
            "notes": ex_notes,
        })

    notes = st.text_area("Session notes", placeholder="How did it go overall? Any pain, PRs, observations...")
    submitted = st.form_submit_button("💾 Save Workout", type="primary")

if submitted:
    filtered = [e for e in exercise_data if e["name"].strip()]
    if not filtered:
        st.error("Please enter at least one exercise.")
    else:
        log_workout(
            user_id=user_id,
            date=today,
            day_name=day_name,
            session_goal=session_goal,
            exercises=filtered,
            notes=notes,
            energy_level=energy,
        )
        st.session_state.pop("editing_log", None)
        st.success("Workout logged! 🎉")
        st.balloons()
        st.rerun()
