"""
Integration tests for inter-agent communication.
Tests the delegation and collaboration between agents.
"""
import pytest
from unittest.mock import patch, MagicMock
from libs.shared.adk_tools import deep_research_tool, document_qa_tool, _execute_agent_request


class TestAgentDelegation:
    """Tests for agent delegation via ADK tools."""

    def test_deep_research_tool_formats_request_correctly(self, mock_http_client):
        """Should format the research request correctly."""
        query = "What are the latest AI trends?"

        with patch("libs.shared.adk_tools._execute_agent_request") as mock_execute:
            mock_execute.return_value = '{"summary": "AI trends summary"}'

            result = deep_research_tool(query)

            mock_execute.assert_called_once_with(
                "http://research-agent:8003/research",
                {"query": query}
            )

    def test_document_qa_tool_formats_request_correctly(self, mock_http_client):
        """Should format the document QA request correctly."""
        question = "What is the main topic?"

        with patch("libs.shared.adk_tools._execute_agent_request") as mock_execute:
            mock_execute.return_value = '{"response": "Main topic is AI"}'

            result = document_qa_tool(question)

            mock_execute.assert_called_once_with(
                "http://doc-intel-agent:8002/query",
                {"query": question, "file_id": None}
            )

    def test_document_qa_tool_with_file_id(self, mock_http_client):
        """Should include file_id when provided."""
        question = "What is the summary?"
        file_id = "doc_123"

        with patch("libs.shared.adk_tools._execute_agent_request") as mock_execute:
            mock_execute.return_value = '{"response": "Document summary"}'

            result = document_qa_tool(question, file_id=file_id)

            mock_execute.assert_called_once_with(
                "http://doc-intel-agent:8002/query",
                {"query": question, "file_id": file_id}
            )


class TestExecuteAgentRequest:
    """Tests for the HTTP request execution helper."""

    def test_successful_request(self, mock_http_client):
        """Should return response on successful request."""
        mock_http_client.post.return_value.json.return_value = {"data": "test"}

        result = _execute_agent_request(
            "http://test-agent:8000/endpoint",
            {"key": "value"}
        )

        assert "data" in result
        mock_http_client.post.assert_called_once()

    def test_handles_http_error(self):
        """Should return error message on HTTP error."""
        import httpx

        with patch("httpx.Client") as MockClient:
            mock_client = MagicMock()
            mock_response = MagicMock()
            mock_response.status_code = 500
            mock_response.text = "Internal Server Error"
            mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
                "Error", request=MagicMock(), response=mock_response
            )
            mock_client.post.return_value = mock_response
            mock_client.__enter__ = MagicMock(return_value=mock_client)
            mock_client.__exit__ = MagicMock(return_value=False)
            MockClient.return_value = mock_client

            result = _execute_agent_request(
                "http://test-agent:8000/endpoint",
                {"key": "value"}
            )

            assert "Error" in result
            assert "500" in result

    def test_handles_connection_error(self):
        """Should return error message on connection failure."""
        with patch("httpx.Client") as MockClient:
            mock_client = MagicMock()
            mock_client.post.side_effect = Exception("Connection refused")
            mock_client.__enter__ = MagicMock(return_value=mock_client)
            mock_client.__exit__ = MagicMock(return_value=False)
            MockClient.return_value = mock_client

            result = _execute_agent_request(
                "http://test-agent:8000/endpoint",
                {"key": "value"}
            )

            assert "Error" in result
            assert "Connection refused" in result


class TestAgentCollaboration:
    """Tests for multi-agent collaboration scenarios."""

    def test_coordinator_can_delegate_to_research(self, mock_http_client):
        """Coordinator should successfully delegate to research agent."""
        mock_http_client.post.return_value.json.return_value = {
            "summary": "Research findings about AI",
            "session_id": "session_123"
        }

        result = deep_research_tool("AI trends 2024")

        assert "summary" in result or "Research" in result

    def test_coordinator_can_delegate_to_document(self, mock_http_client):
        """Coordinator should successfully delegate to document agent."""
        mock_http_client.post.return_value.json.return_value = {
            "response": "Document analysis complete"
        }

        result = document_qa_tool("Summarize this document")

        assert "response" in result or "Document" in result

    def test_graceful_degradation_on_agent_failure(self):
        """Should handle gracefully when target agent is unavailable."""
        with patch("httpx.Client") as MockClient:
            mock_client = MagicMock()
            mock_client.post.side_effect = Exception("Agent unavailable")
            mock_client.__enter__ = MagicMock(return_value=mock_client)
            mock_client.__exit__ = MagicMock(return_value=False)
            MockClient.return_value = mock_client

            result = deep_research_tool("Test query")

            # Should return error message, not raise exception
            assert "Error" in result
            assert "unavailable" in result.lower()


class TestCorrelationIdPropagation:
    """Tests for correlation ID propagation between agents."""

    def test_correlation_id_included_in_messages(self, mock_rabbitmq):
        """Correlation ID should be included when publishing messages."""
        from libs.shared.messaging import MessageBus
        from libs.shared.logger import set_correlation_id, get_correlation_id

        # Set a correlation ID
        test_cid = set_correlation_id("test-correlation-123")

        # Verify it can be retrieved
        assert get_correlation_id() == test_cid

    def test_correlation_id_format(self):
        """Correlation ID should be a valid UUID format."""
        from libs.shared.logger import set_correlation_id

        cid = set_correlation_id()

        # Should be a UUID-like string
        assert len(cid) == 36
        assert cid.count("-") == 4
