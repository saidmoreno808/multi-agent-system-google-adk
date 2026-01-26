import os
import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from google.adk.runners import Runner
from google.genai import types
from libs.shared.logger import setup_logger, set_correlation_id
from libs.shared.config import settings
from libs.shared.metrics import (
    MetricsMiddleware, record_ai_usage, record_ai_call,
    record_error, get_metrics_response
)
from libs.shared.session import RedisSessionService
from libs.shared.adk_tools import deep_research_tool, document_qa_tool
from libs.shared.ai_client import create_agent
from libs.shared.guardrails import SecurityMiddleware
from libs.shared.messaging import (
    init_message_bus, get_message_bus, AgentMessage, EventType, MessageBus
)
from contextlib import asynccontextmanager

print("DEBUG: Starting main.py")

logger = setup_logger("coordinator_agent")
print("DEBUG: Logger setup")

# Store for async results (in production, use Redis)
_async_results: dict = {}

session_service = RedisSessionService()
print("DEBUG: Session Service initialized")

# 1. Define Agent with Function Tools using the AI Client Factory
# This supports both Gemini API Key (dev) and Vertex AI (prod)
print("DEBUG: Defining Agent")
agent = create_agent(
    name="coordinator",
    instruction="""
    Eres el Coordinador del Sistema Multi-Agente ADK.
    Tu trabajo es recibir consultas del usuario y delegar a los agentes especialistas:
    - Para analizar documentos PDF/imagenes o preguntas sobre ellos: Usa 'document_qa_tool'.
    - Para investigar en la web o consultar datos: Usa 'deep_research_tool'.
    - Si es un saludo o pregunta general, responde directamente.

    Siempre sintetiza la respuesta final para el usuario.
    """,
    tools=[deep_research_tool, document_qa_tool]
)

# 2. Initialize Runner with Redis Session Service
print("DEBUG: Initializing Runner")
try:
    runner = Runner(agent=agent, app_name="coordinator", session_service=session_service, auto_create_session=True)
    print("DEBUG: Runner Initialized Successfully")
except Exception as e:
    print(f"DEBUG: Error initializing Runner: {e}")
    raise e

async def handle_task_completion(message: AgentMessage) -> None:
    """Handle completion notifications from other agents."""
    logger.info(f"Received completion event: {message.event_type}")

    # Store result for potential retrieval
    correlation_id = message.correlation_id
    _async_results[correlation_id] = {
        "event_type": message.event_type,
        "source": message.source_agent,
        "payload": message.payload,
        "timestamp": message.timestamp
    }

    # Log the completion
    if message.event_type == EventType.RESEARCH_COMPLETE.value:
        logger.info(f"Research completed: {message.payload.get('research_id', 'unknown')}")
    elif message.event_type == EventType.DOCUMENT_PROCESSED.value:
        logger.info(f"Document processed: {message.payload.get('document_id', 'unknown')}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("DEBUG: Lifespan Startup")
    logger.info("Coordinator Agent Starting...")

    # Initialize message bus for receiving async notifications
    try:
        bus = await init_message_bus()

        # Subscribe to completion events from other agents
        await bus.subscribe_to_events(
            event_patterns=[
                "research.complete",
                "document.processed",
                "document.analysis.complete",
                "task.completed",
                "task.failed"
            ],
            queue_name="coordinator_events_subscriber",
            handler=handle_task_completion
        )

        logger.info("Coordinator connected to message bus")
    except Exception as e:
        logger.warning(f"Could not connect to message bus: {e}. Async features disabled.")

    yield

    # Cleanup
    try:
        bus = get_message_bus()
        await bus.disconnect()
    except Exception:
        pass

    print("DEBUG: Lifespan Shutdown")
    logger.info("Coordinator Agent Shutting Down...")

app = FastAPI(title="Coordinator Agent", lifespan=lifespan)
app.add_middleware(MetricsMiddleware, agent_name="coordinator")
app.add_middleware(SecurityMiddleware)

class ChatRequest(BaseModel):
    message: str
    session_id: str = "default_session"

@app.post("/chat")
async def chat(request: ChatRequest):
    set_correlation_id()
    logger.info(f"Received chat request: {request.message}")

    try:
        # Construct User Content
        user_msg = types.UserContent(parts=[types.Part.from_text(text=request.message)])

        response_text = ""
        total_input_tokens = 0
        total_output_tokens = 0

        # Execute Runner
        async for event in runner.run_async(
            user_id="user_default",
            session_id=request.session_id,
            new_message=user_msg
        ):
            # Process streaming events (Model Turn)
            if hasattr(event, "content") and event.content:
                 # Check for parts
                 if hasattr(event.content, "parts") and event.content.parts:
                    for part in event.content.parts:
                        if hasattr(part, "text") and part.text:
                            response_text += part.text

            # Extract token usage if available
            if hasattr(event, "usage_metadata") and event.usage_metadata:
                if hasattr(event.usage_metadata, "prompt_token_count"):
                    total_input_tokens += event.usage_metadata.prompt_token_count or 0
                if hasattr(event.usage_metadata, "candidates_token_count"):
                    total_output_tokens += event.usage_metadata.candidates_token_count or 0

        # Record AI metrics
        record_ai_call("coordinator", settings.MODEL_NAME, "success")
        if total_input_tokens > 0 or total_output_tokens > 0:
            record_ai_usage("coordinator", settings.MODEL_NAME, total_input_tokens, total_output_tokens)
        else:
            # Estimate tokens if not provided (rough estimation: 4 chars per token)
            estimated_input = len(request.message) // 4
            estimated_output = len(response_text) // 4
            record_ai_usage("coordinator", settings.MODEL_NAME, estimated_input, estimated_output)

        if not response_text:
            response_text = "[Sistema] Procesando solicitud..." # Fallback

        logger.info(f"Agent response: {response_text[:200]}...")
        return {"response": response_text}

    except Exception as e:
        logger.error(f"Error in chat: {e}", exc_info=True)
        record_ai_call("coordinator", settings.MODEL_NAME, "error")
        record_error("coordinator", type(e).__name__)
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health():
    return {"status": "ok", "agent": "coordinator"}

@app.get("/")
async def root():
    """Root endpoint for immediate visibility."""
    return {
        "message": "Coordinator Agent is running",
        "status": "ok",
        "agent": "coordinator",
        "docs_url": "/docs"
    }


@app.get("/async-results")
async def get_async_results():
    """Retrieve results from async agent operations."""
    return {
        "pending_results": len(_async_results),
        "results": list(_async_results.values())[-10:]  # Last 10 results
    }


@app.get("/async-results/{correlation_id}")
async def get_async_result(correlation_id: str):
    """Retrieve a specific async result by correlation ID."""
    if correlation_id in _async_results:
        return _async_results[correlation_id]
    raise HTTPException(status_code=404, detail="Result not found")

@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint."""
    return get_metrics_response()

if __name__ == "__main__":
    print("DEBUG: Starting Uvicorn")
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 8001)))
