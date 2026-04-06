from langchain_core.messages import HumanMessage, AIMessage

from backend.agents.search_availability_agent import run_search_availability_agent


class FakeLLM:
    def __init__(self, response):
        self.response = response

    def invoke(self, messages):
        return self.response


def test_search_availability_agent_returns_ai_response(monkeypatch):
    fake_llm = FakeLLM(AIMessage(content="I found hotels in London."))

    monkeypatch.setattr(
        "backend.agents.search_availability_agent.search_availability_llm",
        fake_llm,
    )

    state = {
        "messages": [HumanMessage(content="Find hotels in London")]
    }

    result = run_search_availability_agent(state)

    assert "messages" in result
    assert result["messages"][0].content == "I found hotels in London."


def test_search_availability_agent_handles_empty_messages(monkeypatch):
    fake_llm = FakeLLM(AIMessage(content="Please provide location."))

    monkeypatch.setattr(
        "backend.agents.search_availability_agent.search_availability_llm",
        fake_llm,
    )

    state = {
        "messages": []
    }

    result = run_search_availability_agent(state)

    assert "messages" in result
    assert result["messages"][0].content == "Please provide location."


def test_search_availability_agent_passes_system_and_user_messages(monkeypatch):
    captured = {}

    class CaptureLLM:
        def invoke(self, messages):
            captured["messages"] = messages
            return AIMessage(content="Done")

    monkeypatch.setattr(
        "backend.agents.search_availability_agent.search_availability_llm",
        CaptureLLM(),
    )

    state = {
        "messages": [HumanMessage(content="Check availability")]
    }

    result = run_search_availability_agent(state)

    assert result["messages"][0].content == "Done"
    assert len(captured["messages"]) == 2