"""Base agent class for all DRMAS agents - ADK-compatible."""

import asyncio
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from datetime import datetime
import structlog

logger = structlog.get_logger()

# Note: We use ADK patterns but maintain custom BaseAgent for compatibility
# ADK LlmAgent is used directly for Gemini-powered agents
# ADK BaseTool is used for all tools


class BaseAgent(ABC):
    """Base class for all agents in the DRMAS system - ADK-compatible."""

    def __init__(
        self,
        name: str,
        description: str,
        tools: Optional[List[Any]] = None,
        memory: Optional[Any] = None,
    ):
        """
        Initialize base agent (ADK-compatible).

        Args:
            name: Agent name
            description: Agent description
            tools: List of tools available to the agent (should use ADK BaseTool)
            memory: Memory bank for storing/retrieving information
        """
        self.name = name
        self.description = description
        self.tools = tools or []
        self.memory = memory
        self.logger = logger.bind(agent=name)
        self.created_at = datetime.utcnow()
        self._adk_compatible = True  # Uses ADK tools and patterns

    @abstractmethod
    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute the agent's main task.

        Args:
            context: Context dictionary with input parameters

        Returns:
            Dictionary with agent output and results
        """
        pass

    async def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run the agent with logging and error handling.

        Args:
            context: Context dictionary with input parameters

        Returns:
            Dictionary with agent output and results
        """
        self.logger.info("agent_started", context_keys=list(context.keys()))
        start_time = datetime.utcnow()

        try:
            result = await self.execute(context)
            execution_time = (datetime.utcnow() - start_time).total_seconds()

            self.logger.info(
                "agent_completed",
                execution_time=execution_time,
                result_keys=list(result.keys()) if isinstance(result, dict) else None,
            )

            return {
                "agent": self.name,
                "status": "success",
                "execution_time": execution_time,
                "result": result,
                "timestamp": datetime.utcnow().isoformat(),
            }
        except Exception as e:
            execution_time = (datetime.utcnow() - start_time).total_seconds()
            self.logger.error("agent_failed", error=str(e), execution_time=execution_time)

            return {
                "agent": self.name,
                "status": "error",
                "error": str(e),
                "execution_time": execution_time,
                "timestamp": datetime.utcnow().isoformat(),
            }

    def get_info(self) -> Dict[str, Any]:
        """Get agent information."""
        return {
            "name": self.name,
            "description": self.description,
            "tools": [tool.__class__.__name__ for tool in self.tools],
            "created_at": self.created_at.isoformat(),
        }

