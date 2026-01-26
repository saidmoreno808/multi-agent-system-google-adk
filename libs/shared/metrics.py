from prometheus_client import Counter, Histogram, Gauge, Info, generate_latest, CONTENT_TYPE_LATEST
import time
import os
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import Request
from fastapi.responses import Response

# Metrics for the Multi-Agent System
# Requirement 121: Latency, Tokens, Costs, Reliability

# System Info
SYSTEM_INFO = Info('adk_system', 'System information')
SYSTEM_INFO.info({
    'version': '0.1.0',
    'environment': os.getenv('ENVIRONMENT', 'development')
})

REQUEST_LATENCY = Histogram(
    'agent_request_latency_seconds',
    'Latency of agent requests in seconds',
    ['agent_name', 'endpoint'],
    buckets=[0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0]
)

AI_CALLS_COUNTER = Counter(
    'gemini_api_calls_total',
    'Total Gemini API calls per agent',
    ['agent_name', 'model', 'status']
)

TOKEN_USAGE_COUNTER = Counter(
    'gemini_tokens_total',
    'Total tokens consumed by Gemini',
    ['agent_name', 'type'] # type: input/output
)

ESTIMATED_COST_GAUGE = Counter(
    'gemini_estimated_cost_usd',
    'Estimated cost in USD based on token usage',
    ['agent_name']
)

# Additional metrics for observability
ERROR_COUNTER = Counter(
    'agent_errors_total',
    'Total errors by type',
    ['agent_name', 'error_type']
)

ACTIVE_REQUESTS = Gauge(
    'agent_active_requests',
    'Number of active requests being processed',
    ['agent_name']
)

QUEUE_SIZE = Gauge(
    'rabbitmq_queue_size',
    'Number of messages in queue',
    ['queue_name']
)

ACTIVE_SESSIONS = Gauge(
    'redis_active_sessions',
    'Number of active sessions',
    ['agent_name']
)

# Pricing for Gemini models
# Based on Google AI pricing
PRICING = {
    "gemini-flash-lite-latest": {
        "input": 0.075 / 1_000_000,
        "output": 0.30 / 1_000_000
    },
    "gemini-flash-latest": {
        "input": 0.10 / 1_000_000,
        "output": 0.40 / 1_000_000
    },
    "gemini-1.5-flash": {
        "input": 0.075 / 1_000_000,
        "output": 0.30 / 1_000_000
    },
    "gemini-1.5-pro": {
        "input": 1.25 / 1_000_000,
        "output": 5.00 / 1_000_000
    }
}

def record_ai_usage(agent_name: str, model: str, input_tokens: int, output_tokens: int):
    """Record AI usage metrics including tokens and estimated cost."""
    TOKEN_USAGE_COUNTER.labels(agent_name=agent_name, type='input').inc(input_tokens)
    TOKEN_USAGE_COUNTER.labels(agent_name=agent_name, type='output').inc(output_tokens)

    # Calculate cost based on model pricing
    model_key = model if model in PRICING else "gemini-flash-lite-latest"
    if model_key in PRICING:
        cost = (input_tokens * PRICING[model_key]["input"]) + (output_tokens * PRICING[model_key]["output"])
        ESTIMATED_COST_GAUGE.labels(agent_name=agent_name).inc(cost)

def record_ai_call(agent_name: str, model: str, status: str = "success"):
    """Record an AI API call with status."""
    AI_CALLS_COUNTER.labels(agent_name=agent_name, model=model, status=status).inc()

def record_error(agent_name: str, error_type: str):
    """Record an error occurrence."""
    ERROR_COUNTER.labels(agent_name=agent_name, error_type=error_type).inc()

def get_metrics_response():
    """Generate Prometheus metrics response for /metrics endpoint."""
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )

class MetricsMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, agent_name: str):
        super().__init__(app)
        self.agent_name = agent_name

    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        response = await call_next(request)
        latency = time.time() - start_time
        
        endpoint = request.url.path
        REQUEST_LATENCY.labels(agent_name=self.agent_name, endpoint=endpoint).observe(latency)
        
        return response
