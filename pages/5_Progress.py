import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import date
from utils.auth import require_auth, logout
from utils.db import get_profile, get_metrics, log_metric, get_workout_logs, get_workout_streak

st.set_page_config(page_title="Progress — FitCoach AI", page_icon="📈", layout="wide")
require_auth()

user_id = st.session_state.user_id
profile = st.session_state.get("profile") or get_profile(user_id)

with st.sidebar:
    name = profile.get("name", st.session_state.username) if profile else st.session_state.username
    st.markdown(f"### 👋 {name}")
    if st.button("Log out"):
        logout()

if not profile:
    st.warning("Please complete your profile first.")
    st.page_link("pages/1_Onboarding.py", label="➡️ Complete Profile")
    st.stop()

st.title("📈 Progress Tracker")


# ─── Log new metric ───────────────────────────────────────────────────────────
with st.expander("➕ Log today's measurements", expanded=False):
    with st.form("metric_form"):
        col1, col2, col3 = st.columns(3)
        m_date   = col1.date_input("Date", value=date.today())
        m_weight = col2.number_input("Weight (kg)", 0.0, 300.0,
                                     value=float(profile.get("weight_kg", 70)), step=0.1)
        m_bf     = col3.number_input("Body fat % (optional, 0 to skip)", 0.0, 60.0, 0.0, step=0.5)
        m_notes  = st.text_input("Notes (optional)")
        save = st.form_submit_button("Save", type="primary")
    if save:
        log_metric(
            user_id, m_date.isoformat(),
            m_weight if m_weight > 0 else None,
            m_bf if m_bf > 0 else None,
            m_notes,
        )
        st.success("Saved!")
        st.rerun()

st.divider()


# ─── Load data ────────────────────────────────────────────────────────────────
metrics = get_metrics(user_id, limit=90)
logs    = get_workout_logs(user_id, limit=90)
streak  = get_workout_streak(user_id)


# ─── Summary stats ────────────────────────────────────────────────────────────
col1, col2, col3, col4 = st.columns(4)
col1.metric("🔥 Current Streak", f"{streak} days")
col2.metric("🏋️ Total Workouts", len(logs))

if metrics:
    latest_w = next((m["weight_kg"] for m in metrics if m["weight_kg"]), None)
    start_w  = profile.get("weight_kg")
    if latest_w and start_w:
        diff = round(latest_w - start_w, 1)
        col3.metric("⚖️ Weight change", f"{abs(diff)} kg {'lost' if diff < 0 else 'gained'}",
                    delta=f"{diff:+.1f} kg")
    elif latest_w:
        col3.metric("⚖️ Latest weight", f"{latest_w} kg")

    target = profile.get("target_weight_kg")
    if target and latest_w:
        remaining = round(abs(latest_w - target), 1)
        col4.metric("🎯 To goal", f"{remaining} kg remaining")
    else:
        col4.metric("🎯 Target", f"{profile.get('target_weight_kg', '—')} kg")
else:
    col3.metric("⚖️ Latest weight", "—")
    col4.metric("🎯 Target", f"{profile.get('target_weight_kg', '—')} kg")

st.divider()


# ─── Weight chart ─────────────────────────────────────────────────────────────
st.subheader("⚖️ Weight Over Time")

if metrics:
    df_metrics = pd.DataFrame(metrics)
    df_metrics = df_metrics[df_metrics["weight_kg"].notna()].sort_values("date")

    if not df_metrics.empty:
        fig_weight = go.Figure()
        fig_weight.add_trace(go.Scatter(
            x=df_metrics["date"], y=df_metrics["weight_kg"],
            mode="lines+markers", name="Weight (kg)",
            line=dict(color="#00b4d8", width=2),
            marker=dict(size=6),
        ))

        target = profile.get("target_weight_kg")
        if target:
            fig_weight.add_hline(
                y=target, line_dash="dash", line_color="#f77f00",
                annotation_text=f"Target: {target} kg",
            )

        fig_weight.update_layout(
            xaxis_title="Date", yaxis_title="Weight (kg)",
            height=350, margin=dict(l=20, r=20, t=20, b=20),
        )
        st.plotly_chart(fig_weight, use_container_width=True)
    else:
        st.info("No weight data yet. Log your first measurement above.")
else:
    st.info("No measurements logged yet.")

st.divider()


# ─── Body fat chart ───────────────────────────────────────────────────────────
if metrics:
    df_bf = pd.DataFrame(metrics)
    df_bf = df_bf[df_bf["body_fat_pct"].notna()].sort_values("date")
    if not df_bf.empty:
        st.subheader("📊 Body Fat % Over Time")
        fig_bf = px.line(df_bf, x="date", y="body_fat_pct",
                         markers=True, labels={"body_fat_pct": "Body Fat %"},
                         color_discrete_sequence=["#e63946"])
        fig_bf.update_layout(height=300, margin=dict(l=20, r=20, t=20, b=20))
        st.plotly_chart(fig_bf, use_container_width=True)
        st.divider()


# ─── Workout volume / frequency chart ─────────────────────────────────────────
st.subheader("🏋️ Workout Frequency")

if logs:
    df_logs = pd.DataFrame(logs)
    df_logs["date"] = pd.to_datetime(df_logs["date"])
    df_logs["week"] = df_logs["date"].dt.to_period("W").astype(str)
    weekly = df_logs.groupby("week").size().reset_index(name="sessions")

    fig_freq = px.bar(weekly, x="week", y="sessions",
                      labels={"week": "Week", "sessions": "Sessions"},
                      color_discrete_sequence=["#2dc653"])
    target_sessions = profile.get("sessions_per_week", 4)
    fig_freq.add_hline(
        y=target_sessions, line_dash="dash", line_color="#f77f00",
        annotation_text=f"Target: {target_sessions}/week",
    )
    fig_freq.update_layout(height=300, margin=dict(l=20, r=20, t=20, b=20))
    st.plotly_chart(fig_freq, use_container_width=True)

    # Energy level trend
    df_energy = df_logs[df_logs["energy_level"].notna()].sort_values("date")
    if not df_energy.empty:
        st.subheader("⚡ Energy Levels")
        fig_energy = px.line(df_energy, x="date", y="energy_level",
                             markers=True,
                             labels={"energy_level": "Energy (1-5)"},
                             color_discrete_sequence=["#ffb703"])
        fig_energy.update_yaxes(range=[0, 5.5])
        fig_energy.update_layout(height=280, margin=dict(l=20, r=20, t=20, b=20))
        st.plotly_chart(fig_energy, use_container_width=True)
else:
    st.info("No workouts logged yet.")

st.divider()


# ─── Recent log table ─────────────────────────────────────────────────────────
st.subheader("📋 Measurement History")
if metrics:
    df_show = pd.DataFrame(metrics)[["date", "weight_kg", "body_fat_pct", "notes"]]
    df_show.columns = ["Date", "Weight (kg)", "Body fat %", "Notes"]
    st.dataframe(df_show, use_container_width=True, hide_index=True)
else:
    st.info("No measurements logged yet.")
