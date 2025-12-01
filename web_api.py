"""Web API for DRMAS using FastAPI for deployment."""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict, Any
import asyncio
from main import DisasterResponseSystem, validate_environment
from observability import setup_logging

setup_logging()

app = FastAPI(
    title="Disaster Response Multi-Agent System (DRMAS)",
    description="AI-powered disaster detection and response coordination system",
    version="1.0.0",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global system instance
system: Optional[DisasterResponseSystem] = None


class MonitorRequest(BaseModel):
    latitude: float
    longitude: float
    location_name: Optional[str] = None


class MonitorResponse(BaseModel):
    status: str
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    session_id: Optional[str] = None


@app.on_event("startup")
async def startup_event():
    """Initialize system on startup - deferred to avoid blocking."""
    # Don't initialize on startup - do it lazily on first request
    # This prevents Cloud Run from timing out during startup
    print("✓ Web API server starting...")
    print("✓ System will initialize on first request")


@app.on_event("shutdown")
async def shutdown_event():
    """Shutdown system on shutdown."""
    global system
    if system:
        await system.shutdown()


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "Disaster Response Multi-Agent System (DRMAS)",
        "version": "1.0.0",
        "status": "operational",
        "agents": system.orchestrator.get_registered_agents() if system else [],
        "docs": {
            "swagger_ui": "/docs",
            "redoc": "/redoc",
            "openapi_json": "/openapi.json",
            "api_docs": "/api-docs"
        }
    }


@app.get("/api-docs")
async def api_docs():
    """API documentation endpoint with examples."""
    base_url = "https://drmas-334451141424.us-central1.run.app"
    
    return {
        "title": "DRMAS API Documentation",
        "version": "1.0.0",
        "description": "Disaster Response Multi-Agent System REST API",
        "base_url": base_url,
        "endpoints": {
            "GET /": {
                "description": "Root endpoint - System information",
                "example": f"{base_url}/",
                "response": {
                    "name": "Disaster Response Multi-Agent System (DRMAS)",
                    "version": "1.0.0",
                    "status": "operational",
                    "agents": ["satellite_data_agent", "fire_risk_agent", "flood_risk_agent", "air_quality_agent"]
                }
            },
            "GET /health": {
                "description": "Health check endpoint",
                "example": f"{base_url}/health",
                "response": {
                    "status": "healthy",
                    "healthy": True,
                    "agents_count": 13
                }
            },
            "GET /metrics": {
                "description": "Get system metrics",
                "example": f"{base_url}/metrics",
                "response": {
                    "metrics": {"total_requests": 0, "success_rate": 1.0},
                    "active_sessions": 0
                }
            },
            "POST /monitor": {
                "description": "Monitor a location for disaster risks",
                "example": f"{base_url}/monitor",
                "method": "POST",
                "request_body": {
                    "latitude": 37.7749,
                    "longitude": -122.4194,
                    "location_name": "San Francisco"
                },
                "curl_example": f'curl -X POST {base_url}/monitor \\\n  -H "Content-Type: application/json" \\\n  -d \'{{"latitude": 37.7749, "longitude": -122.4194, "location_name": "San Francisco"}}\'',
                "response": {
                    "status": "success",
                    "result": {
                        "location": {"latitude": 37.7749, "longitude": -122.4194, "name": "San Francisco"},
                        "risk_assessments": {
                            "fire": {"risk_level": "high", "risk_score": 75},
                            "flood": {"risk_level": "medium", "risk_score": 45},
                            "air_quality": {"level": "moderate", "current_aqi": 65}
                        },
                        "health_advisories": {
                            "advisories": ["Stay indoors", "Use air purifiers", "Monitor official updates"]
                        },
                        "overall_risk_level": "high",
                        "primary_disaster": "fire"
                    }
                }
            },
            "GET /agents": {
                "description": "List all registered agents",
                "example": f"{base_url}/agents",
                "response": {
                    "agents": [
                        {
                            "name": "fire_risk_agent",
                            "description": "Analyzes fire risk based on environmental conditions"
                        }
                    ],
                    "total": 13
                }
            },
            "GET /docs": {
                "description": "Interactive Swagger UI documentation",
                "example": f"{base_url}/docs",
                "note": "FastAPI automatically generates interactive API docs"
            },
            "GET /redoc": {
                "description": "ReDoc documentation",
                "example": f"{base_url}/redoc",
                "note": "Alternative documentation interface"
            }
        },
        "agents": [
            "satellite_data_agent",
            "fire_risk_agent",
            "flood_risk_agent",
            "air_quality_agent",
            "health_advisory_agent",
            "location_agent",
            "supply_chain_agent",
            "evacuation_route_agent",
            "alert_agent",
            "report_agent",
            "memory_agent",
            "policy_agent",
            "volunteer_agent"
        ],
        "test_commands": {
            "health_check": f"curl {base_url}/health",
            "monitor_location": f'curl -X POST {base_url}/monitor -H "Content-Type: application/json" -d \'{{"latitude": 37.7749, "longitude": -122.4194, "location_name": "San Francisco"}}\'',
            "list_agents": f"curl {base_url}/agents",
            "get_metrics": f"curl {base_url}/metrics"
        }
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    # Always return healthy=True to allow Cloud Run health checks to pass
    # System initialization happens asynchronously
    if not system:
        return {
            "status": "initializing",
            "healthy": True,  # Return True so Cloud Run doesn't kill the container
            "message": "System initializing, will be ready shortly"
        }
    
    try:
        # Check MongoDB connection if system is initialized
        await system.memory_bank.client.admin.command("ping")
        return {
            "status": "healthy",
            "healthy": True,
            "agents_count": len(system.orchestrator.get_registered_agents()),
        }
    except Exception as e:
        # Still return healthy=True to prevent Cloud Run from restarting
        return {
            "status": "degraded",
            "healthy": True,
            "error": str(e),
            "message": "Service running but some components unavailable"
        }


@app.get("/metrics")
async def metrics():
    """Get system metrics."""
    if not system:
        return {"metrics": {}, "message": "System not yet initialized"}
    
    return {
        "metrics": system.metrics.get_metrics_summary(),
        "active_sessions": system.session_manager.get_active_sessions_count(),
    }


async def ensure_system_initialized():
    """Ensure system is initialized, initialize if needed."""
    global system
    if system is None:
        try:
            # Try to validate environment, but don't fail if some vars are missing
            try:
                validate_environment()
            except Exception as e:
                print(f"⚠ Warning: Environment validation failed: {e}")
                # Continue anyway - some features may not work
            
            system = DisasterResponseSystem()
            await system.initialize()
            print("✓ DRMAS system initialized")
        except Exception as e:
            print(f"⚠ Warning: System initialization failed: {e}")
            import traceback
            traceback.print_exc()
            raise HTTPException(status_code=503, detail=f"System initialization failed: {str(e)}")


@app.post("/monitor", response_model=MonitorResponse)
async def monitor_location(request: MonitorRequest):
    """
    Monitor a location for disaster risks.
    
    This endpoint triggers the full multi-agent workflow:
    1. Data collection (parallel)
    2. Risk assessment (parallel)
    3. Response planning (sequential)
    4. Report generation
    """
    await ensure_system_initialized()
    
    try:
        result = await system.monitor_location(
            latitude=request.latitude,
            longitude=request.longitude,
            location_name=request.location_name,
        )
        
        return MonitorResponse(
            status="success",
            result=result,
            session_id=result.get("session_id"),
        )
    except Exception as e:
        return MonitorResponse(
            status="error",
            error=str(e),
        )


@app.get("/agents")
async def list_agents():
    """List all registered agents."""
    await ensure_system_initialized()
    
    agents_info = []
    for agent_name in system.orchestrator.get_registered_agents():
        agent = system.orchestrator.get_agent(agent_name)
        if agent:
            agents_info.append(agent.get_info())
    
    return {
        "agents": agents_info,
        "total": len(agents_info),
    }


if __name__ == "__main__":
    import uvicorn
    import os
    port = int(os.getenv("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=port)


