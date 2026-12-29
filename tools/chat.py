"""The chat window. Set-up comes first: 1. server, 2. AI model, then Begin chat.
Each new chat starts the set-up again."""

import logging
import os
import re
from html import escape

import streamlit as st

from assistant import look

# The AI and SAS packages are slow to load the first time, so they are imported only when needed.
# That way the page appears straight away.

BOT = ":material/auto_awesome:"
SERVER_TAB, MODEL_TAB = "1. Server", "2. AI model"
# Shown in the drop-down. Users can also type another name. List: https://ai.google.dev/gemini-api/docs/models
MODELS = ["gemini-flash-latest", "gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite",
          "gemini-3.1-flash-lite"]
IDEAS = ["Which entities do we have?", "What can you do?"]
state = st.session_state
state.setdefault("vi", None)
state.setdefault("light", "off")  # off, on, lost or saved (details kept but not tested)
state.setdefault("llm", None)  # (API key, model name) once tested
state.setdefault("begun", False)  # True after Begin chat
state.setdefault("history", [])
state.setdefault("chat_no", 0)
state.setdefault("page_server", "")  # the server whose page this app is embedded in
state.setdefault("last_sign_in", ("", ""))  # server and user ID only, to refill the form if the link drops


# A framed app cannot read the address bar, but the browser tells it which sites it is framed by.
# The outermost one is Visual Investigator. Firefox may only offer the referrer.
FIND_SERVER = st.components.v2.component("find_server", html="<span></span>", js="""
export default function ({ setStateValue }) {
  let found = "";
  try {
    const sites = window.location.ancestorOrigins;
    if (sites && sites.length) found = sites[sites.length - 1];
  } catch (e) {}
  for (let w = window; !found; w = w.parent) {
    try {
      const from = w.document.referrer ? new URL(w.document.referrer).origin : "";
      if (from && from !== window.location.origin) found = from;
    } catch (e) { break; }
    if (w === w.parent) break;
  }
  if (window.self !== window.top && found && found !== window.location.origin) setStateValue("server", found);
}
""")


def find_server() -> None:
    """Fills state.page_server when the app is embedded. Otherwise the user types the address."""
    found = FIND_SERVER(key="find-server", on_server_change=lambda: None).server or ""
    if re.fullmatch(r"https://[\w.-]+(:\d+)?", found) and not found.endswith((".streamlit.app", ".streamlit.io")):
        state.page_server = found


def setting(name: str, default: str = "") -> str:
    try:
        value = st.secrets.get(name)
    except FileNotFoundError:
        value = None
    return str(value or os.environ.get(name) or default)


def new_chat() -> None:
    if state.vi:
        state.vi.close()
    state.vi, state.light, state.history, state.last_sign_in = None, "off", [], ("", "")
    state.llm, state.begun = None, False
    state.chat_no += 1  # new widget keys, so no old form values stay behind


def user_says(text: str, number: int) -> None:
    with st.container(key=f"user-{number}"):
        st.chat_message("user").markdown(text)


@st.fragment(run_every=120 if state.vi else None)
def light() -> None:
    """The status light. It calls VI again every two minutes, so green means it still works."""
    if state.vi and state.timer_run and state.light != "saved":
        from assistant.connection import ConnectionProblem

        try:
            state.vi.check()
            now = "on"
        except ConnectionProblem:
            now = "lost"
        if now != state.light:
            state.light = now
            st.rerun(scope="app")
    state.timer_run = True
    if state.light == "on":
        server = ("on", state.vi.url.removeprefix("https://"))
    elif state.light == "saved":
        server = ("saved", "Saved, not tested")
    else:
        server = ("lost", "Connection lost") if state.light == "lost" else ("", "Not connected")
    model = ("on", state.llm[1]) if state.llm else ("", "Not connected")
    if state.begun:
        st.html(look.lights(*server, *model))
    else:
        st.image(look.diagram(*server, *model))
        st.html('<div class="for-screen-readers" role="status">'
                f"Visual Investigator: {escape(server[1])}. AI model: {escape(model[1])}.</div>")


state.timer_run = False  # a normal page run only draws the light; the timer also checks it
connected = state.light in ("on", "saved")  # the tools have server details to use


def server_form() -> None:
    find_server()
    server, user = state.last_sign_in
    server = server or state.page_server
    with st.form(f"sign-in-{state.chat_no}", border=False):
        address = st.text_input("Server address", server,
                                placeholder="https://your-viya-server.example.com",
                                help="Filled in when the app is embedded in Visual Investigator. Check it is yours.")
        user_id = st.text_input("User ID", user, autocomplete="username")
        password = st.text_input("Password", type="password", autocomplete="current-password")
        verify = st.checkbox("Check the server's certificate", value=True,
                             help="Turn off only for a test server with a self-signed certificate.")
        go = st.form_submit_button("Connect", type="primary", icon=":material/link:", width="stretch")
        save = st.form_submit_button("Save without testing", icon=":material/save:", width="stretch",
                                     help="Keeps the details for the tools. Tools that call the server still need "
                                     "to reach it from where this app runs.")
    st.caption("Kept in memory for this chat only. Never saved, and never sent to the AI model.")
    if not (go or save):
        return
    with st.spinner("Getting ready. The first time can take a minute"):
        from assistant.connection import ConnectionProblem, VIConnection
    try:
        vi = VIConnection(address, user_id, password, verify=verify)
        if go:
            with st.spinner("Connecting"):
                vi.check()
    except ConnectionProblem as error:
        st.error(str(error))
        return
    if state.vi:
        state.vi.close()
    state.vi, state.light, state.last_sign_in = vi, "on" if go else "saved", (vi.url, vi.user)
    if not state.llm:
        state.next_tab = MODEL_TAB
    st.rerun()


def model_form() -> None:
    app_key = setting("GEMINI_API_KEY")
    preset = setting("GEMINI_MODEL", MODELS[0])
    names = MODELS if preset in MODELS else [preset, *MODELS]
    with st.form(f"model-{state.chat_no}", border=False):
        name = st.selectbox("Gemini model", names, names.index(preset), accept_new_options=True,
                            help="Choose one, or type another Gemini model name.")
        key = st.text_input("Gemini API key", type="password", autocomplete="off",
                            placeholder="Leave empty to use the app's key" if app_key else "",
                            help="Get one at https://aistudio.google.com/apikey")
        go = st.form_submit_button("Test and use", type="primary", icon=":material/bolt:", width="stretch")
    st.caption("Kept in memory for this chat only. The test sends Gemini one short message.")
    if not go:
        return
    key, name = key.strip() or app_key, (name or "").strip()
    if not key or not name:
        st.error("Choose a model and enter your API key.")
        return
    with st.spinner("Testing the model. The first time can take a minute"):
        import assistant.agent as agent

        try:
            agent.check_model(agent.make_model(key, name))
        except Exception as error:  # Gemini calls can fail in many ways
            logging.exception("Model test failed")
            st.error(agent.explain(error))
            return
    state.llm = (key, name)
    st.rerun()


def set_up() -> None:
    """The two tabs, then the Begin chat button."""
    tab_key = f"tabs-{state.chat_no}"
    if "next_tab" in state:  # a tab can only be switched before it is drawn
        state[tab_key] = state.pop("next_tab")
    first, second = st.tabs([SERVER_TAB, MODEL_TAB], key=tab_key, on_change="rerun")
    with first:
        if state.light == "saved":
            st.info(f"Saved for the tools, not tested: {state.vi.url.removeprefix('https://')} as {state.vi.user}",
                    icon=":material/save:")
            if st.button("Change server details", type="tertiary"):
                state.vi.close()
                state.vi, state.light = None, "off"
                st.rerun()
        elif connected:
            st.success(f"Connected to {state.vi.url.removeprefix('https://')} as {state.vi.user}",
                       icon=":material/check_circle:")
        else:
            server_form()
    with second:
        if not connected:
            st.info("Complete the server step first.", icon=":material/lock:")
        elif state.llm:
            st.success(f"{state.llm[1]} is ready", icon=":material/check_circle:")
            if st.button("Change model", type="tertiary"):
                state.llm = None
                st.rerun()
        else:
            model_form()
    if st.button("Begin chat", type="primary", icon=":material/forum:", width="stretch",
                 disabled=not (connected and state.llm)):
        state.begun = True
        st.rerun()


def set_up_page() -> None:
    st.html(look.styles(look.SET_UP))
    with st.container(key="page"):
        left, right = st.columns([5, 6], gap=None)
    with left.container(key="brand"):
        st.html(f'<h1 class="brand-name">{look.NAME}</h1>'
                '<p class="brand-text">Connect your server and an AI model, then build your demo by chatting.</p>')
        light()
    with right.container(key="setup"):
        st.html('<h2 class="setup-title">Two steps before you chat</h2>')
        set_up()


if not state.begun:
    set_up_page()
    st.stop()

st.html(look.styles(look.CHAT))
with st.container(key="bar"):
    left, right = st.columns([4, 1], vertical_alignment="center")
    with left:
        st.html(f'<div class="bar-name">{look.NAME}</div>')
        light()
    right.button("New chat", icon=":material/edit_square:", on_click=new_chat, width="stretch",
                 help="Clears this chat and signs you out")

for number, message in enumerate(state.history):
    if message.type == "human":
        user_says(message.text, number)
    elif message.type == "ai" and message.text:
        st.chat_message("assistant", avatar=BOT).markdown(message.text)

if not connected:
    with st.chat_message("assistant", avatar=BOT):
        st.markdown("The connection to Visual Investigator was lost. Sign in again to continue.")
        server_form()

idea = None
if connected and not state.history:
    st.html('<h2 class="welcome">How can I help with your demo?</h2>'
            '<p class="welcome-text">Ask a question, or start with one of these.</p>')
    idea = st.pills("Ideas", IDEAS, label_visibility="collapsed", key=f"ideas-{state.chat_no}")

typed = st.chat_input(
    "Describe what you need" if connected else "Sign in again to continue",
    disabled=not connected, max_chars=4000,
)
prompt = typed or idea
if prompt:
    user_says(prompt, len(state.history))
    with st.chat_message("assistant", avatar=BOT):
        with st.spinner("Thinking. The first answer can take a minute"):
            from langchain_core.messages import HumanMessage

            import assistant.agent as agent
        history = [*state.history, HumanMessage(prompt)]
        steps, used = st.empty(), []

        def show(name: str) -> None:
            used.append(name.replace("_", " "))
            steps.caption(":material/check: " + ", ".join(used))

        try:
            model = agent.make_model(*state.llm)
            st.write_stream(agent.answer(model, state.vi, history, show))
        except Exception as error:  # Gemini calls can fail in many ways
            logging.exception("Chat turn failed")
            st.error(agent.explain(error))
        else:
            state.history = history
            st.rerun()
