import streamlit as st
from utils.auth import require_auth, logout
from utils.db import get_profile, get_latest_plan, get_all_plans
from utils.plan_generator import generate_plan

st.set_page_config(page_title="My Plan — FitCoach AI", page_icon="📄", layout="wide")
require_auth()

user_id = st.session_state.user_id
profile = st.session_state.get("profile") or get_profile(user_id)

with st.sidebar:
    name = profile.get("name", st.session_state.username) if profile else st.session_state.username
    st.markdown(f"### 👋 {name}")

    st.divider()
    st.markdown("**Plan History**")
    all_plans = get_all_plans(user_id)
    if all_plans:
        plan_options = {f"{p['plan_type']} — {p['generated_at'][:16]}": p for p in all_plans}
        selected_label = st.selectbox("Select plan", list(plan_options.keys()))
        selected_plan = plan_options[selected_label]
    else:
        selected_plan = None

    st.divider()
    if st.button("Log out"):
        logout()

if not profile:
    st.warning("Please complete your profile first.")
    st.page_link("pages/1_Onboarding.py", label="➡️ Complete Profile")
    st.stop()


# ─── Regenerate button ────────────────────────────────────────────────────────
st.title("📄 My Plan")

col_title, col_btn = st.columns([4, 1])
with col_btn:
    if st.button("🔄 Regenerate Plan", type="secondary"):
        with st.spinner("Regenerating your plan... this takes ~30 seconds ⏳"):
            try:
                generate_plan(user_id, profile)
                st.success("New plan generated!")
                st.rerun()
            except Exception as e:
                st.error(f"Failed: {e}")


# ─── Display plan ─────────────────────────────────────────────────────────────
# Fallback: if sidebar selectbox didn't produce a plan, fetch the latest directly
if not selected_plan:
    selected_plan = get_latest_plan(user_id, "combined")

if not selected_plan:
    st.info("No plan generated yet.")
    st.page_link("pages/1_Onboarding.py", label="➡️ Complete your profile to generate a plan")
    st.stop()

if selected_plan:
    st.caption(f"Generated: {selected_plan['generated_at'][:16]}")
    st.divider()

    content = selected_plan["content"]

    # Split on top-level (##) headers only, keeping at most 5 named tabs + Full Plan
    import re
    sections = re.split(r"\n(?=## )", content)
    named_sections = [(re.match(r"##\s+(.+)", s.strip()), s) for s in sections if s.strip()]
    named_sections = [(m.group(1).strip()[:35] if m else f"Part {i+1}", s)
                      for i, (m, s) in enumerate(named_sections)]

    # Always show Full Plan tab first, then up to 5 section tabs
    if len(named_sections) > 1:
        display_sections = named_sections[:5]
        tab_names = ["📄 Full Plan"] + [label for label, _ in display_sections]
        tabs = st.tabs(tab_names)
        with tabs[0]:
            st.markdown(content)
        for i, (_, section_content) in enumerate(display_sections):
            with tabs[i + 1]:
                st.markdown(section_content)
    else:
        st.markdown(content)

    st.divider()

    # Download button
    st.download_button(
        label="⬇️ Download Plan as Markdown",
        data=content,
        file_name=f"fitcoach_plan_{selected_plan['generated_at'][:10]}.md",
        mime="text/markdown",
    )
