import os
import streamlit as st
from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()


def get_client() -> Anthropic:
    """Resolve API key: session state (Settings page) > .env file > error."""
    api_key = st.session_state.get("anthropic_api_key") or os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("No Anthropic API key found. Add it in ⚙️ Settings.")
    return Anthropic(api_key=api_key)


def chat(system: str, messages: list[dict], model: str = "claude-sonnet-4-6",
         max_tokens: int = 4096) -> str:
    """Single-turn or multi-turn chat. Returns full response text."""
    client = get_client()
    response = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        system=system,
        messages=messages,
    )
    return response.content[0].text


def stream_chat(system: str, messages: list[dict], model: str = "claude-sonnet-4-6",
                max_tokens: int = 2048):
    """Generator that yields text chunks for streaming."""
    client = get_client()
    with client.messages.stream(
        model=model,
        max_tokens=max_tokens,
        system=system,
        messages=messages,
    ) as stream:
        for text in stream.text_stream:
            yield text
