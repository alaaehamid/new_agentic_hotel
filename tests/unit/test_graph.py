from types import SimpleNamespace
from langgraph.graph import END

from backend.graph.graph import route_after_orchestrator, should_continue


def test_route_after_orchestrator_to_search_availability_agent():
    state = {
        "selected_agent": "search_availability_agent",
        "intent": "search_hotels",
    }
    assert route_after_orchestrator(state) == "search_availability_agent"


def test_route_after_orchestrator_to_booking_agent():
    state = {
        "selected_agent": "booking_agent",
        "intent": "create_booking",
    }
    assert route_after_orchestrator(state) == "booking_agent"


def test_route_after_orchestrator_to_end_when_no_agent():
    state = {
        "selected_agent": "",
        "intent": "unknown",
    }
    assert route_after_orchestrator(state) == END


def test_should_continue_returns_tools_when_tool_calls_exist():
    msg = SimpleNamespace(
        content="",
        tool_calls=[{"name": "search_hotels"}]
    )
    state = {"messages": [msg]}
    assert should_continue(state) == "tools"


def test_should_continue_returns_end_when_no_tool_calls():
    msg = SimpleNamespace(
        content="done",
        tool_calls=[]
    )
    state = {"messages": [msg]}
    assert should_continue(state) == END