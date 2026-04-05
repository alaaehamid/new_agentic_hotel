import os
import time
from datetime import datetime
from typing import Optional, Dict, Any

import mlflow
from mlflow.tracking import MlflowClient
from langfuse import Langfuse
from langfuse.langchain import CallbackHandler

from backend.config import settings
from backend.utils.logger import logger

# ── MLflow Setup ──────────────────────────────────────────────────────────────
mlflow.set_tracking_uri(f"file://{os.path.abspath('mlruns')}")
EXPERIMENT_NAME = "hotel-booking-agent-v2"


def setup_mlflow() -> None:
    """
    Create or reuse the MLflow experiment safely.
    """
    try:
        client = MlflowClient()
        experiment = client.get_experiment_by_name(EXPERIMENT_NAME)

        if experiment is None:
            mlflow.set_experiment(EXPERIMENT_NAME)
            logger.info(f"✅ MLflow: Created experiment '{EXPERIMENT_NAME}'")

        elif experiment.lifecycle_stage == "deleted":
            mlflow.set_experiment("Default")
            logger.info("✅ MLflow: Target experiment was deleted, using 'Default'")

        else:
            mlflow.set_experiment(EXPERIMENT_NAME)
            logger.info(f"✅ MLflow: Using experiment '{EXPERIMENT_NAME}'")

    except Exception as e:
        logger.warning(f"MLflow setup failed: {e}")


setup_mlflow()

# ── Langfuse Singleton Client ────────────────────────────────────────────────
_langfuse_client: Optional[Langfuse] = None


def get_langfuse_client() -> Optional[Langfuse]:
    """
    Create the Langfuse client once and reuse it.
    """
    global _langfuse_client

    if _langfuse_client is not None:
        return _langfuse_client

    try:
        if not (
            getattr(settings, "LANGFUSE_PUBLIC_KEY", None)
            and getattr(settings, "LANGFUSE_SECRET_KEY", None)
            and getattr(settings, "LANGFUSE_HOST", None)
        ):
            logger.warning("Langfuse config missing. Check LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, LANGFUSE_HOST.")
            return None

        _langfuse_client = Langfuse(
            public_key=settings.LANGFUSE_PUBLIC_KEY,
            secret_key=settings.LANGFUSE_SECRET_KEY,
            host=settings.LANGFUSE_HOST,
        )
        logger.info("✅ Langfuse client created!")
        return _langfuse_client

    except Exception as e:
        logger.warning(f"Langfuse not available: {e}")
        return None


def get_langfuse_handler() -> Optional[CallbackHandler]:
    """
    Callback handler for LangChain / LangGraph calls.
    Pass this inside invoke(..., config={'callbacks': [handler]}).
    """
    client = get_langfuse_client()
    if not client:
        return None

    try:
        return CallbackHandler()
    except Exception as e:
        logger.warning(f"Could not create Langfuse callback handler: {e}")
        return None


# ── MLflow Logging ───────────────────────────────────────────────────────────
def trace_agent_run(
    user_message: str,
    agent_response: str,
    user_name: str = "",
    duration: float = 0.0,
    metadata: Optional[Dict[str, Any]] = None,
) -> None:
    """
    Log a chat run to MLflow.
    """
    try:
        with mlflow.start_run(
            run_name=f"chat_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        ):
            mlflow.log_param("user_name", user_name or "unknown")
            mlflow.log_param("user_message", user_message[:250])

            mlflow.log_metric("response_length", len(agent_response))
            mlflow.log_metric("duration_seconds", duration)

            if metadata:
                for key, value in metadata.items():
                    if value is not None:
                        mlflow.log_param(f"meta_{key}", str(value)[:250])

            mlflow.log_text(
                (
                    f"User: {user_message}\n"
                    f"Agent: {agent_response}\n"
                    f"Duration: {duration:.2f}s\n"
                    f"Metadata: {metadata or {}}\n"
                ),
                "conversation.txt",
            )

            logger.info(f"✅ MLflow: logged run! Duration: {duration:.2f}s")

    except Exception as e:
        logger.warning(f"MLflow logging failed: {e}")


# ── Langfuse Logging ─────────────────────────────────────────────────────────
def trace_langfuse(
    user_message: str,
    agent_response: str,
    user_name: str = "",
    duration: float = 0.0,
    metadata: Optional[Dict[str, Any]] = None,
    trace_name: str = "hotel-agent-chat",
    session_id: Optional[str] = None,
) -> None:
    """
    Send a proper trace to Langfuse so it appears clearly in the UI.
    """
    try:
        langfuse = get_langfuse_client()
        if not langfuse:
            return

        trace = langfuse.trace(
            name=trace_name,
            user_id=user_name or None,
            session_id=session_id,
            input={
                "user_message": user_message,
                "user_name": user_name,
            },
            output={
                "agent_response": agent_response,
            },
            metadata={
                "duration_seconds": duration,
                **(metadata or {}),
            },
        )

        # Optional child span so the trace is richer in the UI
        span = trace.span(
            name="response_generation",
            input={"user_message": user_message},
            output={"agent_response": agent_response},
            metadata={"duration_seconds": duration},
        )
        span.end()

        langfuse.flush()
        logger.info("✅ Langfuse: trace logged!")

    except Exception as e:
        logger.warning(f"Langfuse logging failed: {e}")


def trace_all(
    user_message: str,
    agent_response: str,
    user_name: str = "",
    duration: float = 0.0,
    metadata: Optional[Dict[str, Any]] = None,
    session_id: Optional[str] = None,
) -> None:
    """
    Log to both MLflow and Langfuse.
    """
    logger.info("📊 Starting observability tracing...")
    trace_agent_run(
        user_message=user_message,
        agent_response=agent_response,
        user_name=user_name,
        duration=duration,
        metadata=metadata,
    )
    trace_langfuse(
        user_message=user_message,
        agent_response=agent_response,
        user_name=user_name,
        duration=duration,
        metadata=metadata,
        session_id=session_id,
    )
    logger.info("📊 Tracing complete!")


# ── Small helper for timing blocks ───────────────────────────────────────────
class Timer:
    """
    Simple timer helper:
        timer = Timer()
        ...
        elapsed = timer.elapsed()
    """
    def __init__(self) -> None:
        self.start_time = time.perf_counter()

    def elapsed(self) -> float:
        return time.perf_counter() - self.start_time