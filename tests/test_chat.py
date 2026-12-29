import json
from urllib.parse import parse_qs

import httpx2
import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage
from langchain_core.outputs import ChatGenerationChunk
from streamlit.testing.v1 import AppTest

import assistant.agent
import assistant.connection as connection
from assistant.agent import answer
from assistant.connection import ConnectionProblem, VIConnection, clean_url
from assistant.vi_tools import make_tools


def fake_server(request: httpx2.Request) -> httpx2.Response:
    if request.url.path == "/SASLogon/oauth/token":
        form = parse_qs(request.content.decode())
        if form.get("password") == ["right"]:
            return httpx2.Response(200, json={"access_token": "t", "token_type": "bearer", "expires_in": 3600})
        return httpx2.Response(401, json={"error": "unauthorized"})
    assert request.headers["authorization"] == "Bearer t"
    return httpx2.Response(200, json=[{"name": "customer", "label": "Customer"}])


def connect(password="right"):
    return VIConnection("viya.example.test", "manasvi", password, transport=httpx2.MockTransport(fake_server))


class Scripted(GenericFakeChatModel):
    """Plays back fixed replies in pieces, as a real model does."""

    def _stream(self, messages, stop=None, run_manager=None, **kwargs):
        reply = next(self.messages)
        for piece in filter(None, reply.text.partition(" ")):
            yield ChatGenerationChunk(message=AIMessageChunk(piece))
        for i, c in enumerate(reply.tool_calls):
            part = {"name": c["name"], "args": json.dumps(c["args"]), "id": c["id"], "index": i}
            yield ChatGenerationChunk(message=AIMessageChunk("", tool_call_chunks=[part]))

    def bind_tools(self, tools, **kwargs):
        return self


def scripted(*_):
    return Scripted(messages=iter([
        AIMessage("", tool_calls=[{"id": "1", "name": "list_entities", "args": {}}]),
        AIMessage("You have one entity: Customer."),
    ]))


def test_right_and_wrong_password():
    connect().check()
    with pytest.raises(ConnectionProblem, match="Sign-in failed"):
        connect("wrong").check()


def test_password_is_not_in_text_forms():
    vi = connect()
    assert "right" not in repr(vi) + repr(vi._auth)


def test_only_https_addresses():
    assert clean_url("viya.example.test/SASVisualInvestigator/#x") == "https://viya.example.test"
    for bad in ("http://viya.example.test", "", "https://x:abc"):
        with pytest.raises(ConnectionProblem):
            clean_url(bad)


def test_agent_uses_tool_and_keeps_history():
    used, history = [], [HumanMessage("Which entities?")]
    text = "".join(answer(scripted(), connect(), history, used.append))
    assert used == ["list_entities"] and text == "You have one entity: Customer."
    assert "Customer (customer)" in history[2].text


@pytest.fixture
def app(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    original = connection.VIConnection.__init__

    def with_fake(self, *args, **kwargs):
        original(self, *args, **{**kwargs, "transport": httpx2.MockTransport(fake_server)})

    def check(model):
        if model == "bad":
            raise RuntimeError("400 API key not valid")

    monkeypatch.setattr(connection.VIConnection, "__init__", with_fake)
    monkeypatch.setattr(assistant.agent, "make_model", lambda key, name: "bad" if key == "bad" else scripted())
    monkeypatch.setattr(assistant.agent, "check_model", check)
    return AppTest.from_file("../streamlit_app.py", default_timeout=30).run()


def button(app, label):
    return next(b for b in app.button if b.label == label)


def press(app, label):
    button(app, label).click().run()
    assert not app.exception


def sign_in(app, password):
    for box, value in zip(app.text_input, ("viya.example.test", "manasvi", password), strict=True):
        box.input(value)
    press(app, "Connect")


def use_model(app, key):
    app.selectbox[0].select("gemini-3.8-flash")
    app.text_input[0].input(key)
    press(app, "Test and use")


def test_set_up_then_chat_then_new_chat_asks_again(app):
    assert not app.chat_input and button(app, "Begin chat").disabled and not app.selectbox
    sign_in(app, "wrong")
    assert app.session_state["light"] == "off" and app.error
    sign_in(app, "right")
    assert app.session_state["light"] == "on" and button(app, "Begin chat").disabled
    use_model(app, "bad")
    assert "did not accept the API key" in app.error[0].value and button(app, "Begin chat").disabled
    use_model(app, "secret-key")
    assert app.session_state["llm"] == ("secret-key", "gemini-3.8-flash") and not app.chat_input
    press(app, "Begin chat")
    app.chat_input[0].set_value("Which entities do we have?").run()
    assert not app.exception
    assert app.chat_message[-1].markdown[0].value == "You have one entity: Customer."
    saved = json.dumps([m.model_dump() for m in app.session_state["history"]], default=str)
    assert "right" not in saved and "secret-key" not in saved
    press(app, "New chat")
    assert app.session_state["light"] == "off" and app.session_state["llm"] is None
    assert app.session_state["history"] == [] and button(app, "Begin chat").disabled
    assert [box.value for box in app.text_input] == ["", "", ""]


def test_lost_link_asks_only_for_the_server_again(app):
    sign_in(app, "right")
    use_model(app, "k")
    press(app, "Begin chat")
    app.session_state["light"] = "lost"
    app.run()
    assert not app.exception and app.chat_input[0].disabled
    assert [box.value for box in app.text_input] == ["https://viya.example.test", "manasvi", ""]
    sign_in(app, "right")
    assert not app.chat_input[0].disabled


def test_app_key_is_used_when_left_empty(app, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "from-app")
    sign_in(app, "right")
    use_model(app, "")
    assert app.session_state["llm"][0] == "from-app"


def test_save_without_testing_never_calls_the_server(app, monkeypatch):
    def fail(self):
        raise AssertionError("called the server")

    monkeypatch.setattr(connection.VIConnection, "check", fail)
    for box, value in zip(app.text_input, ("viya.example.test", "manasvi", "right"), strict=True):
        box.input(value)
    press(app, "Save without testing")
    assert app.session_state["light"] == "saved"
    use_model(app, "k")
    press(app, "Begin chat")
    app.chat_input[0].set_value("Which entities do we have?").run()
    assert app.chat_message[-1].markdown[0].value == "You have one entity: Customer."


def test_tool_says_so_when_the_server_cannot_be_reached():
    def down(request):
        raise httpx2.ConnectTimeout("timed out", request=request)

    vi = VIConnection("viya.example.test", "manasvi", "right", transport=httpx2.MockTransport(down))
    assert make_tools(vi)[0].invoke({}).startswith("Failed: Could not reach")
