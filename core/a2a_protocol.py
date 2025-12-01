"""A2A (Agent-to-Agent) Protocol implementation for agent communication."""

from typing import Dict, Any, Optional, List
from datetime import datetime
import json
import structlog

logger = structlog.get_logger()


class A2AMessage:
    """A2A Protocol message format."""

    def __init__(
        self,
        from_agent: str,
        to_agent: str,
        message_type: str,
        payload: Dict[str, Any],
        correlation_id: Optional[str] = None,
    ):
        """
        Initialize A2A message.

        Args:
            from_agent: Sender agent name
            to_agent: Recipient agent name
            message_type: Type of message (request, response, notification, error)
            payload: Message payload
            correlation_id: Optional correlation ID for request/response matching
        """
        self.from_agent = from_agent
        self.to_agent = to_agent
        self.message_type = message_type
        self.payload = payload
        self.correlation_id = correlation_id or f"{from_agent}_{to_agent}_{datetime.utcnow().timestamp()}"
        self.timestamp = datetime.utcnow().isoformat()
        self.message_id = f"msg_{datetime.utcnow().timestamp()}"

    def to_dict(self) -> Dict[str, Any]:
        """Convert message to dictionary."""
        return {
            "message_id": self.message_id,
            "from_agent": self.from_agent,
            "to_agent": self.to_agent,
            "message_type": self.message_type,
            "payload": self.payload,
            "correlation_id": self.correlation_id,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "A2AMessage":
        """Create message from dictionary."""
        msg = cls(
            from_agent=data["from_agent"],
            to_agent=data["to_agent"],
            message_type=data["message_type"],
            payload=data["payload"],
            correlation_id=data.get("correlation_id"),
        )
        msg.message_id = data.get("message_id", msg.message_id)
        msg.timestamp = data.get("timestamp", msg.timestamp)
        return msg

    def to_json(self) -> str:
        """Serialize message to JSON."""
        return json.dumps(self.to_dict(), default=str)

    @classmethod
    def from_json(cls, json_str: str) -> "A2AMessage":
        """Deserialize message from JSON."""
        return cls.from_dict(json.loads(json_str))


class A2AProtocol:
    """A2A Protocol handler for agent-to-agent communication."""

    def __init__(self):
        """Initialize A2A protocol handler."""
        self.message_queue: List[A2AMessage] = []
        self.pending_requests: Dict[str, A2AMessage] = {}
        self.logger = logger.bind(component="a2a_protocol")

    def send_message(
        self,
        from_agent: str,
        to_agent: str,
        message_type: str,
        payload: Dict[str, Any],
        correlation_id: Optional[str] = None,
    ) -> A2AMessage:
        """
        Send A2A message.

        Args:
            from_agent: Sender agent name
            to_agent: Recipient agent name
            message_type: Message type
            payload: Message payload
            correlation_id: Optional correlation ID

        Returns:
            Created message
        """
        message = A2AMessage(
            from_agent=from_agent,
            to_agent=to_agent,
            message_type=message_type,
            payload=payload,
            correlation_id=correlation_id,
        )

        self.message_queue.append(message)

        if message_type == "request":
            self.pending_requests[message.correlation_id] = message

        self.logger.info(
            "a2a_message_sent",
            from_agent=from_agent,
            to_agent=to_agent,
            message_type=message_type,
            message_id=message.message_id,
        )

        return message

    def receive_message(self, agent_name: str) -> Optional[A2AMessage]:
        """
        Receive message for an agent.

        Args:
            agent_name: Agent name to receive messages for

        Returns:
            Message or None if no messages
        """
        for i, message in enumerate(self.message_queue):
            if message.to_agent == agent_name:
                self.message_queue.pop(i)
                self.logger.info(
                    "a2a_message_received",
                    agent=agent_name,
                    from_agent=message.from_agent,
                    message_type=message.message_type,
                )
                return message

        return None

    def send_request(
        self,
        from_agent: str,
        to_agent: str,
        request_payload: Dict[str, Any],
    ) -> str:
        """
        Send A2A request and return correlation ID.

        Args:
            from_agent: Sender agent name
            to_agent: Recipient agent name
            request_payload: Request payload

        Returns:
            Correlation ID for tracking response
        """
        message = self.send_message(
            from_agent=from_agent,
            to_agent=to_agent,
            message_type="request",
            payload=request_payload,
        )
        return message.correlation_id

    def send_response(
        self,
        from_agent: str,
        to_agent: str,
        correlation_id: str,
        response_payload: Dict[str, Any],
    ):
        """
        Send A2A response.

        Args:
            from_agent: Sender agent name
            to_agent: Recipient agent name
            correlation_id: Correlation ID from original request
            response_payload: Response payload
        """
        self.send_message(
            from_agent=from_agent,
            to_agent=to_agent,
            message_type="response",
            payload=response_payload,
            correlation_id=correlation_id,
        )

        # Remove from pending requests
        if correlation_id in self.pending_requests:
            del self.pending_requests[correlation_id]

    def get_pending_request(self, correlation_id: str) -> Optional[A2AMessage]:
        """Get pending request by correlation ID."""
        return self.pending_requests.get(correlation_id)

    def get_message_queue_size(self) -> int:
        """Get current message queue size."""
        return len(self.message_queue)


