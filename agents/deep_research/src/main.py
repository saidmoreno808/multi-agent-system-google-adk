import os
import uvicorn
import asyncio
from fastapi import FastAPI, HTTPException, BackgroundTasks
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
from google.adk.tools import google_search  # Official ADK tool (uses Gemini grounding)
from libs.shared.ai_client import create_agent
from libs.shared.guardrails import SecurityMiddleware
from libs.shared.messaging import (
    init_message_bus, get_message_bus, notify_research_complete,
    AgentMessage, EventType, MessageBus
)
from contextlib import asynccontextmanager

logger = setup_logger("deep_research_agent")
_message_consumer_task = None

session_service = RedisSessionService()

# 1. Define Agent with Google Search Tool (uses Gemini's built-in grounding)
agent = create_agent(
    name="deep_research",
    instruction="""
    Eres un investigador experto con acceso a búsqueda web en tiempo real.
    Tu objetivo es buscar información actualizada en la web para responder consultas.

    IMPORTANTE: Usa la herramienta 'google_search' para CADA consulta de investigación.

    Proceso de investigación:
    1. Analiza la consulta e identifica los términos clave de búsqueda
    2. USA google_search para buscar información actualizada
    3. Analiza los resultados de la búsqueda
    4. Proporciona un reporte estructurado con:
       - Resumen ejecutivo
       - Hallazgos clave (con datos específicos de las fuentes)
       - Análisis e insights
       - Recomendaciones (si aplica)
       - Fuentes consultadas (lista las URLs reales encontradas)

    Siempre cita las fuentes reales de donde obtuviste la información.
    """,
    tools=[google_search]
)

# 2. Initialize Runner
runner = Runner(agent=agent, app_name="deep_research", session_service=session_service, auto_create_session=True)

async def handle_research_request(message: AgentMessage) -> None:
    """Handle async research requests from other agents using google_search tool."""
    logger.info(f"Received async research request: {message.event_type}")

    payload = message.payload
    topics = payload.get("topics", [])
    context = payload.get("context", "")
    depth = payload.get("depth", "quick")

    if not topics:
        logger.warning("Received research request with no topics")
        return

    # Combine topics into a research query
    query = f"Investiga los siguientes temas en el contexto de '{context}': {', '.join(topics)}"

    try:
        import uuid
        import re
        session_id = str(uuid.uuid4())

        # Use the agent with google_search tool
        research_prompt = f"""
        Usa google_search para investigar: {query}
        Profundidad: {depth}
        Proporciona un resumen con fuentes.
        """

        user_msg = types.UserContent(parts=[types.Part.from_text(text=research_prompt)])

        response_text = ""
        async for event in runner.run_async(
            user_id="user_default",
            session_id=session_id,
            new_message=user_msg
        ):
            if hasattr(event, "content") and event.content and event.content.parts:
                for part in event.content.parts:
                    if part.text:
                        response_text += part.text

        # Extract URLs from response
        urls = re.findall(r'https?://[^\s\)\]\"\']+', response_text)
        sources = list(set(urls))[:10]

        # Notify completion
        await notify_research_complete(
            source_agent="deep_research",
            research_id=message.correlation_id,
            findings={"summary": response_text[:1000]},
            sources=sources
        )
        logger.info(f"Async research completed for correlation_id: {message.correlation_id}")

    except Exception as e:
        logger.error(f"Error in async research: {e}", exc_info=True)


async def handle_document_processed(message: AgentMessage) -> None:
    """
    Handle notifications when documents are processed.
    Automatically starts research on extracted topics if configured.
    """
    logger.info(f"Received document processed notification")

    payload = message.payload
    topics = payload.get("extracted_topics", [])
    requires_research = payload.get("requires_research", False)
    document_id = payload.get("document_id", "unknown")

    if requires_research and topics:
        logger.info(f"Auto-starting research for document {document_id} topics: {topics}")

        try:
            import uuid
            import re
            session_id = str(uuid.uuid4())

            # Use the agent with google_search tool
            research_prompt = f"""
            Usa google_search para investigar y proporcionar contexto sobre: {', '.join(topics)}
            Genera un resumen breve con las fuentes encontradas.
            """

            user_msg = types.UserContent(parts=[types.Part.from_text(text=research_prompt)])

            response_text = ""
            async for event in runner.run_async(
                user_id="user_default",
                session_id=session_id,
                new_message=user_msg
            ):
                if hasattr(event, "content") and event.content and event.content.parts:
                    for part in event.content.parts:
                        if part.text:
                            response_text += part.text

            # Extract URLs from response
            urls = re.findall(r'https?://[^\s\)\]\"\']+', response_text)
            sources = list(set(urls))[:10]

            await notify_research_complete(
                source_agent="deep_research",
                research_id=f"auto-{document_id}",
                findings={"summary": response_text[:1000]},
                sources=sources
            )
        except Exception as e:
            logger.error(f"Error in auto-research: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _message_consumer_task
    logger.info("Deep Research Agent Starting...")

    # Initialize message bus and subscribe to events
    try:
        bus = await init_message_bus()

        # Subscribe to research requests
        await bus.subscribe_to_queue(
            MessageBus.QUEUE_RESEARCH,
            handle_research_request
        )

        # Subscribe to document processed events for auto-research
        await bus.subscribe_to_events(
            event_patterns=["document.processed", "research.requested"],
            queue_name="research_events_subscriber",
            handler=handle_document_processed
        )

        logger.info("Message bus connected and subscribed to events")
    except Exception as e:
        logger.warning(f"Could not connect to message bus: {e}. Async features disabled.")

    yield

    # Cleanup
    try:
        bus = get_message_bus()
        await bus.disconnect()
    except Exception:
        pass
    logger.info("Deep Research Agent Shutting Down...")

app = FastAPI(title="Deep Research Agent", lifespan=lifespan)
app.add_middleware(MetricsMiddleware, agent_name="deep_research")
app.add_middleware(SecurityMiddleware)


class ResearchRequest(BaseModel):
    query: str
    depth: str = "deep"  # "quick" or "deep"
    max_iterations: int = 3


@app.post("/research")
async def research(request: ResearchRequest, background_tasks: BackgroundTasks):
    set_correlation_id()
    logger.info(f"Starting research on: {request.query} (depth={request.depth})")

    try:
        import uuid
        import re
        session_id = str(uuid.uuid4())

        # Build research prompt that instructs the agent to use google_search
        research_prompt = f"""
        Realiza una investigación exhaustiva sobre el siguiente tema:

        TEMA DE INVESTIGACIÓN: {request.query}

        INSTRUCCIONES:
        1. USA la herramienta google_search para buscar información actualizada sobre este tema
        2. Analiza los resultados encontrados
        3. Genera un reporte estructurado con:
           - Resumen Ejecutivo
           - Hallazgos Clave (con datos específicos)
           - Análisis e Insights
           - Recomendaciones
           - Lista de Fuentes (URLs reales)

        Profundidad de investigación: {request.depth}
        """

        user_msg = types.UserContent(parts=[types.Part.from_text(text=research_prompt)])

        response_text = ""
        total_input_tokens = 0
        total_output_tokens = 0
        grounding_sources = []

        async for event in runner.run_async(
            user_id="user_default",
            session_id=session_id,
            new_message=user_msg
        ):
            if hasattr(event, "content") and event.content and event.content.parts:
                for part in event.content.parts:
                    if part.text:
                        response_text += part.text

            # Extract grounding metadata (sources from google_search)
            if hasattr(event, "grounding_metadata") and event.grounding_metadata:
                if hasattr(event.grounding_metadata, "search_entry_point"):
                    logger.info("Google Search grounding detected")
                if hasattr(event.grounding_metadata, "grounding_chunks"):
                    for chunk in event.grounding_metadata.grounding_chunks:
                        if hasattr(chunk, "web") and chunk.web:
                            grounding_sources.append({
                                "title": getattr(chunk.web, "title", ""),
                                "uri": getattr(chunk.web, "uri", "")
                            })

            # Extract token usage if available
            if hasattr(event, "usage_metadata") and event.usage_metadata:
                if hasattr(event.usage_metadata, "prompt_token_count"):
                    total_input_tokens += event.usage_metadata.prompt_token_count or 0
                if hasattr(event.usage_metadata, "candidates_token_count"):
                    total_output_tokens += event.usage_metadata.candidates_token_count or 0

        # Extract URLs from response text as fallback
        urls_in_response = re.findall(r'https?://[^\s\)\]\"\']+', response_text)
        all_sources = list(set(urls_in_response))

        # Add grounding sources
        for src in grounding_sources:
            if src.get("uri") and src["uri"] not in all_sources:
                all_sources.append(src["uri"])

        # Record AI metrics
        record_ai_call("deep_research", settings.MODEL_NAME, "success")
        if total_input_tokens > 0 or total_output_tokens > 0:
            record_ai_usage("deep_research", settings.MODEL_NAME, total_input_tokens, total_output_tokens)
        else:
            estimated_input = len(research_prompt) // 4
            estimated_output = len(response_text) // 4
            record_ai_usage("deep_research", settings.MODEL_NAME, estimated_input, estimated_output)

        logger.info(f"Research completed. Sources found: {len(all_sources)}, Grounding sources: {len(grounding_sources)}")

        # Notify completion asynchronously
        try:
            await notify_research_complete(
                source_agent="deep_research",
                research_id=session_id,
                findings={"summary": response_text[:1000]},
                sources=all_sources[:10]
            )
        except Exception as e:
            logger.warning(f"Could not send completion notification: {e}")

        return {
            "summary": response_text,
            "session_id": session_id,
            "research_metadata": {
                "depth": request.depth,
                "iterations": 1,
                "sources_count": len(all_sources),
                "sources": all_sources[:10],
                "grounding_sources": grounding_sources[:5]
            }
        }

    except Exception as e:
        logger.error(f"Error in research: {e}", exc_info=True)
        record_ai_call("deep_research", settings.MODEL_NAME, "error")
        record_error("deep_research", type(e).__name__)
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health():
    return {"status": "ok", "agent": "deep_research"}

@app.get("/")
async def root():
    """Root endpoint for immediate visibility."""
    return {
        "message": "Deep Research Agent is running",
        "status": "ok",
        "agent": "deep_research",
        "docs_url": "/docs"
    }

@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint."""
    return get_metrics_response()

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8003))
    uvicorn.run(app, host="0.0.0.0", port=port)
