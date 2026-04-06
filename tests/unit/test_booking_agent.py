from langchain_core.messages import HumanMessage, AIMessage

from backend.agents.booking_agent import run_booking_agent


class FakeLLM:
    def __init__(self, response):
        self.response = response

    def invoke(self, messages):
        return self.response


def test_booking_agent_returns_response(monkeypatch):

    monkeypatch.setattr(
        "backend.agents.booking_agent.booking_llm",
        FakeLLM(AIMessage(content="Booking confirmed"))
    )

    state = {
        "messages": [HumanMessage(content="Book hotel")]
    }

    result = run_booking_agent(state)

    assert "messages" in result
    assert result["messages"][0].content == "Booking confirmed"


def test_booking_agent_handles_empty_messages(monkeypatch):

    monkeypatch.setattr(
        "backend.agents.booking_agent.booking_llm",
        FakeLLM(AIMessage(content="Need booking details"))
    )

    state = {
        "messages": []
    }

    result = run_booking_agent(state)

    assert result["messages"][0].content == "Need booking details"