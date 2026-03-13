import streamlit as st
from utils.auth import require_auth
from utils.db import save_profile, get_profile
from utils.plan_generator import generate_plan

st.set_page_config(page_title="Setup Profile — FitCoach AI", page_icon="📋", layout="centered")
require_auth()

TOTAL_STEPS = 5

if "step" not in st.session_state:
    st.session_state.step = 1
if "form_data" not in st.session_state:
    # Pre-fill from existing profile if editing
    existing = get_profile(st.session_state.user_id) or {}
    st.session_state.form_data = existing.copy()


def go_next():
    st.session_state.step += 1


def go_back():
    st.session_state.step -= 1


def progress_bar():
    st.progress(st.session_state.step / TOTAL_STEPS,
                text=f"Step {st.session_state.step} of {TOTAL_STEPS}")


# ─── Step 1: Basic Stats ───────────────────────────────────────────────────────
def step1():
    st.subheader("Step 1 — Basic Stats")
    fd = st.session_state.form_data

    with st.form("step1_form"):
        name    = st.text_input("Your name", value=fd.get("name", ""))
        age     = st.number_input("Age", min_value=13, max_value=100, value=fd.get("age", 25), step=1)
        sex     = st.selectbox("Sex", ["Male", "Female", "Other"],
                               index=["Male", "Female", "Other"].index(fd.get("sex", "Male")))
        height  = st.number_input("Height (cm)", min_value=100.0, max_value=250.0,
                                  value=float(fd.get("height_cm", 170)), step=0.5)
        weight  = st.number_input("Weight (kg)", min_value=30.0, max_value=300.0,
                                  value=float(fd.get("weight_kg", 70)), step=0.5)
        bf      = st.number_input("Body fat % (optional, 0 to skip)", min_value=0.0, max_value=60.0,
                                  value=float(fd.get("body_fat_pct") or 0), step=0.5)
        next_btn = st.form_submit_button("Next →", type="primary")

    if next_btn:
        if not name:
            st.error("Please enter your name.")
            return
        st.session_state.form_data.update({
            "name": name, "age": int(age), "sex": sex,
            "height_cm": height, "weight_kg": weight,
            "body_fat_pct": bf if bf > 0 else None,
        })
        go_next()
        st.rerun()


# ─── Step 2: Goals ────────────────────────────────────────────────────────────
GOAL_OPTIONS = [
    "Fat loss", "Muscle gain", "Strength", "Stamina / endurance",
    "Post-partum recovery", "Athletic performance", "General fitness",
]

def step2():
    st.subheader("Step 2 — Goals")
    fd = st.session_state.form_data

    with st.form("step2_form"):
        goals = st.multiselect(
            "Select your goals (order matters — first = highest priority)",
            GOAL_OPTIONS,
            default=[g for g in fd.get("goals", []) if g in GOAL_OPTIONS],
        )
        target_weight = st.number_input(
            "Target weight kg (optional, 0 to skip)", min_value=0.0, max_value=300.0,
            value=float(fd.get("target_weight_kg") or 0), step=0.5,
        )
        timeline = st.number_input(
            "Timeline (weeks)", min_value=4, max_value=104,
            value=int(fd.get("timeline_weeks") or 12), step=1,
        )
        col_back, col_next = st.columns(2)
        back = col_back.form_submit_button("← Back")
        nxt  = col_next.form_submit_button("Next →", type="primary")

    if back:
        go_back(); st.rerun()
    if nxt:
        if not goals:
            st.error("Please select at least one goal.")
            return
        st.session_state.form_data.update({
            "goals": goals,
            "target_weight_kg": target_weight if target_weight > 0 else None,
            "timeline_weeks": int(timeline),
        })
        go_next(); st.rerun()


# ─── Step 3: Injuries ─────────────────────────────────────────────────────────
INJURY_OPTIONS = [
    "Lower back pain", "Knee injury (Left)", "Knee injury (Right)",
    "Shoulder stiffness (Left)", "Shoulder stiffness (Right)", "Shoulder stiffness (Both)",
    "Diastasis recti", "Scoliosis", "Hip pain",
    "Wrist pain", "Ankle instability", "None",
]

def step3():
    st.subheader("Step 3 — Injuries & Limitations")
    fd = st.session_state.form_data

    with st.form("step3_form"):
        injuries = st.multiselect(
            "Select any injuries or limitations",
            INJURY_OPTIONS,
            default=[i for i in fd.get("injuries", ["None"]) if i in INJURY_OPTIONS],
        )
        medical = st.text_area(
            "Any other medical conditions, medications, or notes?",
            value=fd.get("medical_conditions", ""),
            placeholder="e.g. Type 2 diabetes, blood pressure medication, recent surgery...",
        )
        col_back, col_next = st.columns(2)
        back = col_back.form_submit_button("← Back")
        nxt  = col_next.form_submit_button("Next →", type="primary")

    if back:
        go_back(); st.rerun()
    if nxt:
        st.session_state.form_data.update({
            "injuries": injuries,
            "medical_conditions": medical,
        })
        go_next(); st.rerun()


# ─── Step 4: Lifestyle ────────────────────────────────────────────────────────
def step4():
    st.subheader("Step 4 — Lifestyle")
    fd = st.session_state.form_data

    with st.form("step4_form"):
        sleep = st.slider("Sleep hours per night", 4.0, 10.0,
                          value=float(fd.get("sleep_hours", 7.0)), step=0.5)
        stress = st.selectbox("Stress level",
                              ["Low", "Medium", "High", "Very high"],
                              index=["Low", "Medium", "High", "Very high"].index(
                                  fd.get("stress_level", "Medium")))
        activity = st.selectbox("Activity level outside gym",
                                ["Sedentary", "Lightly active", "Active"],
                                index=["Sedentary", "Lightly active", "Active"].index(
                                    fd.get("activity_level", "Lightly active")))
        work_schedule = st.text_input(
            "Work schedule (optional)",
            value=fd.get("work_schedule", ""),
            placeholder="e.g. 9-5 office, night shifts, work from home...",
        )
        diet = st.selectbox("Diet type",
                            ["Non-veg", "Vegetarian", "Vegan", "Pescatarian"],
                            index=["Non-veg", "Vegetarian", "Vegan", "Pescatarian"].index(
                                fd.get("diet_type", "Non-veg")))
        meals = st.selectbox("Meals per day", [2, 3, 4, 5],
                             index=[2, 3, 4, 5].index(fd.get("meals_per_day", 3)))
        allergies = st.text_input(
            "Food allergies or restrictions (optional)",
            value=fd.get("food_allergies", ""),
            placeholder="e.g. lactose intolerant, gluten-free, nut allergy...",
        )
        col_back, col_next = st.columns(2)
        back = col_back.form_submit_button("← Back")
        nxt  = col_next.form_submit_button("Next →", type="primary")

    if back:
        go_back(); st.rerun()
    if nxt:
        st.session_state.form_data.update({
            "sleep_hours": sleep, "stress_level": stress,
            "activity_level": activity, "work_schedule": work_schedule,
            "diet_type": diet, "meals_per_day": int(meals),
            "food_allergies": allergies,
        })
        go_next(); st.rerun()


# ─── Step 5: Training Setup ───────────────────────────────────────────────────
EQUIPMENT_OPTIONS = [
    "Full gym", "Dumbbells only", "Barbells", "Cables / machines",
    "Resistance bands", "Bodyweight only", "Home gym",
]
SUPPLEMENT_OPTIONS = [
    "Whey protein", "Creatine", "Pre-workout", "BCAAs",
    "Omega-3", "Vitamin D", "Magnesium", "Multivitamin",
]

def step5():
    st.subheader("Step 5 — Training Setup")
    fd = st.session_state.form_data

    with st.form("step5_form"):
        experience = st.selectbox(
            "Experience level",
            ["Beginner", "Intermediate", "Advanced"],
            index=["Beginner", "Intermediate", "Advanced"].index(
                fd.get("experience_level", "Beginner")),
        )
        sessions = st.selectbox("Days per week", [3, 4, 5, 6],
                                index=[3, 4, 5, 6].index(fd.get("sessions_per_week", 4)))
        session_len = st.selectbox("Session length (mins)", [30, 45, 60, 90],
                                   index=[30, 45, 60, 90].index(
                                       fd.get("session_length_mins", 60)))
        style = st.selectbox(
            "Preferred training style",
            ["Mixed", "Weights", "Cardio", "Bodyweight"],
            index=["Mixed", "Weights", "Cardio", "Bodyweight"].index(
                fd.get("preferred_style", "Mixed")),
        )
        equipment = st.multiselect(
            "Equipment available",
            EQUIPMENT_OPTIONS,
            default=[e for e in fd.get("equipment", []) if e in EQUIPMENT_OPTIONS],
        )
        equipment_other = st.text_input(
            "Other equipment (optional)",
            value=fd.get("equipment_other", ""),
            placeholder="e.g. TRX, pull-up bar, smith machine...",
        )
        supplements = st.multiselect(
            "Current supplements",
            SUPPLEMENT_OPTIONS,
            default=[s for s in fd.get("supplements", []) if s in SUPPLEMENT_OPTIONS],
        )
        supp_other = st.text_input(
            "Other supplements (optional)",
            value=fd.get("supplements_other", ""),
        )

        col_back, col_submit = st.columns(2)
        back   = col_back.form_submit_button("← Back")
        submit = col_submit.form_submit_button("🚀 Generate My Plan", type="primary")

    if back:
        go_back(); st.rerun()

    if submit:
        if not equipment:
            st.error("Please select at least one equipment option.")
            return

        all_equipment = equipment[:]
        if equipment_other.strip():
            all_equipment.append(equipment_other.strip())

        all_supplements = supplements[:]
        if supp_other:
            all_supplements.append(supp_other)

        st.session_state.form_data.update({
            "experience_level": experience,
            "sessions_per_week": int(sessions),
            "session_length_mins": int(session_len),
            "preferred_style": style,
            "equipment": all_equipment,
            "supplements": all_supplements,
        })
        # Keep equipment_other in form_data only for pre-filling the field on re-renders
        st.session_state.form_data["equipment_other"] = equipment_other.strip()

        # Save profile (strip non-schema keys before saving)
        user_id = st.session_state.user_id
        db_data = {k: v for k, v in st.session_state.form_data.items() if k != "equipment_other"}
        save_profile(user_id, db_data)
        st.session_state.profile = st.session_state.form_data.copy()
        st.session_state.pending_generation = True
        st.rerun()


# ─── Router ───────────────────────────────────────────────────────────────────
st.title("📋 Profile Setup")

# Handle pending plan generation OUTSIDE the form so st.error/st.spinner render correctly
if st.session_state.get("pending_generation"):
    st.session_state.pending_generation = False
    with st.spinner("Generating your personalised plan... this takes ~30–60 seconds ⏳"):
        try:
            generate_plan(st.session_state.user_id, st.session_state.profile)
        except Exception as e:
            st.error(f"Plan generation failed: {e}")
            st.info("Your profile is saved. Go to **My Plan** to try again.")
            st.stop()
    st.success("Your plan is ready!")
    st.session_state.step = 1
    st.session_state.pop("form_data", None)
    st.switch_page("pages/2_Dashboard.py")

progress_bar()
st.divider()

step = st.session_state.step
if   step == 1: step1()
elif step == 2: step2()
elif step == 3: step3()
elif step == 4: step4()
elif step == 5: step5()
