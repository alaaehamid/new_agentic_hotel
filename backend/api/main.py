from fastapi import FastAPI
from pydantic import BaseModel
from langchain_core.messages import HumanMessage, ToolMessage, AIMessage
from backend.graph.graph import hotel_agent
from backend.utils.logger import logger
from backend.guardrails.input_guardrail import validate_input
from backend.guardrails.output_guardrail import sanitize_output, sanitize_error_message
import uuid



app = FastAPI()

# In-memory session store for development
SESSION_STORE = {}


class ChatRequest(BaseModel):
    message: str
    user_name: str = ""
    user_email: str = ""
    session_id: str = ""


def build_followup_question(missing_fields: list[str]) -> str:
    field_labels = {
        "location": "location",
        "hotel_id": "hotel ID",
        "check_in": "check-in date",
        "check_out": "check-out date",
        "guests": "number of guests",
        "room_type": "room type",
        "user_name": "your name",
        "user_email": "your email",
    }

    readable = [field_labels.get(f, f) for f in missing_fields]

    if not readable:
        return "Could you provide the missing booking details?"

    if len(readable) == 1:
        return f"Please provide the {readable[0]}."

    if len(readable) == 2:
        return f"Please provide the {readable[0]} and {readable[1]}."

    return (
        "Please provide the following missing details: "
        + ", ".join(readable[:-1])
        + f", and {readable[-1]}."
    )


def get_or_create_session(session_id: str, user_name: str, user_email: str) -> dict:
    if session_id not in SESSION_STORE:
        SESSION_STORE[session_id] = {
            "messages": [],
            "user_name": user_name or "",
            "user_email": user_email or "",
            "location": None,
            "hotel_id": None,
            "check_in": None,
            "check_out": None,
            "guests": None,
            "room_type": None,
            "room_type_id": None,
            "intent": None,
            "selected_agent": None,
            "missing_fields": [],
        }
    return SESSION_STORE[session_id]



@app.post("/chat")
def chat(request: ChatRequest):
    logger.info("📩 /chat request received")

    session_id = request.session_id or request.user_email or str(uuid.uuid4())
    state = get_or_create_session(session_id, request.user_name, request.user_email)

    # Keep latest profile details
    if request.user_name:
        state["user_name"] = request.user_name
    if request.user_email:
        state["user_email"] = request.user_email

    # Input guardrail
    guardrail_result = validate_input(request.message)
    if not guardrail_result["allowed"]:
        return {
            "response": guardrail_result["message"],
            "session_id": session_id
        }

    normalized_message = guardrail_result["normalized_message"]
    state["messages"].append(HumanMessage(content=normalized_message))

    logger.info(
        f"🧠 Session before invoke | "
        f"location={state.get('location')}, hotel_id={state.get('hotel_id')}, "
        f"check_in={state.get('check_in')}, check_out={state.get('check_out')}, "
        f"guests={state.get('guests')}, room_type={state.get('room_type')}"
    )

    # Run graph safely
    try:
        result = hotel_agent.invoke(state)
    except Exception as e:
        logger.exception("❌ Unhandled backend error during hotel_agent.invoke")
        return {
            "response": sanitize_error_message(e),
            "session_id": session_id
        }

    # Persist extracted scalar state
    for key in [
        "location",
        "hotel_id",
        "check_in",
        "check_out",
        "guests",
        "room_type",
        "room_type_id",
        "intent",
        "selected_agent",
        "missing_fields",
        "user_name",
        "user_email",
    ]:
        if key in result and result[key] is not None:
            state[key] = result[key]

    logger.info(
        f"🧠 Saved session state: "
        f"location={state.get('location')}, hotel_id={state.get('hotel_id')}, "
        f"check_in={state.get('check_in')}, check_out={state.get('check_out')}, "
        f"guests={state.get('guests')}, room_type={state.get('room_type')}, "
        f"intent={state.get('intent')}, missing_fields={state.get('missing_fields')}"
    )

    # Build reply
    if state.get("intent") == "ask_followup":
        reply = build_followup_question(state.get("missing_fields", []))

    elif state.get("intent") == "reject_request":
        reply = "I can help with hotel search, availability checks, bookings, and invoices."

    else:
        reply = None

        # Prefer tool output from this run only
        for msg in reversed(result.get("messages", [])):
            if isinstance(msg, ToolMessage):
                content = getattr(msg, "content", None)
                if isinstance(content, str) and content.strip():
                    reply = content
                    break

        # Otherwise use last AI message from this run only
        if not reply:
            for msg in reversed(result.get("messages", [])):
                if isinstance(msg, AIMessage):
                    content = getattr(msg, "content", None)
                    if isinstance(content, str) and content.strip():
                        reply = content
                        break

        if not reply:
            reply = "Sorry, I couldn't find a valid response."

    # Output guardrail
    reply = sanitize_output(reply)

    # Persist only conversational messages across turns
    state["messages"].append(AIMessage(content=reply))

    return {
        "response": reply,
        "session_id": session_id
    }