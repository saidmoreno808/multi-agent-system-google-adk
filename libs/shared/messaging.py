"""
Async Message Bus for Inter-Agent Communication.

This module provides asynchronous communication between agents using RabbitMQ.
Supports both request/response patterns and pub/sub for notifications.
"""
import aio_pika
import json
import asyncio
from typing import Callable, Dict, Any, Optional
from enum import Enum
from dataclasses import dataclass, asdict
from datetime import datetime
import uuid
from .logger import setup_logger, get_correlation_id, set_correlation_id
from .config import settings

logger = setup_logger("messaging")


class EventType(str, Enum):
    """Types of events that can be published between agents."""
    # Document events
    DOCUMENT_UPLOADED = "document.uploaded"
    DOCUMENT_PROCESSED = "document.processed"
    DOCUMENT_ANALYSIS_COMPLETE = "document.analysis.complete"

    # Research events
    RESEARCH_REQUESTED = "research.requested"
    RESEARCH_STARTED = "research.started"
    RESEARCH_ITERATION_COMPLETE = "research.iteration.complete"
    RESEARCH_COMPLETE = "research.complete"

    # Coordination events
    TASK_DELEGATED = "task.delegated"
    TASK_COMPLETED = "task.completed"
    TASK_FAILED = "task.failed"

    # System events
    AGENT_HEALTH_CHECK = "agent.health"
    AGENT_ERROR = "agent.error"


@dataclass
class AgentMessage:
    """Structured message for inter-agent communication."""
    event_type: str
    source_agent: str
    target_agent: Optional[str]  # None for broadcast
    correlation_id: str
    timestamp: str
    payload: Dict[str, Any]
    reply_to: Optional[str] = None  # Queue for responses

    def to_json(self) -> str:
        return json.dumps(asdict(self))

    @classmethod
    def from_json(cls, data: str) -> "AgentMessage":
        parsed = json.loads(data)
        return cls(**parsed)

    @classmethod
    def create(
        cls,
        event_type: EventType,
        source_agent: str,
        payload: Dict[str, Any],
        target_agent: Optional[str] = None,
        reply_to: Optional[str] = None
    ) -> "AgentMessage":
        return cls(
            event_type=event_type.value,
            source_agent=source_agent,
            target_agent=target_agent,
            correlation_id=get_correlation_id() or str(uuid.uuid4()),
            timestamp=datetime.utcnow().isoformat(),
            payload=payload,
            reply_to=reply_to
        )


class MessageBus:
    """
    Async Message Bus for inter-agent communication using RabbitMQ.

    Features:
    - Pub/Sub pattern for event notifications
    - Request/Response pattern for synchronous-style calls
    - Automatic reconnection
    - Message persistence
    - Correlation ID tracking
    """

    # Queue names for each agent
    QUEUE_COORDINATOR = "agent.coordinator"
    QUEUE_DOCUMENT = "agent.document_intel"
    QUEUE_RESEARCH = "agent.deep_research"
    QUEUE_EVENTS = "agent.events"  # Broadcast queue

    def __init__(self, url: str = None):
        self.url = url or settings.RABBITMQ_URL
        self.connection: Optional[aio_pika.RobustConnection] = None
        self.channel: Optional[aio_pika.Channel] = None
        self.exchange: Optional[aio_pika.Exchange] = None
        self._handlers: Dict[str, Callable] = {}
        self._is_connected = False
        self._reconnect_lock = asyncio.Lock()

    async def connect(self) -> None:
        """Establish connection to RabbitMQ with retry logic."""
        async with self._reconnect_lock:
            if self._is_connected:
                return

            max_retries = 5
            for attempt in range(max_retries):
                try:
                    logger.info(f"Connecting to RabbitMQ (attempt {attempt + 1}/{max_retries})...")
                    self.connection = await aio_pika.connect_robust(
                        self.url,
                        timeout=10,
                        reconnect_interval=5
                    )
                    self.channel = await self.connection.channel()
                    await self.channel.set_qos(prefetch_count=10)

                    # Create a topic exchange for pub/sub
                    self.exchange = await self.channel.declare_exchange(
                        "agent_events",
                        aio_pika.ExchangeType.TOPIC,
                        durable=True
                    )

                    self._is_connected = True
                    logger.info("Successfully connected to RabbitMQ")
                    return

                except Exception as e:
                    logger.warning(f"Connection attempt {attempt + 1} failed: {e}")
                    if attempt < max_retries - 1:
                        await asyncio.sleep(2 ** attempt)  # Exponential backoff
                    else:
                        logger.error("Failed to connect to RabbitMQ after all retries")
                        raise

    async def disconnect(self) -> None:
        """Close the connection gracefully."""
        if self.connection and not self.connection.is_closed:
            await self.connection.close()
            self._is_connected = False
            logger.info("Disconnected from RabbitMQ")

    async def ensure_connected(self) -> None:
        """Ensure connection is active, reconnect if needed."""
        if not self._is_connected or (self.connection and self.connection.is_closed):
            self._is_connected = False
            await self.connect()

    async def publish_event(self, message: AgentMessage) -> None:
        """
        Publish an event to the message bus.

        Args:
            message: The AgentMessage to publish
        """
        await self.ensure_connected()

        routing_key = message.event_type  # e.g., "document.processed"

        amqp_message = aio_pika.Message(
            body=message.to_json().encode(),
            content_type="application/json",
            correlation_id=message.correlation_id,
            timestamp=datetime.utcnow(),
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT
        )

        await self.exchange.publish(amqp_message, routing_key=routing_key)

        logger.info(
            f"Published event: {message.event_type}",
            extra={
                "correlation_id": message.correlation_id,
                "source": message.source_agent,
                "target": message.target_agent
            }
        )

    async def publish_to_queue(self, queue_name: str, message: AgentMessage) -> None:
        """
        Publish a message directly to a specific agent's queue.

        Args:
            queue_name: The target queue name
            message: The AgentMessage to send
        """
        await self.ensure_connected()

        # Declare queue if not exists
        queue = await self.channel.declare_queue(queue_name, durable=True)

        amqp_message = aio_pika.Message(
            body=message.to_json().encode(),
            content_type="application/json",
            correlation_id=message.correlation_id,
            reply_to=message.reply_to,
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT
        )

        await self.channel.default_exchange.publish(
            amqp_message,
            routing_key=queue_name
        )

        logger.info(f"Sent message to queue: {queue_name}")

    async def subscribe_to_events(
        self,
        event_patterns: list[str],
        queue_name: str,
        handler: Callable[[AgentMessage], Any]
    ) -> None:
        """
        Subscribe to events matching specific patterns.

        Args:
            event_patterns: List of routing key patterns (e.g., ["document.*", "research.complete"])
            queue_name: Unique queue name for this subscriber
            handler: Async function to handle received messages
        """
        await self.ensure_connected()

        # Declare subscriber's queue
        queue = await self.channel.declare_queue(queue_name, durable=True)

        # Bind queue to exchange with patterns
        for pattern in event_patterns:
            await queue.bind(self.exchange, routing_key=pattern)
            logger.info(f"Subscribed to pattern: {pattern}")

        async def process_message(message: aio_pika.IncomingMessage):
            async with message.process():
                try:
                    agent_message = AgentMessage.from_json(message.body.decode())
                    # Set correlation ID in context
                    set_correlation_id(agent_message.correlation_id)

                    logger.info(
                        f"Received event: {agent_message.event_type}",
                        extra={"correlation_id": agent_message.correlation_id}
                    )

                    await handler(agent_message)

                except Exception as e:
                    logger.error(f"Error processing message: {e}", exc_info=True)

        await queue.consume(process_message)
        logger.info(f"Started consuming from queue: {queue_name}")

    async def subscribe_to_queue(
        self,
        queue_name: str,
        handler: Callable[[AgentMessage], Any]
    ) -> None:
        """
        Subscribe to a specific queue for direct messages.

        Args:
            queue_name: The queue to subscribe to
            handler: Async function to handle received messages
        """
        await self.ensure_connected()

        queue = await self.channel.declare_queue(queue_name, durable=True)

        async def process_message(message: aio_pika.IncomingMessage):
            async with message.process():
                try:
                    agent_message = AgentMessage.from_json(message.body.decode())
                    set_correlation_id(agent_message.correlation_id)

                    logger.info(f"Received direct message in {queue_name}")
                    await handler(agent_message)

                except Exception as e:
                    logger.error(f"Error processing message: {e}", exc_info=True)

        await queue.consume(process_message)
        logger.info(f"Started consuming from queue: {queue_name}")

    async def request_response(
        self,
        target_queue: str,
        message: AgentMessage,
        timeout: float = 30.0
    ) -> Optional[AgentMessage]:
        """
        Send a request and wait for a response (RPC pattern).

        Args:
            target_queue: The queue to send the request to
            message: The request message
            timeout: Timeout in seconds

        Returns:
            The response message or None if timeout
        """
        await self.ensure_connected()

        # Create a temporary queue for the response
        response_queue = await self.channel.declare_queue(exclusive=True)
        message.reply_to = response_queue.name

        response_future: asyncio.Future = asyncio.Future()

        async def on_response(msg: aio_pika.IncomingMessage):
            async with msg.process():
                if msg.correlation_id == message.correlation_id:
                    response = AgentMessage.from_json(msg.body.decode())
                    if not response_future.done():
                        response_future.set_result(response)

        await response_queue.consume(on_response)
        await self.publish_to_queue(target_queue, message)

        try:
            return await asyncio.wait_for(response_future, timeout=timeout)
        except asyncio.TimeoutError:
            logger.warning(f"Request to {target_queue} timed out")
            return None
        finally:
            await response_queue.delete()


# Global message bus instance
_message_bus: Optional[MessageBus] = None


def get_message_bus() -> MessageBus:
    """Get or create the global MessageBus instance."""
    global _message_bus
    if _message_bus is None:
        _message_bus = MessageBus()
    return _message_bus


async def init_message_bus() -> MessageBus:
    """Initialize and connect the global message bus."""
    bus = get_message_bus()
    await bus.connect()
    return bus


# Convenience functions for common operations
async def notify_document_processed(
    source_agent: str,
    document_id: str,
    analysis_summary: str,
    extracted_topics: list[str]
) -> None:
    """Notify other agents that a document has been processed."""
    bus = get_message_bus()
    message = AgentMessage.create(
        event_type=EventType.DOCUMENT_PROCESSED,
        source_agent=source_agent,
        payload={
            "document_id": document_id,
            "analysis_summary": analysis_summary,
            "extracted_topics": extracted_topics,
            "requires_research": len(extracted_topics) > 0
        }
    )
    await bus.publish_event(message)


async def request_research(
    source_agent: str,
    topics: list[str],
    context: str,
    callback_queue: Optional[str] = None
) -> None:
    """Request the research agent to investigate topics."""
    bus = get_message_bus()
    message = AgentMessage.create(
        event_type=EventType.RESEARCH_REQUESTED,
        source_agent=source_agent,
        target_agent="deep_research",
        payload={
            "topics": topics,
            "context": context,
            "depth": "deep"  # or "quick"
        },
        reply_to=callback_queue
    )
    await bus.publish_to_queue(MessageBus.QUEUE_RESEARCH, message)


async def notify_research_complete(
    source_agent: str,
    research_id: str,
    findings: dict,
    sources: list[str]
) -> None:
    """Notify that research has been completed."""
    bus = get_message_bus()
    message = AgentMessage.create(
        event_type=EventType.RESEARCH_COMPLETE,
        source_agent=source_agent,
        payload={
            "research_id": research_id,
            "findings": findings,
            "sources": sources
        }
    )
    await bus.publish_event(message)
