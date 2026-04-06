from langchain_core.messages import HumanMessage

from backend.agents.orchestrator_agent import run_orchestrator_agent


class FakeDecision:
    def __init__(
        self,
        intent="search_hotels",
        location=None,
        hotel_id=None,
        check_in=None,
        check_out=None,
        guests=None,
        room_type=None,
        missing_fields=None,
    ):
        self.intent = intent
        self.location = location
        self.hotel_id = hotel_id
        self.check_in = check_in
        self.check_out = check_out
        self.guests = guests
        self.room_type = room_type
        self.missing_fields = missing_fields or []


class FakeLLM:
    def __init__(self, decision):
        self.decision = decision

    def invoke(self, messages):
        return self.decision


def test_orchestrator_returns_search_intent(monkeypatch):
    monkeypatch.setattr(
        "backend.agents.orchestrator_agent.orchestrator_llm",
        FakeLLM(FakeDecision(intent="search_hotels", location="London")),
    )

    state = {
        "messages": [HumanMessage(content="Find hotels in London")]
    }

    result = run_orchestrator_agent(state)

    assert result["intent"] == "search_hotels"
    assert result["location"] == "London"
    assert result["selected_agent"] == "search_availability_agent"
    assert result["missing_fields"] == []


def test_orchestrator_turns_search_into_followup_when_location_missing(monkeypatch):
    monkeypatch.setattr(
        "backend.agents.orchestrator_agent.orchestrator_llm",
        FakeLLM(FakeDecision(intent="search_hotels")),
    )

    state = {
        "messages": [HumanMessage(content="Find me a hotel")]
    }

    result = run_orchestrator_agent(state)

    assert result["intent"] == "ask_followup"
    assert "location" in result["missing_fields"]
    assert result["selected_agent"] == "response_agent"


def test_orchestrator_turns_booking_into_followup_when_required_fields_missing(monkeypatch):
    monkeypatch.setattr(
        "backend.agents.orchestrator_agent.orchestrator_llm",
        FakeLLM(FakeDecision(intent="create_booking")),
    )

    state = {
        "messages": [HumanMessage(content="Book it for me")]
    }

    result = run_orchestrator_agent(state)

    assert result["intent"] == "ask_followup"
    assert "hotel_id" in result["missing_fields"]
    assert "check_in" in result["missing_fields"]
    assert "check_out" in result["missing_fields"]
    assert "guests" in result["missing_fields"]
    assert "room_type" in result["missing_fields"]
    assert "user_name" in result["missing_fields"]
    assert "user_email" in result["missing_fields"]
    assert result["selected_agent"] == "response_agent"