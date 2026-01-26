import os
import uvicorn
import asyncio
import re
from fastapi import FastAPI, UploadFile, File, Request, HTTPException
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
from libs.shared.ai_client import create_agent
from libs.shared.guardrails import SecurityMiddleware
from libs.shared.messaging import (
    init_message_bus, get_message_bus, notify_document_processed,
    request_research, AgentMessage, EventType, MessageBus
)
from contextlib import asynccontextmanager

logger = setup_logger("document_intel_agent")
message_bus_task = None

session_service = RedisSessionService()
# session_service = MemorySessionService()

# 1. Define Agent using the AI Client Factory
# This supports both Gemini API Key (dev) and Vertex AI (prod)
agent = create_agent(
    name="document_intel",
    instruction="""
    Eres un analista de documentos experto.
    Tu tarea es extraer informacion clave de documentos proporcionados y resumirla.
    Identifica fechas, montos, entidades y temas principales.
    Proporciona un analisis estructurado con:
    - Resumen ejecutivo
    - Puntos clave identificados
    - Entidades mencionadas (personas, organizaciones, lugares)
    - Fechas y cifras relevantes

    Si el usuario hace preguntas sobre un documento ya analizado, usa el contexto proporcionado para responder con precision.
    """
)

# 2. Initialize Runner
runner = Runner(agent=agent, app_name="document_intel", session_service=session_service, auto_create_session=True)

@asynccontextmanager
async def lifespan(app: FastAPI):
    global message_bus_task
    logger.info("Document Intel Agent Starting...")

    # Initialize message bus for async communication
    try:
        bus = await init_message_bus()
        logger.info("Message bus connected for Document Intel Agent")
    except Exception as e:
        logger.warning(f"Could not connect to message bus: {e}. Async features disabled.")

    yield

    # Cleanup
    try:
        bus = get_message_bus()
        await bus.disconnect()
    except Exception:
        pass
    logger.info("Document Intel Agent Shutting Down...")

app = FastAPI(title="Document Intel Agent", lifespan=lifespan)
app.add_middleware(MetricsMiddleware, agent_name="document_intel")
app.add_middleware(SecurityMiddleware)


def _extract_topics_from_analysis(analysis_text: str) -> list[str]:
    """
    Extract key topics from the document analysis for potential research.
    Uses simple heuristics to identify important terms and concepts.
    """
    topics = []

    # Look for section headers (## or ** formatting)
    header_patterns = [
        r'\*\*([^*]+)\*\*',  # **Header**
        r'##\s+(.+)',         # ## Header
        r'###\s+(.+)',        # ### Header
    ]

    for pattern in header_patterns:
        matches = re.findall(pattern, analysis_text)
        topics.extend([m.strip() for m in matches if len(m.strip()) > 3])

    # Look for key phrases after ":" or "-"
    key_phrase_pattern = r'(?:^|\n)\s*[-•]\s*([^:\n]{5,50}):'
    key_phrases = re.findall(key_phrase_pattern, analysis_text)
    topics.extend([p.strip() for p in key_phrases])

    # Deduplicate and limit to top 5 topics
    seen = set()
    unique_topics = []
    for topic in topics:
        topic_lower = topic.lower()
        if topic_lower not in seen and len(topic) > 3:
            seen.add(topic_lower)
            unique_topics.append(topic)
            if len(unique_topics) >= 5:
                break

    return unique_topics

@app.post("/process")
async def process_document(file: UploadFile = File(...)):
    set_correlation_id()
    logger.info(f"Processing file: {file.filename}")

    try:
        content = await file.read()
        mime_type = file.content_type or "application/pdf"
        
        # Save to temp file for upload
        import tempfile
        import shutil
        from pathlib import Path
        
        with tempfile.NamedTemporaryFile(delete=False, suffix=Path(file.filename).suffix) as tmp_file:
            tmp_file.write(content)
            tmp_path = tmp_file.name
            
        try:
            # Upload to Gemini File API
            # Initialize Client based on settings
            from google.genai import Client
            
            client_kwargs = {}
            if settings.GEMINI_API_KEY:
                client_kwargs["api_key"] = settings.GEMINI_API_KEY
            if settings.USE_VERTEX_AI:
                client_kwargs["vertexai"] = True
                client_kwargs["project"] = settings.GCP_PROJECT_ID
                client_kwargs["location"] = settings.GCP_REGION
                
            client = Client(**client_kwargs)
            
            logger.info(f"Uploading file {file.filename} to Gemini File API...")
            upload_result = client.files.upload(
                file=tmp_path,
                config={"display_name": file.filename, "mime_type": mime_type}
            )
            logger.info(f"File uploaded successfully. URI: {upload_result.uri}")
            
            # Create content with URI reference
            file_part = types.Part.from_uri(file_uri=upload_result.uri, mime_type=mime_type)
            prompt = "Analiza este documento y extrae los puntos clave."
            text_part = types.Part.from_text(text=prompt)

            user_msg = types.UserContent(parts=[file_part, text_part])
            
            # Store artifact reference in session state if possible, though user_msg already has it
            # We can't easily access context.state here outside of a tool execution.
            # But the URI in user_msg is sufficient for the model.

        finally:
            # Cleanup temp file
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

        # Generate session ID
        import uuid
        session_id = str(uuid.uuid4())

        response_text = ""
        total_input_tokens = 0
        total_output_tokens = 0

        async for event in runner.run_async(
            user_id="user_default",
            session_id=session_id,
            new_message=user_msg
        ):
             # DEBUG: Inspect event object
             # if total_input_tokens == 0: # Print only once
             #     logger.info(f"DEBUG Event attributes: {dir(event)}")
             
             if hasattr(event, "content") and event.content and event.content.parts:
                for part in event.content.parts:
                    if part.text:
                        response_text += part.text

             # Extract token usage if available
             if hasattr(event, "usage_metadata") and event.usage_metadata:
                 if hasattr(event.usage_metadata, "prompt_token_count"):
                     total_input_tokens += event.usage_metadata.prompt_token_count or 0
                 if hasattr(event.usage_metadata, "candidates_token_count"):
                     total_output_tokens += event.usage_metadata.candidates_token_count or 0

        # Record AI metrics
        record_ai_call("document_intel", settings.MODEL_NAME, "success")
        if total_input_tokens > 0 or total_output_tokens > 0:
            record_ai_usage("document_intel", settings.MODEL_NAME, total_input_tokens, total_output_tokens)
        else:
            estimated_input = (len(content) // 4000) + (len(prompt) // 4) # Estimate based on simpler logic
            estimated_output = len(response_text) // 4
            record_ai_usage("document_intel", settings.MODEL_NAME, estimated_input, estimated_output)

        # Extract key topics BEFORE saving session (needed for document context)
        extracted_topics = _extract_topics_from_analysis(response_text)

        # Store document context directly in Redis for later retrieval
        # Using a simple key-value approach to avoid Session model deserialization issues
        try:
            import json
            from redis import Redis
            redis_client = Redis.from_url(settings.REDIS_URL, decode_responses=True)

            document_context = f"""
DOCUMENTO: {file.filename}
FECHA DE ANALISIS: {session_id[:8]}

ANALISIS COMPLETO:
{response_text}

TEMAS EXTRAIDOS: {', '.join(extracted_topics)}
"""
            context_key = f"doc_context:{session_id}"
            context_data = json.dumps({
                "document_context": document_context,
                "document_filename": file.filename,
                "document_analysis": response_text,
                "extracted_topics": extracted_topics
            })
            redis_client.set(context_key, context_data)
            redis_client.expire(context_key, 86400)  # 24 hour TTL
            logger.info(f"Document context saved to Redis key: {context_key}")
        except Exception as e:
            logger.error(f"Failed to save document context to Redis: {e}", exc_info=True)


        logger.info("Document analysis completed.")

        # Notify other agents asynchronously about the processed document
        try:
            await notify_document_processed(
                source_agent="document_intel",
                document_id=session_id,
                analysis_summary=response_text[:500],  # First 500 chars as summary
                extracted_topics=extracted_topics
            )
            logger.info(f"Notified other agents about processed document. Topics: {extracted_topics}")
        except Exception as e:
            logger.warning(f"Could not send async notification: {e}")

        return {
            "analysis": response_text,
            "session_id": session_id,
            "filename": file.filename,
            "extracted_topics": extracted_topics
        }

    except Exception as e:
        logger.error(f"Error processing document: {e}", exc_info=True)
        record_ai_call("document_intel", settings.MODEL_NAME, "error")
        record_error("document_intel", type(e).__name__)
        raise HTTPException(status_code=500, detail=str(e))

class QueryRequest(BaseModel):
    query: str
    session_id: str
    file_id: str = None # Optional, if we supported file retrieval by ID

@app.post("/query")
async def query_document(request: QueryRequest):
    set_correlation_id()
    logger.info(f"Querying document session {request.session_id}: {request.query}")

    # Load document context directly from Redis
    document_context = ""
    try:
        import json
        from redis import Redis
        redis_client = Redis.from_url(settings.REDIS_URL, decode_responses=True)

        context_key = f"doc_context:{request.session_id}"
        context_data = redis_client.get(context_key)
        if context_data:
            parsed = json.loads(context_data)
            document_context = parsed.get("document_context", "")
            logger.info(f"DEBUG: Document context loaded from Redis (len={len(document_context)})")
        else:
            logger.info(f"DEBUG: No document context found for session {request.session_id}")
    except Exception as e:
        logger.warning(f"Error loading document context from Redis: {e}")

    try:
        # Include document context in the query if available
        if document_context:
            enhanced_query = f"""
CONTEXTO DEL DOCUMENTO PREVIAMENTE ANALIZADO:
{document_context}

PREGUNTA DEL USUARIO:
{request.query}

Responde basándote en el análisis del documento anterior.
"""
            logger.info("Using enhanced query with document context")
        else:
            enhanced_query = request.query
            logger.info("No document context available, using raw query")

        user_msg = types.UserContent(parts=[types.Part.from_text(text=enhanced_query)])

        response_text = ""
        total_input_tokens = 0
        total_output_tokens = 0

        async for event in runner.run_async(
            user_id="user_default",
            session_id=request.session_id,
            new_message=user_msg
        ):
             if hasattr(event, "content") and event.content and event.content.parts:
                for part in event.content.parts:
                    if part.text:
                        response_text += part.text

             if hasattr(event, "usage_metadata") and event.usage_metadata:
                 if hasattr(event.usage_metadata, "prompt_token_count"):
                     total_input_tokens += event.usage_metadata.prompt_token_count or 0
                 if hasattr(event.usage_metadata, "candidates_token_count"):
                     total_output_tokens += event.usage_metadata.candidates_token_count or 0

        # Record AI metrics
        record_ai_call("document_intel", settings.MODEL_NAME, "success")
        if total_input_tokens > 0 or total_output_tokens > 0:
            record_ai_usage("document_intel", settings.MODEL_NAME, total_input_tokens, total_output_tokens)
        else:
            estimated_input = len(request.query) // 4
            estimated_output = len(response_text) // 4
            record_ai_usage("document_intel", settings.MODEL_NAME, estimated_input, estimated_output)

        return {"response": response_text}

    except Exception as e:
        logger.error(f"Error querying document: {e}", exc_info=True)
        record_ai_call("document_intel", settings.MODEL_NAME, "error")
        record_error("document_intel", type(e).__name__)
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health():
    return {"status": "ok", "agent": "document_intel"}

@app.get("/")
async def root():
    """Root endpoint for immediate visibility."""
    return {
        "message": "Document Intel Agent is running",
        "status": "ok",
        "agent": "document_intel",
        "docs_url": "/docs"
    }

@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint."""
    return get_metrics_response()

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8002))
    uvicorn.run(app, host="0.0.0.0", port=port)
