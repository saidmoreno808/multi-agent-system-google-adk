"""
AI Client Factory for dual Gemini API Key / Vertex AI support.

This module provides a factory function to create ADK Agents that work
seamlessly with either Gemini API Key (development) or Vertex AI (production).

Usage:
    from libs.shared.ai_client import create_agent

    agent = create_agent(
        name="my_agent",
        instruction="You are a helpful assistant.",
        tools=[my_tool_function]
    )
"""
from typing import List, Callable, Optional, Any
from google.adk.agents import Agent
from libs.shared.config import settings
from libs.shared.logger import setup_logger

logger = setup_logger("ai_client")


def create_agent(
    name: str,
    instruction: str,
    tools: Optional[List[Callable]] = None,
    model_override: Optional[str] = None,
    session_service: Optional[Any] = None
) -> Agent:
    """
    Factory function to create ADK Agents compatible with API Key or Vertex AI.
    ...
    """
    model_name = model_override or settings.MODEL_NAME
    tools_list = tools or []

    if settings.USE_VERTEX_AI:
        return _create_vertex_agent(name, instruction, tools_list, model_name, session_service)
    else:
        return _create_gemini_agent(name, instruction, tools_list, model_name, session_service)


def _create_gemini_agent(
    name: str,
    instruction: str,
    tools: List[Callable],
    model_name: str,
    session_service: Optional[Any] = None
) -> Agent:
    """
    Create an agent using Gemini API Key authentication.
    """
    logger.info(f"Creating agent '{name}' with Gemini API Key")
    logger.debug(f"Model: {model_name}, Tools: {len(tools)}")

    return Agent(
        name=name,
        model=model_name,
        instruction=instruction,
        tools=tools
    )


def _create_vertex_agent(
    name: str,
    instruction: str,
    tools: List[Callable],
    model_name: str,
    session_service: Optional[Any] = None
) -> Agent:
    """
    Create an agent using Vertex AI authentication.
    """
    logger.info(f"Creating agent '{name}' with Vertex AI")

    # Validate required configuration
    if not settings.GCP_PROJECT_ID:
        raise ValueError(
            "GCP_PROJECT_ID is required when USE_VERTEX_AI=true. "
            "Set it in your .env file or environment variables."
        )

    # Build Vertex AI model path
    vertex_model = (
        f"projects/{settings.GCP_PROJECT_ID}/"
        f"locations/{settings.GCP_REGION}/"
        f"publishers/google/models/{model_name}"
    )

    logger.debug(f"Vertex AI Model: {vertex_model}, Tools: {len(tools)}")

    # For Vertex AI, we might need to initialize credentials
    try:
        import google.auth
        credentials, project = google.auth.default()
        logger.info(f"Using GCP credentials for project: {project}")
    except Exception as e:
        logger.warning(f"Could not load default credentials: {e}")
        logger.warning("Ensure you have configured Application Default Credentials")

    return Agent(
        name=name,
        model=vertex_model,
        instruction=instruction,
        tools=tools
    )


def get_model_info() -> dict:
    """
    Get information about the current model configuration.

    Returns:
        Dictionary with model configuration details.
    """
    return {
        "backend": "vertex_ai" if settings.USE_VERTEX_AI else "gemini_api",
        "model_name": settings.MODEL_NAME,
        "project_id": settings.GCP_PROJECT_ID if settings.USE_VERTEX_AI else None,
        "region": settings.GCP_REGION if settings.USE_VERTEX_AI else None,
        "environment": settings.ENVIRONMENT
    }
