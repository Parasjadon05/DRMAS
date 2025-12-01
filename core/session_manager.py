"""Session management for agent interactions."""

from typing import Any, Dict, Optional
from datetime import datetime, timedelta
import uuid
import structlog

logger = structlog.get_logger()


class SessionManager:
    """Manages agent interaction sessions."""

    def __init__(self, session_timeout_minutes: int = 60):
        """
        Initialize session manager.

        Args:
            session_timeout_minutes: Session timeout in minutes
        """
        self.sessions: Dict[str, Dict[str, Any]] = {}
        self.session_timeout = timedelta(minutes=session_timeout_minutes)
        self.logger = logger.bind(component="session_manager")

    def create_session(
        self,
        user_id: Optional[str] = None,
        initial_context: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Create a new session.

        Args:
            user_id: Optional user identifier
            initial_context: Initial session context

        Returns:
            Session ID
        """
        session_id = str(uuid.uuid4())
        self.sessions[session_id] = {
            "session_id": session_id,
            "user_id": user_id,
            "created_at": datetime.utcnow(),
            "last_accessed": datetime.utcnow(),
            "context": initial_context or {},
            "agent_history": [],
            "interactions": [],
        }

        self.logger.info("session_created", session_id=session_id, user_id=user_id)
        return session_id

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Get session by ID.

        Args:
            session_id: Session ID

        Returns:
            Session data or None if not found/expired
        """
        session = self.sessions.get(session_id)

        if not session:
            return None

        # Check if session expired
        if datetime.utcnow() - session["last_accessed"] > self.session_timeout:
            self.logger.info("session_expired", session_id=session_id)
            del self.sessions[session_id]
            return None

        # Update last accessed time
        session["last_accessed"] = datetime.utcnow()
        return session

    def update_session_context(
        self,
        session_id: str,
        context_updates: Dict[str, Any],
    ) -> bool:
        """
        Update session context.

        Args:
            session_id: Session ID
            context_updates: Dictionary of context updates

        Returns:
            True if updated, False if session not found
        """
        session = self.get_session(session_id)
        if not session:
            return False

        session["context"].update(context_updates)
        self.logger.info("session_context_updated", session_id=session_id, updates=list(context_updates.keys()))
        return True

    def add_agent_interaction(
        self,
        session_id: str,
        agent_name: str,
        input_data: Dict[str, Any],
        output_data: Dict[str, Any],
    ) -> bool:
        """
        Add agent interaction to session history.

        Args:
            session_id: Session ID
            agent_name: Name of the agent
            input_data: Agent input
            output_data: Agent output

        Returns:
            True if added, False if session not found
        """
        session = self.get_session(session_id)
        if not session:
            return False

        interaction = {
            "agent": agent_name,
            "timestamp": datetime.utcnow().isoformat(),
            "input": input_data,
            "output": output_data,
        }

        session["interactions"].append(interaction)
        session["agent_history"].append(agent_name)

        self.logger.info("interaction_recorded", session_id=session_id, agent=agent_name)
        return True

    def get_session_history(self, session_id: str) -> Optional[list]:
        """
        Get session interaction history.

        Args:
            session_id: Session ID

        Returns:
            List of interactions or None
        """
        session = self.get_session(session_id)
        if not session:
            return None

        return session.get("interactions", [])

    def cleanup_expired_sessions(self):
        """Remove expired sessions."""
        now = datetime.utcnow()
        expired_sessions = [
            sid
            for sid, session in self.sessions.items()
            if now - session["last_accessed"] > self.session_timeout
        ]

        for sid in expired_sessions:
            del self.sessions[sid]

        if expired_sessions:
            self.logger.info("sessions_cleaned_up", count=len(expired_sessions))

    def get_active_sessions_count(self) -> int:
        """Get count of active sessions."""
        self.cleanup_expired_sessions()
        return len(self.sessions)


