# FitCoach AI — Multi-User Fitness App

## Stack
- Frontend: Streamlit (multi-page)
- Auth: streamlit-authenticator (bcrypt hashed passwords)
- AI: Anthropic Python SDK (claude-sonnet-4-6)
- Database: SQLite via sqlite3
- Charts: Plotly

## Commands
- `streamlit run app.py` — start app
- `pip install -r requirements.txt` — install deps

## Architecture Rules
- Every DB query must filter by user_id — no data leakage between users
- Plans are generated once on profile completion, stored in DB
- AI coach system prompt is dynamically built from each user's profile
- Never store raw passwords — bcrypt only via streamlit-authenticator
- Session state keys: st.session_state.username, st.session_state.user_id, st.session_state.profile

## Injury Safety Rules (enforced in plan generation prompt)
- Always check injuries before prescribing any movement
- Flag substitutions with a reason
- DR-safe core only if diastasis recti is present
- No overhead press if shoulder mobility is flagged
- No floor deadlifts if lower back pain is flagged
