"""
Pytest configuration and shared fixtures for testing the Multi-Agent System.
"""
import pytest
import asyncio
from unittest.mock import MagicMock, patch, AsyncMock
from typing import Generator, AsyncGenerator
import os

# Set test environment variables before importing application code
os.environ.setdefault("GEMINI_API_KEY", "test_api_key")
os.environ.setdefault("MODEL_NAME", "gemini-flash-lite-latest")
os.environ.setdefault("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
os.environ.setdefault("ENVIRONMENT", "test")


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def mock_gemini_response():
    """Mock response from Gemini API."""
    mock_event = MagicMock()
    mock_event.content = MagicMock()
    mock_event.content.parts = [MagicMock(text="This is a mock response from Gemini.")]
    mock_event.usage_metadata = MagicMock()
    mock_event.usage_metadata.prompt_token_count = 10
    mock_event.usage_metadata.candidates_token_count = 20
    return mock_event


@pytest.fixture
def mock_runner(mock_gemini_response):
    """Mock ADK Runner for testing without real API calls."""
    with patch("google.adk.runners.Runner") as MockRunner:
        mock_runner_instance = MagicMock()

        async def mock_run_async(*args, **kwargs):
            yield mock_gemini_response

        mock_runner_instance.run_async = mock_run_async
        MockRunner.return_value = mock_runner_instance
        yield MockRunner


@pytest.fixture
def mock_redis():
    """Mock Redis client for testing."""
    with patch("redis.Redis") as MockRedis:
        mock_redis_instance = MagicMock()
        mock_redis_instance.get.return_value = None
        mock_redis_instance.set.return_value = True
        mock_redis_instance.delete.return_value = 1
        mock_redis_instance.keys.return_value = []
        MockRedis.from_url.return_value = mock_redis_instance
        yield mock_redis_instance


@pytest.fixture
def mock_rabbitmq():
    """Mock RabbitMQ connection for testing."""
    with patch("aio_pika.connect_robust") as mock_connect:
        mock_connection = AsyncMock()
        mock_channel = AsyncMock()
        mock_connection.channel.return_value = mock_channel
        mock_connect.return_value = mock_connection
        yield {
            "connection": mock_connection,
            "channel": mock_channel
        }


@pytest.fixture
def sample_pdf_content():
    """Sample PDF-like content for testing document processing."""
    # This is a minimal PDF header for testing
    return b"%PDF-1.4\nSample document content for testing purposes."


@pytest.fixture
def sample_image_content():
    """Sample image content for testing."""
    # Minimal PNG header
    return b"\x89PNG\r\n\x1a\n" + b"\x00" * 100


@pytest.fixture
def mock_http_client():
    """Mock HTTP client for testing inter-agent communication."""
    with patch("httpx.Client") as MockClient:
        mock_client_instance = MagicMock()
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"response": "Mock response"}
        mock_response.raise_for_status = MagicMock()
        mock_client_instance.post.return_value = mock_response
        mock_client_instance.__enter__ = MagicMock(return_value=mock_client_instance)
        mock_client_instance.__exit__ = MagicMock(return_value=False)
        MockClient.return_value = mock_client_instance
        yield mock_client_instance


@pytest.fixture
def mock_async_http_client():
    """Mock async HTTP client for testing."""
    with patch("httpx.AsyncClient") as MockAsyncClient:
        mock_client_instance = AsyncMock()
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"items": []}
        mock_response.raise_for_status = MagicMock()
        mock_client_instance.get.return_value = mock_response
        mock_client_instance.__aenter__ = AsyncMock(return_value=mock_client_instance)
        mock_client_instance.__aexit__ = AsyncMock(return_value=False)
        MockAsyncClient.return_value = mock_client_instance
        yield mock_client_instance


# Test data fixtures
@pytest.fixture
def chat_request_data():
    """Sample chat request data."""
    return {
        "message": "Hello, how are you?",
        "session_id": "test_session_123"
    }


@pytest.fixture
def research_request_data():
    """Sample research request data."""
    return {
        "query": "What are the latest trends in artificial intelligence?"
    }


@pytest.fixture
def document_query_data():
    """Sample document query data."""
    return {
        "query": "What are the main points in this document?",
        "session_id": "doc_session_456"
    }
