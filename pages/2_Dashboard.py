import streamlit as st
from datetime import date, timedelta
import re
from utils.auth import require_auth, logout
from utils.db import (
    get_profile, get_latest_plan, get_workout_logs,
    get_metrics, get_workout_streak,
)

st.set_page_config(page_title="Dashboard — FitCoach AI", page_icon="📊", layout="wide")
require_auth()

user_id = st.session_state.user_id
profile = st.session_state.get("profile") or get_profile(user_id)


# ─── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    name = profile.get("name", st.session_state.username) if profile else st.session_state.username
    st.markdown(f"### 👋 {name}")
    if st.button("Log out"):
        logout()


# ─── No profile guard ─────────────────────────────────────────────────────────
if not profile:
    st.warning("Please complete your profile first.")
    st.page_link("pages/1_Onboarding.py", label="➡️ Complete Profile")
    st.stop()


# ─── Helper: parse weekly split from plan ─────────────────────────────────────
def extract_split_days(plan_content: str) -> list[dict]:
    """Try to parse day/session pairs from the plan markdown."""
    days = []
    # Look for patterns like "Day 1", "Monday", "Push Day", etc.
    pattern = re.compile(
        r"(?:#{1,3}[^#\n]*(?:Day\s*\d+|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)[^\n]*)",
        re.IGNORECASE,
    )
    matches = pattern.findall(plan_content)
    for i, m in enumerate(matches[:7]):
        title = re.sub(r"#+\s*", "", m).strip()
        # Try to get a goal from the line after
        days.append({"label": title, "index": i})
    return days


# ─── Stats Row ────────────────────────────────────────────────────────────────
st.title("📊 Dashboard")
st.markdown(f"Welcome back, **{profile.get('name', st.session_state.username)}**!")

logs    = get_workout_logs(user_id, limit=30)
metrics = get_metrics(user_id, limit=30)
streak  = get_workout_streak(user_id)

col1, col2, col3, col4 = st.columns(4)
col1.metric("🔥 Streak", f"{streak} days")
col2.metric("🏋️ Workouts (30d)", len(logs))

if metrics:
    latest = metrics[0]
    col3.metric("⚖️ Current weight", f"{latest['weight_kg']} kg" if latest['weight_kg'] else "—")
    if profile.get("target_weight_kg") and latest["weight_kg"]:
        diff = round(latest["weight_kg"] - profile["target_weight_kg"], 1)
        col4.metric("🎯 To goal", f"{abs(diff)} kg {'to lose' if diff > 0 else 'to gain'}")
    else:
        col4.metric("🎯 Target weight", f"{profile.get('target_weight_kg', '—')} kg")
else:
    col3.metric("⚖️ Current weight", f"{profile.get('weight_kg', '—')} kg")
    col4.metric("🎯 Target weight", f"{profile.get('target_weight_kg', '—')} kg")

st.divider()


# ─── Weekly Split ─────────────────────────────────────────────────────────────
plan = get_latest_plan(user_id, "combined")

st.subheader("📅 This Week's Training Split")

if not plan:
    st.info("No plan generated yet.")
    st.page_link("pages/1_Onboarding.py", label="Generate my plan →")
else:
    # Show today's session highlight
    today = date.today()
    weekday = today.strftime("%A")

    plan_content = plan["content"]

    # Render a day-card grid
    days_of_week = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    sessions_pw  = profile.get("sessions_per_week", 4)

    # Try to find each day's section in the plan
    def get_day_section(plan_text: str, day: str) -> str:
        pattern = re.compile(
            rf"(?:#+\s*(?:.*{day}.*|Day\s*\d+[^\n]*{day}[^\n]*))(.*?)(?=\n#{1,3}\s|\Z)",
            re.IGNORECASE | re.DOTALL,
        )
        m = pattern.search(plan_text)
        if m:
            return m.group(0)[:400]
        return ""

    cols = st.columns(7)
    for i, day in enumerate(days_of_week):
        with cols[i]:
            is_today = day == weekday
            section  = get_day_section(plan_content, day)
            is_rest  = not section or "rest" in section.lower()[:100]

            if is_today:
                st.markdown(f"**🟢 {day[:3]}**")
            else:
                st.markdown(f"**{day[:3]}**")

            if is_rest:
                st.caption("Rest 🛌")
            else:
                st.caption("Training 💪")
                st.page_link(
                    "pages/3_Today_Workout.py",
                    label="View →",
                )

    st.divider()

    # Quick stats about the plan
    col_a, col_b, col_c = st.columns(3)
    col_a.info(f"**{sessions_pw}** days/week")
    col_b.info(f"**{profile.get('session_length_mins', 60)}** mins/session")
    col_c.info(f"**{profile.get('experience_level', '—')}** level")


# ─── Recent Workouts ──────────────────────────────────────────────────────────
st.subheader("🗓️ Recent Workouts")

if not logs:
    st.info("No workouts logged yet.")
    st.page_link("pages/3_Today_Workout.py", label="Log your first workout →")
else:
    for log in logs[:5]:
        with st.expander(f"📅 {log['date']}  —  {log.get('day_name', '')}  |  Energy: {'⭐' * (log.get('energy_level') or 0)}"):
            st.write(f"**Goal:** {log.get('session_goal', '—')}")
            if log.get("notes"):
                st.write(f"**Notes:** {log['notes']}")
            exercises = log.get("exercises_json", [])
            if exercises:
                st.write("**Exercises logged:**")
                for ex in exercises:
                    st.write(f"- {ex.get('name', '?')}: {ex.get('sets', '')} sets × {ex.get('reps', '')} reps @ {ex.get('weight', '')} kg")


# ─── Quick actions ────────────────────────────────────────────────────────────
st.divider()
st.subheader("⚡ Quick Actions")
q1, q2, q3, q4 = st.columns(4)
q1.page_link("pages/3_Today_Workout.py", label="🏋️ Log Workout")
q2.page_link("pages/4_AI_Coach.py",      label="🤖 Ask AI Coach")
q3.page_link("pages/5_Progress.py",      label="📈 Log Weight")
q4.page_link("pages/6_My_Plan.py",       label="📄 View Full Plan")
