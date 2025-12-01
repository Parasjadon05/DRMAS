"""Main entry point for Disaster Response Multi-Agent System."""

import asyncio
import os
from dotenv import load_dotenv

from core import AgentOrchestrator, SessionManager, MemoryBank
from agents import (
    SatelliteDataAgent,
    FireRiskAgent,
    FloodRiskAgent,
    AirQualityAgent,
    HealthAdvisoryAgent,
    LocationAgent,
    SupplyChainAgent,
    EvacuationRouteAgent,
    AlertAgent,
    ReportAgent,
    MemoryAgent,
    PolicyAgent,
    VolunteerAgent,
)
from observability import setup_logging, Tracer, MetricsCollector

load_dotenv()
setup_logging()


def validate_environment():
    """Validate that all required environment variables are set."""
    required_keys = {
        "WEATHER_API_KEY": "OpenWeatherMap API key (https://openweathermap.org/api)",
        "TOMTOM_API_KEY": "TomTom Maps API key (https://developer.tomtom.com/)",
        "AIR_QUALITY_API_KEY": "Air Quality API key (https://aqicn.org/api/)",
    }
    
    missing = []
    for key, description in required_keys.items():
        if not os.getenv(key):
            missing.append(f"  - {key}: {description}")
    
    if missing:
        raise ValueError(
            "Missing required API keys. Please set the following in your .env file:\n" +
            "\n".join(missing) + "\n\n" +
            "Copy .env.example to .env and fill in your API keys."
        )
    
    # MongoDB Atlas is required
    mongodb_uri = os.getenv("MONGODB_URI")
    if not mongodb_uri:
        missing.append("  - MONGODB_URI: MongoDB Atlas connection string (https://www.mongodb.com/cloud/atlas)")
    elif not mongodb_uri.startswith("mongodb+srv://"):
        print("⚠ WARNING: MONGODB_URI should use MongoDB Atlas format: mongodb+srv://...")
        print("   Get free Atlas cluster at: https://www.mongodb.com/cloud/atlas")


class DisasterResponseSystem:
    """Main system class for Disaster Response Multi-Agent System."""

    def __init__(self):
        """Initialize the DRMAS system."""
        # Initialize core components
        self.session_manager = SessionManager()
        self.memory_bank = MemoryBank()
        self.orchestrator = AgentOrchestrator(
            session_manager=self.session_manager,
            memory_bank=self.memory_bank,
        )
        self.tracer = Tracer()
        self.metrics = MetricsCollector()

        # Initialize all agents
        self._initialize_agents()

    def _initialize_agents(self):
        """Initialize and register all agents."""
        # Create agents with memory bank
        memory_agent = MemoryAgent(memory_bank=self.memory_bank)
        
        agents = [
            SatelliteDataAgent(memory=self.memory_bank),
            FireRiskAgent(memory=self.memory_bank),
            FloodRiskAgent(memory=self.memory_bank),
            AirQualityAgent(memory=self.memory_bank),
            HealthAdvisoryAgent(memory=self.memory_bank),
            LocationAgent(memory=self.memory_bank),
            SupplyChainAgent(memory=self.memory_bank),
            EvacuationRouteAgent(memory=self.memory_bank),
            AlertAgent(memory=self.memory_bank),
            ReportAgent(memory=self.memory_bank),
            memory_agent,
            PolicyAgent(memory=self.memory_bank),
            VolunteerAgent(memory=self.memory_bank),
        ]

        # Register all agents
        self.orchestrator.register_agents(agents)

    async def initialize(self):
        """Initialize system connections."""
        await self.memory_bank.connect()

    async def shutdown(self):
        """Shutdown system connections."""
        await self.memory_bank.disconnect()

    async def monitor_location(
        self,
        latitude: float,
        longitude: float,
        location_name: str = None,
    ) -> dict:
        """
        Monitor a location for disaster risks.

        Args:
            latitude: Location latitude
            longitude: Location longitude
            location_name: Optional location name

        Returns:
            Comprehensive monitoring results
        """
        trace_id = f"monitor_{latitude}_{longitude}"
        self.tracer.start_trace(trace_id, "location_monitoring", {
            "latitude": latitude,
            "longitude": longitude,
            "location_name": location_name,
        })

        # Create session
        session_id = self.session_manager.create_session(
            initial_context={
                "latitude": latitude,
                "longitude": longitude,
                "location_name": location_name,
            }
        )

        try:
            # Step 1: Fetch satellite/environmental data (parallel with location info)
            self.tracer.add_span(trace_id, "data_collection")
            
            parallel_results = await self.orchestrator.run_parallel(
                [
                    {
                        "agent_name": "satellite_data_agent",
                        "context_overrides": {
                            "latitude": latitude,
                            "longitude": longitude,
                        },
                    },
                    {
                        "agent_name": "location_agent",
                        "context_overrides": {
                            "latitude": latitude,
                            "longitude": longitude,
                        },
                    },
                ],
                {"latitude": latitude, "longitude": longitude},
                session_id=session_id,
            )

            # Extract data
            satellite_result = next(
                (r for r in parallel_results["results"] if r["agent"] == "satellite_data_agent"),
                {}
            )
            location_result = next(
                (r for r in parallel_results["results"] if r["agent"] == "location_agent"),
                {}
            )

            satellite_data = satellite_result.get("result", {}).get("data", {})
            location_info = location_result.get("result", {})

            # Step 2: Run risk assessments in parallel
            self.tracer.add_span(trace_id, "risk_assessment")

            risk_context = {
                "latitude": latitude,
                "longitude": longitude,
                "weather": satellite_data.get("weather", {}),
                "ndvi": satellite_data.get("ndvi", {}),
                "rainfall": satellite_data.get("rainfall", {}),
                "soil_moisture": satellite_data.get("soil_moisture", {}),
            }

            risk_results = await self.orchestrator.run_parallel(
                [
                    {
                        "agent_name": "fire_risk_agent",
                        "context_overrides": risk_context,
                    },
                    {
                        "agent_name": "flood_risk_agent",
                        "context_overrides": risk_context,
                    },
                    {
                        "agent_name": "air_quality_agent",
                        "context_overrides": {
                            "latitude": latitude,
                            "longitude": longitude,
                        },
                    },
                ],
                risk_context,
                session_id=session_id,
            )

            # Extract risk assessments
            fire_risk = next(
                (r for r in risk_results["results"] if r["agent"] == "fire_risk_agent"),
                {}
            )
            flood_risk = next(
                (r for r in risk_results["results"] if r["agent"] == "flood_risk_agent"),
                {}
            )
            air_quality = next(
                (r for r in risk_results["results"] if r["agent"] == "air_quality_agent"),
                {}
            )

            # Determine highest risk
            risk_levels = {
                fire_risk.get("result", {}).get("risk_level", "low"): "fire",
                flood_risk.get("result", {}).get("risk_level", "low"): "flood",
                air_quality.get("result", {}).get("severity", "low"): "air_quality",
            }

            highest_risk = max(
                [k for k in risk_levels.keys()],
                key=lambda x: {"critical": 4, "high": 3, "medium": 2, "low": 1}.get(x, 0)
            )
            primary_disaster = risk_levels.get(highest_risk, "general")

            # Step 3: Generate health advisories and other responses
            self.tracer.add_span(trace_id, "response_generation")

            response_context = {
                "disaster_type": primary_disaster,
                "risk_level": highest_risk,
                "location": {"latitude": latitude, "longitude": longitude},
            }

            # Generate health advisories
            health_result = await self.orchestrator.run_sequential(
                ["health_advisory_agent"],
                {
                    **response_context,
                    "additional_data": air_quality.get("result", {}),
                },
                session_id=session_id,
            )

            # Step 4: Store in memory
            if highest_risk in ["high", "critical"]:
                await self.memory_bank.store_disaster_event(
                    event_type=primary_disaster,
                    location={"latitude": latitude, "longitude": longitude},
                    severity=highest_risk,
                    data={
                        "fire_risk": fire_risk.get("result", {}),
                        "flood_risk": flood_risk.get("result", {}),
                        "air_quality": air_quality.get("result", {}),
                    },
                )

            self.tracer.end_trace(trace_id, "success")

            return {
                "location": {
                    "latitude": latitude,
                    "longitude": longitude,
                    "name": location_name,
                },
                "satellite_data": satellite_data,
                "location_info": location_info,
                "risk_assessments": {
                    "fire": fire_risk.get("result", {}),
                    "flood": flood_risk.get("result", {}),
                    "air_quality": air_quality.get("result", {}),
                },
                "health_advisories": health_result["results"][0].get("result", {}),
                "primary_disaster": primary_disaster,
                "overall_risk_level": highest_risk,
                "session_id": session_id,
            }

        except Exception as e:
            self.tracer.end_trace(trace_id, "error", {"error": str(e)})
            raise

    async def generate_disaster_report(
        self,
        disaster_type: str,
        location: str,
        latitude: float = None,
        longitude: float = None,
    ) -> dict:
        """
        Generate comprehensive disaster report.

        Args:
            disaster_type: Type of disaster
            location: Location name or description
            latitude: Optional latitude
            longitude: Optional longitude

        Returns:
            Comprehensive disaster report
        """
        # This would integrate all agents to generate a full report
        # For now, return a simplified version
        return {
            "disaster_type": disaster_type,
            "location": location,
            "status": "report_generated",
        }

    async def plan_evacuation_route(
        self,
        start_location: str,
        safe_location: str = None,
    ) -> dict:
        """
        Plan evacuation route.

        Args:
            start_location: Starting location (lat,lon or address)
            safe_location: Safe destination (lat,lon or address)

        Returns:
            Evacuation route information
        """
        # Parse locations and call evacuation route agent
        return {
            "start": start_location,
            "destination": safe_location,
            "status": "route_planned",
        }


async def main():
    """Main function for testing."""
    # Validate environment first
    try:
        validate_environment()
    except ValueError as e:
        print("ERROR: Environment validation failed")
        print(str(e))
        return
    
    system = DisasterResponseSystem()
    
    try:
        print("Initializing DRMAS system...")
        await system.initialize()
        print("✓ System initialized successfully\n")

        # Example: Monitor a location
        print("Monitoring location: San Francisco, CA...")
        result = await system.monitor_location(
            latitude=37.7749,
            longitude=-122.4194,
            location_name="San Francisco",
        )

        print("\n" + "=" * 60)
        print("MONITORING RESULTS")
        print("=" * 60)
        print(f"Location: {result['location']['name']}")
        print(f"Coordinates: {result['location']['latitude']}, {result['location']['longitude']}")
        print(f"\nOverall Risk Level: {result['overall_risk_level'].upper()}")
        print(f"Primary Disaster: {result['primary_disaster'].upper()}")
        
        print("\n--- Risk Assessments ---")
        fire_risk = result['risk_assessments']['fire']
        print(f"Fire Risk: {fire_risk.get('risk_level', 'N/A').upper()} (Score: {fire_risk.get('risk_score', 0)})")
        
        flood_risk = result['risk_assessments']['flood']
        print(f"Flood Risk: {flood_risk.get('risk_level', 'N/A').upper()} (Score: {flood_risk.get('risk_score', 0)})")
        
        air_quality = result['risk_assessments']['air_quality']
        print(f"Air Quality: {air_quality.get('level', 'N/A').upper()} (AQI: {air_quality.get('current_aqi', 'N/A')})")
        
        print("\n--- Health Advisories ---")
        health = result.get('health_advisories', {})
        for advisory in health.get('advisories', [])[:3]:  # Show first 3
            print(f"  • {advisory}")
        
        print("\n" + "=" * 60)

    except Exception as e:
        print(f"\nERROR: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
    finally:
        await system.shutdown()
        print("\nSystem shutdown complete.")


if __name__ == "__main__":
    asyncio.run(main())

