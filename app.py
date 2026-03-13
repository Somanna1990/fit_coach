import streamlit as st
from utils.auth import login, signup, is_authenticated, logout
from utils.db import get_profile

st.set_page_config(
    page_title="FitCoach AI",
    page_icon="💪",
    layout="centered",
    initial_sidebar_state="auto",
)

# ─── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main-title { font-size: 2.8rem; font-weight: 800; text-align: center; margin-bottom: 0.2rem; }
    .sub-title  { font-size: 1.1rem; text-align: center; color: #888; margin-bottom: 2rem; }
    .stButton > button { width: 100%; }
</style>
""", unsafe_allow_html=True)


def show_landing():
    st.markdown('<div class="main-title">💪 FitCoach AI</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Your personalised AI-powered fitness coach</div>', unsafe_allow_html=True)

    tab_login, tab_signup = st.tabs(["Log In", "Sign Up"])

    with tab_login:
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Log In", type="primary")
        if submitted:
            if not username or not password:
                st.error("Please fill in all fields.")
            else:
                ok, err = login(username, password)
                if ok:
                    st.success("Welcome back!")
                    st.rerun()
                else:
                    st.error(err)

    with tab_signup:
        with st.form("signup_form"):
            new_username = st.text_input("Choose a username")
            new_email    = st.text_input("Email address")
            new_password = st.text_input("Password (min 6 chars)", type="password")
            new_password2 = st.text_input("Confirm password", type="password")
            submitted2 = st.form_submit_button("Create Account", type="primary")
        if submitted2:
            if not new_username or not new_email or not new_password:
                st.error("Please fill in all fields.")
            elif new_password != new_password2:
                st.error("Passwords do not match.")
            else:
                ok, err = signup(new_username, new_email, new_password)
                if ok:
                    st.success("Account created! Let's set up your profile.")
                    st.rerun()
                else:
                    st.error(err)


def show_home():
    profile = st.session_state.get("profile")
    name = profile.get("name", st.session_state.username) if profile else st.session_state.username

    with st.sidebar:
        st.markdown(f"### 👋 {name}")
        if st.button("Log out"):
            logout()

    if not profile:
        st.info("Welcome! Let's build your personalised fitness profile.")
        st.page_link("pages/1_Onboarding.py", label="➡️ Complete your profile", icon="📋")
    else:
        st.markdown(f"## Welcome back, {name}! 💪")
        st.markdown("Use the sidebar to navigate between pages.")

        col1, col2, col3 = st.columns(3)
        with col1:
            st.page_link("pages/2_Dashboard.py", label="📊 Dashboard")
        with col2:
            st.page_link("pages/3_Today_Workout.py", label="🏋️ Today's Workout")
        with col3:
            st.page_link("pages/4_AI_Coach.py", label="🤖 AI Coach")

        col4, col5, col6 = st.columns(3)
        with col4:
            st.page_link("pages/5_Progress.py", label="📈 Progress")
        with col5:
            st.page_link("pages/6_My_Plan.py", label="📄 My Plan")
        with col6:
            st.page_link("pages/1_Onboarding.py", label="⚙️ Edit Profile")


# ─── Main router ──────────────────────────────────────────────────────────────
if not is_authenticated():
    show_landing()
else:
    show_home()
