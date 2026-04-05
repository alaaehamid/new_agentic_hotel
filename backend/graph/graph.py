from dotenv import load_dotenv
load_dotenv()

from typing import Annotated, List
from typing_extensions import TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode

from backend.agents.search_availability_agent import run_search_availability_agent
from backend.agents.booking_agent import run_booking_agent
from backend.agents.orchestrator_agent import run_orchestrator_agent

from backend.tools.search_tools import search_hotels
from backend.tools.availability_tools import check_hotel_availability
from backend.tools.booking_tools import create_booking

from backend.utils.logger import logger


# ── State ─────────────────────────────────────
class HotelAgentState(TypedDict):

    messages: Annotated[List[BaseMessage], add_messages]

    user_name: str
    user_email: str

    location: str
    hotel_id: int
    check_in: str
    check_out: str
    guests: int
    room_type: str

    intent: str
    selected_agent: str
    missing_fields: list


# ── Tool Nodes ────────────────────────────────
search_availability_tools = ToolNode([
    search_hotels,
    check_hotel_availability
])

booking_tool_node = ToolNode([create_booking])


# ── Orchestrator Router ───────────────────────
def route_after_orchestrator(state: HotelAgentState):

    agent = state.get("selected_agent")

    logger.info(f"🧭 Routing after orchestrator with intent: {state.get('intent')}")

    if agent == "search_availability_agent":
        return "search_availability_agent"

    if agent == "booking_agent":
        return "booking_agent"

    return END


# ── Tool Routing ──────────────────────────────
def should_continue(state: HotelAgentState):

    last_message = state["messages"][-1]

    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"

    return END


# ── Build Graph ───────────────────────────────
def build_graph():

    graph = StateGraph(HotelAgentState)

    # ── Nodes ─────────────────────────────
    graph.add_node("orchestrator", run_orchestrator_agent)

    graph.add_node(
        "search_availability_agent",
        run_search_availability_agent
    )

    graph.add_node("booking_agent", run_booking_agent)

    graph.add_node("search_availability_tools", search_availability_tools)
    graph.add_node("booking_tools", booking_tool_node)


    # ── Entry Point ───────────────────────
    graph.set_entry_point("orchestrator")


    # ── Orchestrator Routing ──────────────
    graph.add_conditional_edges(
        "orchestrator",
        route_after_orchestrator,
        {
            "search_availability_agent": "search_availability_agent",
            "booking_agent": "booking_agent",
            END: END
        }
    )


    # ── Search + Availability Agent ───────
    graph.add_conditional_edges(
        "search_availability_agent",
        should_continue,
        {
            "tools": "search_availability_tools",
            END: END
        }
    )

    graph.add_edge("search_availability_tools", END)


    # ── Booking Agent ─────────────────────
    graph.add_conditional_edges(
        "booking_agent",
        should_continue,
        {
            "tools": "booking_tools",
            END: END
        }
    )

    graph.add_edge("booking_tools", END)


    return graph.compile()


# ── Create Agent ─────────────────────────────
hotel_agent = build_graph()

logger.info("✅ Hotel Agent Graph built successfully!")