import streamlit as st
from utils.auth import require_auth, logout
from utils.db import get_setting, save_setting, get_profile, save_profile

st.set_page_config(page_title="Settings — FitCoach AI", page_icon="⚙️", layout="centered")
require_auth()

user_id = st.session_state.user_id

with st.sidebar:
    st.markdown(f"### 👋 {st.session_state.username}")
    if st.button("Log out"):
        logout()

st.title("⚙️ Settings")

# ─── API Key ──────────────────────────────────────────────────────────────────
st.subheader("🔑 Anthropic API Key")
st.caption("Required to generate plans and use the AI Coach. Your key is stored in the local database.")

# Load saved key on first render
if "anthropic_api_key" not in st.session_state:
    saved = get_setting(user_id, "anthropic_api_key")
    st.session_state.anthropic_api_key = saved or ""

current_key = st.session_state.anthropic_api_key
masked = f"sk-...{current_key[-6:]}" if current_key and len(current_key) > 10 else None

if masked:
    st.success(f"API key saved: `{masked}`")
else:
    st.warning("No API key set. The app will not be able to call Claude.")

with st.form("api_key_form"):
    new_key = st.text_input(
        "Enter your Anthropic API key",
        type="password",
        placeholder="sk-ant-...",
        help="Get your key at console.anthropic.com",
    )
    col1, col2 = st.columns(2)
    save_btn  = col1.form_submit_button("💾 Save Key", type="primary")
    clear_btn = col2.form_submit_button("🗑️ Clear Key")

if save_btn:
    key = new_key.strip()
    if not key:
        st.error("Please enter an API key.")
    elif not key.startswith("sk-"):
        st.error("That doesn't look like a valid Anthropic key (should start with `sk-`).")
    else:
        save_setting(user_id, "anthropic_api_key", key)
        st.session_state.anthropic_api_key = key
        st.success("API key saved!")
        st.rerun()

if clear_btn:
    save_setting(user_id, "anthropic_api_key", "")
    st.session_state.anthropic_api_key = ""
    st.success("API key cleared.")
    st.rerun()

st.divider()

# ─── Test connection ──────────────────────────────────────────────────────────
st.subheader("🧪 Test Connection")

if st.button("Test API key"):
    key = st.session_state.get("anthropic_api_key", "")
    if not key:
        st.error("No API key set.")
    else:
        with st.spinner("Connecting to Claude..."):
            try:
                from utils.claude_client import chat
                result = chat(
                    system="You are a helpful assistant.",
                    messages=[{"role": "user", "content": "Reply with exactly: API key works!"}],
                    max_tokens=20,
                )
                st.success(f"✅ Connected! Claude says: *{result.strip()}*")
            except Exception as e:
                st.error(f"❌ Connection failed: {e}")

st.divider()

# ─── Account info ─────────────────────────────────────────────────────────────
st.subheader("👤 Account")
st.write(f"**Username:** {st.session_state.username}")

st.divider()

# ─── Profile quick-edit ───────────────────────────────────────────────────────
st.subheader("🏋️ Update Profile")
st.caption("Change your key stats without redoing the full 5-step onboarding.")

profile = st.session_state.get("profile") or get_profile(user_id) or {}

with st.form("quick_profile_form"):
    col1, col2, col3 = st.columns(3)
    weight  = col1.number_input("Weight (kg)", 30.0, 300.0,
                                value=float(profile.get("weight_kg") or 70), step=0.5)
    bf      = col2.number_input("Body fat % (0 to skip)", 0.0, 60.0,
                                value=float(profile.get("body_fat_pct") or 0), step=0.5)
    sleep   = col3.slider("Sleep hrs/night", 4.0, 10.0,
                          value=float(profile.get("sleep_hours") or 7), step=0.5)

    col4, col5 = st.columns(2)
    stress  = col4.selectbox("Stress level",
                             ["Low", "Medium", "High", "Very high"],
                             index=["Low", "Medium", "High", "Very high"].index(
                                 profile.get("stress_level", "Medium")))
    sessions = col5.selectbox("Training days/week", [3, 4, 5, 6],
                              index=[3, 4, 5, 6].index(
                                  profile.get("sessions_per_week", 4)))

    target_weight = st.number_input(
        "Target weight kg (0 to skip)", 0.0, 300.0,
        value=float(profile.get("target_weight_kg") or 0), step=0.5,
    )
    medical = st.text_area(
        "Medical notes / conditions",
        value=profile.get("medical_conditions", ""),
        placeholder="Any injuries, medications, or conditions to update...",
    )

    save_profile_btn = st.form_submit_button("💾 Save Changes", type="primary")

if save_profile_btn:
    updates = {
        "weight_kg": weight,
        "body_fat_pct": bf if bf > 0 else None,
        "sleep_hours": sleep,
        "stress_level": stress,
        "sessions_per_week": int(sessions),
        "target_weight_kg": target_weight if target_weight > 0 else None,
        "medical_conditions": medical,
    }
    save_profile(user_id, updates)
    # Refresh session state
    st.session_state.profile = get_profile(user_id)
    st.success("Profile updated!")

st.divider()
st.caption("Need to change goals, injuries, equipment, or diet?")
st.page_link("pages/1_Onboarding.py", label="➡️ Full profile re-setup (5-step form)")
