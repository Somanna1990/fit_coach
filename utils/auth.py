import bcrypt
import streamlit as st
from utils.db import create_user, get_user_by_username, get_user_by_email, get_profile, get_setting


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed.encode())


def login(username: str, password: str) -> tuple[bool, str]:
    """Returns (success, error_message)."""
    user = get_user_by_username(username)
    if not user:
        return False, "Username not found."
    if not verify_password(password, user["password_hash"]):
        return False, "Incorrect password."
    _set_session(user)
    return True, ""


def signup(username: str, email: str, password: str) -> tuple[bool, str]:
    """Returns (success, error_message)."""
    if len(username) < 3:
        return False, "Username must be at least 3 characters."
    if len(password) < 6:
        return False, "Password must be at least 6 characters."
    if get_user_by_username(username):
        return False, "Username already taken."
    if get_user_by_email(email):
        return False, "Email already registered."
    try:
        user_id = create_user(username, email, hash_password(password))
        user = get_user_by_username(username)
        _set_session(user)
        return True, ""
    except Exception as e:
        return False, f"Signup failed: {e}"


def logout():
    for key in ["username", "user_id", "profile", "authenticated", "anthropic_api_key"]:
        st.session_state.pop(key, None)
    st.rerun()


def _set_session(user: dict):
    st.session_state.authenticated = True
    st.session_state.username = user["username"]
    st.session_state.user_id = user["id"]
    st.session_state.profile = get_profile(user["id"])
    # Load saved API key into session so claude_client can use it immediately
    saved_key = get_setting(user["id"], "anthropic_api_key")
    if saved_key:
        st.session_state.anthropic_api_key = saved_key


def is_authenticated() -> bool:
    return st.session_state.get("authenticated", False)


def require_auth():
    """Call at the top of every page. Redirects to login if not authenticated."""
    if not is_authenticated():
        st.warning("Please log in to access this page.")
        st.stop()
