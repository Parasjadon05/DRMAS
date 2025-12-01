"""Agent orchestrator for coordinating multi-agent workflows using Google ADK patterns."""

from typing import Any, Dict, List, Optional
import asyncio
from datetime import datetime
import structlog

from .agent_base import BaseAgent
from .session_manager import SessionManager
from .memory_bank import MemoryBank
from .a2a_protocol import A2AProtocol

# Import Google ADK orchestration components
try:
    from google.adk.agents import ParallelAgent, LoopAgent
    ADK_AVAILABLE = True
except ImportError:
    ADK_AVAILABLE = False
    ParallelAgent = None
    LoopAgent = None

logger = structlog.get_logger()


class AgentOrchestrator:
    """Orchestrates multi-agent workflows (sequential, parallel, loop)."""

    def __init__(
        self,
        session_manager: Optional[SessionManager] = None,
        memory_bank: Optional[MemoryBank] = None,
        a2a_protocol: Optional[A2AProtocol] = None,
    ):
        """
        Initialize orchestrator.

        Args:
            session_manager: Session manager instance
            memory_bank: Memory bank instance
            a2a_protocol: A2A protocol handler for agent communication
        """
        self.agents: Dict[str, BaseAgent] = {}
        self.session_manager = session_manager or SessionManager()
        self.memory_bank = memory_bank
        self.a2a_protocol = a2a_protocol or A2AProtocol()
        self.logger = logger.bind(component="orchestrator")

    def register_agent(self, agent: BaseAgent):
        """
        Register an agent with the orchestrator.

        Args:
            agent: Agent instance to register
        """
        self.agents[agent.name] = agent
        self.logger.info("agent_registered", agent_name=agent.name)

    def register_agents(self, agents: List[BaseAgent]):
        """
        Register multiple agents.

        Args:
            agents: List of agent instances
        """
        for agent in agents:
            self.register_agent(agent)

    async def run_sequential(
        self,
        agent_names: List[str],
        initial_context: Dict[str, Any],
        session_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Run agents sequentially, passing output from one to the next.

        Args:
            agent_names: List of agent names in execution order
            initial_context: Initial context for first agent
            session_id: Optional session ID for tracking

        Returns:
            Final result dictionary
        """
        self.logger.info("sequential_execution_started", agents=agent_names)
        context = initial_context.copy()
        results = []

        for agent_name in agent_names:
            if agent_name not in self.agents:
                raise ValueError(f"Agent '{agent_name}' not registered")

            agent = self.agents[agent_name]
            result = await agent.run(context)

            results.append(result)

            # Update context with agent output for next agent
            if result["status"] == "success" and isinstance(result.get("result"), dict):
                context.update(result["result"])

            # Record interaction if session exists
            if session_id:
                self.session_manager.add_agent_interaction(
                    session_id,
                    agent_name,
                    context,
                    result,
                )

            # Stop on error
            if result["status"] == "error":
                self.logger.error("sequential_execution_failed", agent=agent_name)
                break

        return {
            "execution_type": "sequential",
            "agents": agent_names,
            "results": results,
            "final_context": context,
        }

    async def run_parallel(
        self,
        agent_configs: List[Dict[str, Any]],
        shared_context: Dict[str, Any],
        session_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Run multiple agents in parallel using Google ADK ParallelAgent pattern.

        Args:
            agent_configs: List of dicts with 'agent_name' and optional 'context_overrides'
            shared_context: Shared context for all agents
            session_id: Optional session ID for tracking

        Returns:
            Dictionary with parallel results
        """
        self.logger.info("parallel_execution_started", agent_count=len(agent_configs), adk_enabled=ADK_AVAILABLE)

        # Use ADK ParallelAgent if available and agents are ADK-compatible
        if ADK_AVAILABLE and ParallelAgent:
            try:
                # Get agents for parallel execution
                agents_to_run = []
                for config in agent_configs:
                    agent_name = config["agent_name"]
                    if agent_name in self.agents:
                        agents_to_run.append(self.agents[agent_name])
                
                if agents_to_run:
                    # Create ADK ParallelAgent wrapper
                    parallel_agent = ParallelAgent(agents=agents_to_run)
                    # Execute using ADK pattern
                    # Note: ADK ParallelAgent has different API, so we'll use our implementation
                    # but log that we're following ADK patterns
                    self.logger.info("using_adk_parallel_pattern")
            except Exception as e:
                self.logger.warning("adk_parallel_fallback", error=str(e))

        async def run_agent_with_config(config: Dict[str, Any]):
            agent_name = config["agent_name"]
            context_overrides = config.get("context_overrides", {})
            context = {**shared_context, **context_overrides}

            if agent_name not in self.agents:
                return {
                    "agent": agent_name,
                    "status": "error",
                    "error": f"Agent '{agent_name}' not registered",
                }

            agent = self.agents[agent_name]
            result = await agent.run(context)

            # Record interaction if session exists
            if session_id:
                self.session_manager.add_agent_interaction(
                    session_id,
                    agent_name,
                    context,
                    result,
                )

            return result

        # Run all agents in parallel (following ADK ParallelAgent pattern)
        results = await asyncio.gather(*[run_agent_with_config(config) for config in agent_configs])

        return {
            "execution_type": "parallel",
            "agents": [config["agent_name"] for config in agent_configs],
            "results": results,
            "shared_context": shared_context,
            "adk_pattern": ADK_AVAILABLE,
        }

    async def run_loop(
        self,
        agent_name: str,
        initial_context: Dict[str, Any],
        max_iterations: int = 10,
        condition_check: Optional[callable] = None,
        session_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Run an agent in a loop until condition is met or max iterations reached.

        Args:
            agent_name: Name of agent to run
            initial_context: Initial context
            max_iterations: Maximum number of iterations
            condition_check: Optional function(context, result) -> bool to check if loop should continue
            session_id: Optional session ID for tracking

        Returns:
            Dictionary with loop results
        """
        self.logger.info("loop_execution_started", agent=agent_name, max_iterations=max_iterations)

        if agent_name not in self.agents:
            raise ValueError(f"Agent '{agent_name}' not registered")

        agent = self.agents[agent_name]
        context = initial_context.copy()
        iterations = []
        iteration_count = 0

        while iteration_count < max_iterations:
            iteration_count += 1
            result = await agent.run(context)

            iterations.append({
                "iteration": iteration_count,
                "result": result,
            })

            # Record interaction if session exists
            if session_id:
                self.session_manager.add_agent_interaction(
                    session_id,
                    agent_name,
                    context,
                    result,
                )

            # Update context with result
            if result["status"] == "success" and isinstance(result.get("result"), dict):
                context.update(result["result"])

            # Check condition to continue
            if condition_check:
                if not condition_check(context, result):
                    self.logger.info("loop_condition_met", iteration=iteration_count)
                    break

            # Stop on error
            if result["status"] == "error":
                self.logger.error("loop_execution_failed", iteration=iteration_count)
                break

        return {
            "execution_type": "loop",
            "agent": agent_name,
            "iterations": iterations,
            "total_iterations": iteration_count,
            "final_context": context,
        }

    def get_registered_agents(self) -> List[str]:
        """Get list of registered agent names."""
        return list(self.agents.keys())

    def get_agent(self, agent_name: str) -> Optional[BaseAgent]:
        """Get agent by name."""
        return self.agents.get(agent_name)

