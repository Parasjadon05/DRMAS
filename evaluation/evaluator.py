"""Agent evaluation framework."""

from typing import Dict, Any, List, Optional
from datetime import datetime
import structlog

logger = structlog.get_logger()


class AgentEvaluator:
    """Evaluates agent performance and accuracy."""

    def __init__(self):
        """Initialize evaluator."""
        self.evaluations: List[Dict[str, Any]] = []
        self.logger = logger.bind(component="evaluator")

    def evaluate_agent_execution(
        self,
        agent_name: str,
        input_context: Dict[str, Any],
        output_result: Dict[str, Any],
        expected_output: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Evaluate an agent execution.

        Args:
            agent_name: Name of the agent
            input_context: Input context provided to agent
            output_result: Output result from agent
            expected_output: Optional expected output for comparison

        Returns:
            Evaluation results
        """
        evaluation = {
            "agent_name": agent_name,
            "timestamp": datetime.utcnow().isoformat(),
            "input_context": input_context,
            "output_result": output_result,
            "metrics": {},
        }

        # Check if agent executed successfully
        status = output_result.get("status", "unknown")
        evaluation["metrics"]["success"] = status == "success"

        # Check execution time
        execution_time = output_result.get("execution_time", 0)
        evaluation["metrics"]["execution_time"] = execution_time
        evaluation["metrics"]["performance"] = "good" if execution_time < 5.0 else "needs_optimization"

        # Check output completeness
        result_data = output_result.get("result", {})
        evaluation["metrics"]["output_completeness"] = len(result_data) > 0

        # Compare with expected output if provided
        if expected_output:
            evaluation["metrics"]["accuracy"] = self._compare_outputs(result_data, expected_output)

        self.evaluations.append(evaluation)
        self.logger.info("agent_evaluated", agent=agent_name, success=evaluation["metrics"]["success"])

        return evaluation

    def _compare_outputs(self, actual: Dict[str, Any], expected: Dict[str, Any]) -> float:
        """
        Compare actual output with expected output.

        Args:
            actual: Actual output
            expected: Expected output

        Returns:
            Accuracy score (0-1)
        """
        # Simple comparison - can be enhanced
        if not expected:
            return 1.0

        matching_keys = sum(1 for k in expected.keys() if k in actual and actual[k] == expected[k])
        total_keys = len(expected)

        return matching_keys / total_keys if total_keys > 0 else 1.0

    def evaluate_multi_agent_workflow(
        self,
        workflow_type: str,
        agents_involved: List[str],
        workflow_result: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Evaluate a multi-agent workflow.

        Args:
            workflow_type: Type of workflow (sequential, parallel, loop)
            agents_involved: List of agent names involved
            workflow_result: Workflow execution result

        Returns:
            Workflow evaluation results
        """
        evaluation = {
            "workflow_type": workflow_type,
            "agents_involved": agents_involved,
            "timestamp": datetime.utcnow().isoformat(),
            "metrics": {},
        }

        results = workflow_result.get("results", [])
        successful_agents = sum(1 for r in results if r.get("status") == "success")
        
        evaluation["metrics"]["success_rate"] = successful_agents / len(results) if results else 0.0
        evaluation["metrics"]["total_agents"] = len(agents_involved)
        evaluation["metrics"]["successful_agents"] = successful_agents

        # Check workflow completion
        evaluation["metrics"]["workflow_complete"] = successful_agents == len(agents_involved)

        self.evaluations.append(evaluation)
        self.logger.info(
            "workflow_evaluated",
            workflow_type=workflow_type,
            success_rate=evaluation["metrics"]["success_rate"],
        )

        return evaluation

    def get_evaluation_summary(self) -> Dict[str, Any]:
        """Get summary of all evaluations."""
        if not self.evaluations:
            return {"message": "No evaluations performed"}

        agent_evaluations = [e for e in self.evaluations if "agent_name" in e]
        workflow_evaluations = [e for e in self.evaluations if "workflow_type" in e]

        summary = {
            "total_evaluations": len(self.evaluations),
            "agent_evaluations": len(agent_evaluations),
            "workflow_evaluations": len(workflow_evaluations),
        }

        if agent_evaluations:
            success_count = sum(1 for e in agent_evaluations if e.get("metrics", {}).get("success", False))
            summary["agent_success_rate"] = success_count / len(agent_evaluations)

        if workflow_evaluations:
            avg_success_rate = sum(
                e.get("metrics", {}).get("success_rate", 0) for e in workflow_evaluations
            ) / len(workflow_evaluations)
            summary["workflow_avg_success_rate"] = avg_success_rate

        return summary


