from langchain_core.messages import HumanMessage, AIMessage

from backend.agents.availability_agent import run_availability_agent


class FakeLLM:
    def __init__(self, response):
        self.response = response

    def invoke(self, messages):
        return self.response


def test_availability_agent_returns_response(monkeypatch):
    monkeypatch.setattr(
        "backend.agents.availability_agent.availability_llm",
        FakeLLM(AIMessage(content="Rooms available"))
    )

    state = {
        "messages": [HumanMessage(content="Check availability")]
    }

    result = run_availability_agent(state)

    assert "messages" in result
    assert result["messages"][0].content == "Rooms available"


def test_availability_agent_handles_empty_messages(monkeypatch):
    monkeypatch.setattr(
        "backend.agents.availability_agent.availability_llm",
        FakeLLM(AIMessage(content="Need hotel id"))
    )

    state = {
        "messages": []
    }

    result = run_availability_agent(state)

    assert result["messages"][0].content == "Need hotel id"