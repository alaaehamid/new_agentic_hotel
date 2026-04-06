from langchain_core.messages import AIMessage, ToolMessage
from backend.api.main import SESSION_STORE


def test_chat_rejects_blocked_input(client, monkeypatch):
    def fake_validate_input(message: str):
        return {
            "allowed": False,
            "message": "Blocked by input guardrail."
        }

    monkeypatch.setattr("backend.api.main.validate_input", fake_validate_input)

    response = client.post(
        "/chat",
        json={
            "message": "some bad request",
            "user_name": "Heba",
            "user_email": "heba@example.com"
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["response"] == "Blocked by input guardrail."
    assert "session_id" in data


def test_chat_returns_followup_when_intent_is_ask_followup(client, monkeypatch):
    def fake_validate_input(message: str):
        return {
            "allowed": True,
            "normalized_message": message
        }

    def fake_invoke(state: dict):
        return {
            "messages": [],
            "intent": "ask_followup",
            "missing_fields": ["location", "check_in"]
        }

    monkeypatch.setattr("backend.api.main.validate_input", fake_validate_input)
    monkeypatch.setattr("backend.api.main.hotel_agent.invoke", fake_invoke)
    monkeypatch.setattr("backend.api.main.sanitize_output", lambda text: text)

    response = client.post(
        "/chat",
        json={
            "message": "I want to book",
            "user_name": "Heba",
            "user_email": "heba@example.com"
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["response"] == "Please provide the location and check-in date."


def test_chat_prefers_tool_message_over_ai_message(client, monkeypatch):
    def fake_validate_input(message: str):
        return {
            "allowed": True,
            "normalized_message": message
        }

    def fake_invoke(state: dict):
        return {
            "messages": [
                AIMessage(content="Fallback AI reply"),
                ToolMessage(content="Tool-based hotel result", tool_call_id="test-call-id"),
            ],
            "intent": "search_hotels"
        }

    monkeypatch.setattr("backend.api.main.validate_input", fake_validate_input)
    monkeypatch.setattr("backend.api.main.hotel_agent.invoke", fake_invoke)
    monkeypatch.setattr("backend.api.main.sanitize_output", lambda text: text)

    response = client.post(
        "/chat",
        json={
            "message": "Find hotels in London",
            "user_name": "Heba",
            "user_email": "heba@example.com"
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["response"] == "Tool-based hotel result"


def test_chat_uses_ai_message_when_no_tool_message_exists(client, monkeypatch):
    def fake_validate_input(message: str):
        return {
            "allowed": True,
            "normalized_message": message
        }

    def fake_invoke(state: dict):
        return {
            "messages": [
                AIMessage(content="Here are some hotels in London.")
            ],
            "intent": "search_hotels"
        }

    monkeypatch.setattr("backend.api.main.validate_input", fake_validate_input)
    monkeypatch.setattr("backend.api.main.hotel_agent.invoke", fake_invoke)
    monkeypatch.setattr("backend.api.main.sanitize_output", lambda text: text)

    response = client.post(
        "/chat",
        json={
            "message": "Find hotels in London",
            "user_name": "Heba",
            "user_email": "heba@example.com"
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["response"] == "Here are some hotels in London."


def test_chat_returns_sanitized_backend_error(client, monkeypatch):
    def fake_validate_input(message: str):
        return {
            "allowed": True,
            "normalized_message": message
        }

    def fake_invoke(state: dict):
        raise RuntimeError("database exploded")

    monkeypatch.setattr("backend.api.main.validate_input", fake_validate_input)
    monkeypatch.setattr("backend.api.main.hotel_agent.invoke", fake_invoke)
    monkeypatch.setattr(
        "backend.api.main.sanitize_error_message",
        lambda e: "Something went wrong on the backend."
    )

    response = client.post(
        "/chat",
        json={
            "message": "Find hotels in London",
            "user_name": "Heba",
            "user_email": "heba@example.com"
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["response"] == "Something went wrong on the backend."


def test_chat_persists_session_between_requests(client, monkeypatch):
    def fake_validate_input(message: str):
        return {
            "allowed": True,
            "normalized_message": message
        }

    call_count = {"count": 0}

    def fake_invoke(state: dict):
        call_count["count"] += 1

        if call_count["count"] == 1:
            return {
                "messages": [AIMessage(content="Found hotels in London.")],
                "location": "London",
                "intent": "search_hotels"
            }

        return {
            "messages": [AIMessage(content=f"Using saved location: {state.get('location')}")],
            "location": state.get("location"),
            "intent": "search_hotels"
        }

    monkeypatch.setattr("backend.api.main.validate_input", fake_validate_input)
    monkeypatch.setattr("backend.api.main.hotel_agent.invoke", fake_invoke)
    monkeypatch.setattr("backend.api.main.sanitize_output", lambda text: text)

    first = client.post(
        "/chat",
        json={
            "message": "Find hotels in London",
            "user_name": "Heba",
            "user_email": "heba@example.com"
        },
    )
    assert first.status_code == 200

    session_id = first.json()["session_id"]

    second = client.post(
        "/chat",
        json={
            "message": "What about availability?",
            "user_name": "Heba",
            "user_email": "heba@example.com",
            "session_id": session_id
        },
    )
    assert second.status_code == 200
    assert second.json()["response"] == "Using saved location: London"
    assert SESSION_STORE[session_id]["location"] == "London"

"""
    This means your project now has:

✅ FastAPI endpoint tested
✅ Guardrails tested
✅ Agent invocation tested
✅ Session memory tested
✅ Error handling tested
✅ Tool vs AI response logic tested
"""