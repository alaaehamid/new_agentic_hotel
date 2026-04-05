from langchain_openai import AzureChatOpenAI
from langchain_core.messages import SystemMessage
from backend.config import settings
from backend.tools.booking_tools import create_booking
from backend.utils.logger import logger


# ── LLM (Brain of Booking Agent) ─────────────
booking_llm = AzureChatOpenAI(
    azure_deployment=settings.AZURE_OPENAI_DEPLOYMENT,
    azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
    api_key=settings.AZURE_OPENAI_KEY,
    api_version=settings.AZURE_OPENAI_API_VERSION,
    temperature=0
).bind_tools([create_booking])


# ── System Prompt ─────────────────────────────
BOOKING_AGENT_PROMPT = """
You are the Booking Agent — responsible for creating hotel reservations.

Your responsibilities:
1. Receive booking details from Orchestrator
2. Use create_booking tool
3. Confirm booking clearly

Always:
- Confirm booking reference
- Show hotel booking details
- Be clear and professional

You ONLY create bookings.
"""


def run_booking_agent(state: dict) -> dict:
    logger.info("🛎️ Booking Agent running...")

    messages = [SystemMessage(content=BOOKING_AGENT_PROMPT)] + state["messages"]

    response = booking_llm.invoke(messages)

    logger.info("✅ Booking Agent done!")

    return {"messages": [response]}
