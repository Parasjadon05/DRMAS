"""Tests for agent orchestrator."""

import pytest
import asyncio
from core import AgentOrchestrator
from agents import SatelliteDataAgent, FireRiskAgent


@pytest.mark.asyncio
async def test_sequential_execution():
    """Test sequential agent execution."""
    orchestrator = AgentOrchestrator()
    
    orchestrator.register_agent(SatelliteDataAgent())
    orchestrator.register_agent(FireRiskAgent())
    
    context = {
        "latitude": 37.7749,
        "longitude": -122.4194,
    }
    
    result = await orchestrator.run_sequential(
        ["satellite_data_agent", "fire_risk_agent"],
        context,
    )
    
    assert result["execution_type"] == "sequential"
    assert len(result["results"]) == 2


@pytest.mark.asyncio
async def test_parallel_execution():
    """Test parallel agent execution."""
    orchestrator = AgentOrchestrator()
    
    orchestrator.register_agent(SatelliteDataAgent())
    orchestrator.register_agent(FireRiskAgent())
    
    result = await orchestrator.run_parallel(
        [
            {
                "agent_name": "satellite_data_agent",
                "context_overrides": {
                    "latitude": 37.7749,
                    "longitude": -122.4194,
                },
            },
            {
                "agent_name": "fire_risk_agent",
                "context_overrides": {
                    "weather": {"current": {"temperature": 30}},
                },
            },
        ],
        {},
    )
    
    assert result["execution_type"] == "parallel"
    assert len(result["results"]) == 2


