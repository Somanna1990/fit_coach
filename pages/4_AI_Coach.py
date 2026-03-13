import streamlit as st
from utils.auth import require_auth, logout
from utils.db import get_profile, get_latest_plan
from utils.claude_client import stream_chat

st.set_page_config(page_title="AI Coach — FitCoach AI", page_icon="🤖", layout="wide")
require_auth()

user_id = st.session_state.user_id
profile = st.session_state.get("profile") or get_profile(user_id)

with st.sidebar:
    name = profile.get("name", st.session_state.username) if profile else st.session_state.username
    st.markdown(f"### 👋 {name}")
    if st.button("🗑️ Clear chat"):
        st.session_state.chat_messages = []
        st.rerun()
    if st.button("Log out"):
        logout()

if not profile:
    st.warning("Please complete your profile first.")
    st.page_link("pages/1_Onboarding.py", label="➡️ Complete Profile")
    st.stop()


# ─── Build system prompt ──────────────────────────────────────────────────────
def format_profile(p: dict) -> str:
    goals = p.get("goals", [])
    if isinstance(goals, list):
        goals_str = ", ".join(goals)
    else:
        goals_str = str(goals)

    injuries = p.get("injuries", [])
    if isinstance(injuries, list):
        injuries_str = ", ".join(injuries) if injuries else "None"
    else:
        injuries_str = str(injuries) or "None"

    equipment = p.get("equipment", [])
    if isinstance(equipment, list):
        equipment_str = ", ".join(equipment)
    else:
        equipment_str = str(equipment)

    return f"""Name: {p.get('name', 'Client')}
Age: {p.get('age', '?')} | Sex: {p.get('sex', '?')} | Weight: {p.get('weight_kg', '?')}kg | Height: {p.get('height_cm', '?')}cm
Goals: {goals_str}
Injuries/Limitations: {injuries_str}
Medical notes: {p.get('medical_conditions') or 'None'}
Experience: {p.get('experience_level', '?')}
Training: {p.get('sessions_per_week', '?')} days/week, {p.get('session_length_mins', '?')} mins/session
Equipment: {equipment_str}
Diet: {p.get('diet_type', '?')}, {p.get('meals_per_day', '?')} meals/day
Sleep: {p.get('sleep_hours', '?')}hrs | Stress: {p.get('stress_level', '?')}"""


def build_system_prompt(profile: dict, plan_content: str | None) -> str:
    plan_summary = plan_content[:600] + "..." if plan_content and len(plan_content) > 600 else (plan_content or "No plan generated yet.")
    profile_text = format_profile(profile)

    return f"""You are a world-class personal trainer and nutrition coach named FitCoach AI.
You are coaching a real person — be warm, direct, specific, and evidence-based.

CLIENT PROFILE:
{profile_text}

THEIR CURRENT PLAN (summary):
{plan_summary}

COACHING RULES:
1. ALWAYS tailor advice to this client's specific injuries and limitations
2. NEVER recommend any exercise that contradicts their injury list
3. If they mention pain during an exercise — stop that movement and recommend seeing a physio
4. Celebrate wins and progress enthusiastically
5. Be honest if effort or consistency is missing — don't enable excuses
6. Give specific numbers (reps, sets, calories, macros) when asked — not vague ranges
7. If asked about nutrition, respect their diet type ({profile.get('diet_type', 'any')})
8. Keep responses concise and actionable — no fluff"""


# ─── Chat state ───────────────────────────────────────────────────────────────
if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = []

plan = get_latest_plan(user_id, "combined")
system_prompt = build_system_prompt(profile, plan["content"] if plan else None)


# ─── UI ───────────────────────────────────────────────────────────────────────
st.title("🤖 AI Coach")
st.caption(f"Coaching {profile.get('name', st.session_state.username)} • Powered by Claude")

# Starter prompts
if not st.session_state.chat_messages:
    st.markdown("**Quick questions to get started:**")
    starter_cols = st.columns(3)
    starters = [
        "What should I focus on today?",
        "Can you explain my weekly split?",
        "How many calories should I eat?",
        "I missed 2 workouts this week — what now?",
        "My lower back hurts after deadlifts. What's wrong?",
        "What supplements should I take and when?",
    ]
    for i, s in enumerate(starters):
        with starter_cols[i % 3]:
            if st.button(s, key=f"starter_{i}"):
                st.session_state.chat_messages.append({"role": "user", "content": s})
                st.rerun()

st.divider()

# Render chat history
for msg in st.session_state.chat_messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Chat input
user_input = st.chat_input("Ask your coach anything...")

if user_input:
    st.session_state.chat_messages.append({"role": "user", "content": user_input})

    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        # Build messages for API (limit to last 20 to avoid token overflow)
        api_messages = st.session_state.chat_messages[-20:]

        response_placeholder = st.empty()
        full_response = ""

        try:
            for chunk in stream_chat(
                system=system_prompt,
                messages=api_messages,
                model="claude-sonnet-4-6",
                max_tokens=1024,
            ):
                full_response += chunk
                response_placeholder.markdown(full_response + "▌")
            response_placeholder.markdown(full_response)
        except Exception as e:
            full_response = f"Sorry, I encountered an error: {e}"
            response_placeholder.error(full_response)

    st.session_state.chat_messages.append({"role": "assistant", "content": full_response})
