"""Tests for DRMAS agents."""

import pytest
import asyncio
from agents import (
    SatelliteDataAgent,
    FireRiskAgent,
    FloodRiskAgent,
    AirQualityAgent,
    HealthAdvisoryAgent,
)


@pytest.mark.asyncio
async def test_satellite_data_agent():
    """Test satellite data agent."""
    agent = SatelliteDataAgent()
    
    context = {
        "latitude": 37.7749,
        "longitude": -122.4194,
        "data_types": ["weather", "ndvi"],
    }
    
    result = await agent.run(context)
    assert result["status"] == "success"
    assert "result" in result


@pytest.mark.asyncio
async def test_fire_risk_agent():
    """Test fire risk agent."""
    agent = FireRiskAgent()
    
    context = {
        "weather": {
            "current": {
                "temperature": 35,
                "humidity": 25,
                "wind_speed": 20,
            }
        },
        "ndvi": {"vegetation_health": "dry", "ndvi": 0.2},
        "soil_moisture": {"soil_moisture": 0.2},
    }
    
    result = await agent.run(context)
    assert result["status"] == "success"
    assert "risk_level" in result.get("result", {})


@pytest.mark.asyncio
async def test_flood_risk_agent():
    """Test flood risk agent."""
    agent = FloodRiskAgent()
    
    context = {
        "rainfall": {
            "total_rainfall_mm": 150,
            "max_daily": 60,
        },
        "weather": {
            "current": {"humidity": 85},
            "forecast": [],
        },
    }
    
    result = await agent.run(context)
    assert result["status"] == "success"
    assert "risk_level" in result.get("result", {})


@pytest.mark.asyncio
async def test_air_quality_agent():
    """Test air quality agent."""
    agent = AirQualityAgent()
    
    context = {
        "latitude": 37.7749,
        "longitude": -122.4194,
    }
    
    result = await agent.run(context)
    assert result["status"] == "success"
    assert "current_aqi" in result.get("result", {})


@pytest.mark.asyncio
async def test_health_advisory_agent():
    """Test health advisory agent."""
    agent = HealthAdvisoryAgent()
    
    context = {
        "disaster_type": "fire",
        "risk_level": "high",
    }
    
    result = await agent.run(context)
    assert result["status"] == "success"
    assert "advisories" in result.get("result", {})


