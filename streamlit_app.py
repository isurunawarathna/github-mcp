"""Streamlit chat interface for the GitHub LangChain MCP agent."""

import asyncio
import hmac
import os
import threading

import streamlit as st
from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage

from src.agent import build_agent

load_dotenv()

DEFAULT_MCP_URL = "https://api.githubcopilot.com/mcp/"


def setting(name: str, default: str = "") -> str:
    """Read a setting from Streamlit secrets, then from the environment/.env."""
    try:
        value = st.secrets.get(name)
    except FileNotFoundError:  # no secrets.toml (normal for local runs)
        value = None
    return str(value or os.getenv(name) or default).strip()


@st.cache_resource
def event_loop() -> asyncio.AbstractEventLoop:
    """One long-lived loop, so async HTTP clients survive Streamlit reruns."""
    loop = asyncio.new_event_loop()
    threading.Thread(target=loop.run_forever, daemon=True).start()
    return loop


def run_async(coroutine):
    return asyncio.run_coroutine_threadsafe(coroutine, event_loop()).result()


def describe_error(exc: BaseException) -> str:
    # The MCP client wraps connection failures in (nested) exception groups.
    while isinstance(exc, BaseExceptionGroup):
        exc = exc.exceptions[0]
    status = getattr(getattr(exc, "response", None), "status_code", None)
    if status in (401, 403):
        return (
            f"Request rejected ({status}). Check that your GitHub token and "
            f"OpenAI key are valid and have the required permissions.\n\n`{exc}`"
        )
    return f"{type(exc).__name__}: {exc}"


def sidebar_config() -> dict | None:
    """Collect credentials.

    Keys stored on the server (secrets or .env) are only used after the visitor
    enters APP_PASSWORD. Otherwise anyone with the app URL could act on the
    owner's repositories.
    """
    st.header("Credentials")
    openai_key = st.text_input("OpenAI API key", type="password").strip()
    github_token = st.text_input("GitHub token", type="password").strip()

    app_password = setting("APP_PASSWORD")
    if app_password:
        entered = st.text_input(
            "App password (use the server's saved keys)", type="password"
        )
        if entered:
            if hmac.compare_digest(entered.encode(), app_password.encode()):
                openai_key = openai_key or setting("OPENAI_API_KEY")
                github_token = github_token or setting("GITHUB_TOKEN")
            else:
                st.error("Wrong app password.")

    if not (openai_key and github_token):
        return None

    return {
        "openai_api_key": openai_key,
        "openai_model": setting("OPENAI_MODEL", "gpt-4o-mini"),
        "github_token": github_token,
        # Not editable in the UI: the GitHub token is sent to this address.
        "github_mcp_url": setting("GITHUB_MCP_URL", DEFAULT_MCP_URL),
        "github_mcp_toolsets": setting("GITHUB_MCP_TOOLSETS"),
    }


def message_text(message) -> str:
    content = message.content
    if isinstance(content, str):
        return content
    return "\n".join(
        block.get("text", "") if isinstance(block, dict) else str(block)
        for block in content
    ).strip()


def main():
    st.set_page_config(page_title="GitHub MCP Agent", page_icon="🐙")
    st.title("GitHub MCP Agent")

    with st.sidebar:
        config = sidebar_config()

    # Drop the agent and chat if the credentials change or are removed.
    if st.session_state.get("config") != config:
        st.session_state.config = config
        st.session_state.agent = None
        st.session_state.tools = []
        st.session_state.messages = []

    if config is None:
        st.info("Enter your OpenAI API key and GitHub token in the sidebar.")
        return

    if st.session_state.agent is None:
        try:
            with st.spinner("Connecting to GitHub's MCP server..."):
                agent, _, tools = run_async(build_agent(config))
        except Exception as exc:
            st.error(describe_error(exc))
            st.button("Retry")
            return
        st.session_state.agent = agent
        st.session_state.tools = tools

    with st.sidebar:
        st.caption(f"Model: {config['openai_model']}")
        with st.expander(f"Tools ({len(st.session_state.tools)})"):
            for tool in st.session_state.tools:
                st.markdown(f"**{tool.name}**")
                st.caption(tool.description[:180])
        if st.button("Clear chat"):
            st.session_state.messages = []

    for message in st.session_state.messages:
        if isinstance(message, (HumanMessage, AIMessage)):
            text = message_text(message)
            if text:
                role = "user" if isinstance(message, HumanMessage) else "assistant"
                st.chat_message(role).markdown(text)

    prompt = st.chat_input("e.g. List branches in owner/repository")
    if not prompt:
        return

    st.chat_message("user").markdown(prompt)
    # The full history is sent so that "yes, go ahead" confirmations have context.
    history = st.session_state.messages + [HumanMessage(content=prompt)]
    with st.chat_message("assistant"):
        try:
            with st.spinner("Working..."):
                result = run_async(
                    st.session_state.agent.ainvoke({"messages": history})
                )
        except Exception as exc:
            st.error(
                describe_error(exc)
                + "\n\nIf this request changed anything, check the repository "
                "before retrying."
            )
            return
        st.session_state.messages = result["messages"]
        st.markdown(message_text(result["messages"][-1]))


main()
