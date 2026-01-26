import httpx
from typing import Optional, Dict, Any

def _execute_agent_request(url: str, payload: Dict[str, Any]) -> str:
    try:
        with httpx.Client(timeout=60.0) as client:
            response = client.post(url, json=payload)
            response.raise_for_status()
            return str(response.json())
    except httpx.HTTPStatusError as exc:
        return f"Error: Agent at {url} returned status {exc.response.status_code}. Response: {exc.response.text}"
    except Exception as e:
        return f"Error communicating with agent: {str(e)}"

def deep_research_tool(query: str) -> str:
    """
    Delegates complex research queries to the Deep Research Agent. 
    Use this for web search, market data, and fact checking.
    
    Args:
        query: The research topic or question.
    """
    url = "http://research-agent:8003/research"
    payload = {"query": query}
    return _execute_agent_request(url, payload)

def document_qa_tool(question: str, file_id: Optional[str] = None) -> str:
    """
    Asks questions about previously uploaded documents to the Document Intel Agent.
    
    Args:
        question: The question to ask.
        file_id: Optional ID of the document if known.
    """
    url = "http://doc-intel-agent:8002/query"
    payload = {"query": question, "file_id": file_id}
    return _execute_agent_request(url, payload)
