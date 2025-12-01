"""Basic usage example for DRMAS."""

import asyncio
from main import DisasterResponseSystem


async def example_monitor_location():
    """Example: Monitor a location for disaster risks."""
    system = DisasterResponseSystem()
    
    try:
        await system.initialize()

        # Monitor San Francisco
        result = await system.monitor_location(
            latitude=37.7749,
            longitude=-122.4194,
            location_name="San Francisco, CA",
        )

        print("=" * 60)
        print("DISASTER MONITORING RESULTS")
        print("=" * 60)
        print(f"\nLocation: {result['location']['name']}")
        print(f"Coordinates: {result['location']['latitude']}, {result['location']['longitude']}")
        print(f"\nOverall Risk Level: {result['overall_risk_level'].upper()}")
        print(f"Primary Disaster Type: {result['primary_disaster'].upper()}")

        print("\n--- Risk Assessments ---")
        fire_risk = result['risk_assessments']['fire']
        print(f"Fire Risk: {fire_risk.get('risk_level', 'N/A').upper()}")
        print(f"  Score: {fire_risk.get('risk_score', 0)}")
        print(f"  Factors: {', '.join(fire_risk.get('risk_factors', []))}")

        flood_risk = result['risk_assessments']['flood']
        print(f"\nFlood Risk: {flood_risk.get('risk_level', 'N/A').upper()}")
        print(f"  Score: {flood_risk.get('risk_score', 0)}")
        print(f"  Factors: {', '.join(flood_risk.get('risk_factors', []))}")

        air_quality = result['risk_assessments']['air_quality']
        print(f"\nAir Quality: {air_quality.get('level', 'N/A').upper()}")
        print(f"  AQI: {air_quality.get('current_aqi', 'N/A')}")
        print(f"  Severity: {air_quality.get('severity', 'N/A').upper()}")

        print("\n--- Health Advisories ---")
        health = result['health_advisories']
        if health.get('advisories'):
            for advisory in health['advisories']:
                print(f"  • {advisory}")

        print("\n" + "=" * 60)

    finally:
        await system.shutdown()


async def example_evacuation_planning():
    """Example: Plan evacuation route."""
    system = DisasterResponseSystem()
    
    try:
        await system.initialize()

        # Plan evacuation route
        route_result = await system.plan_evacuation_route(
            start_location="37.7749,-122.4194",  # San Francisco
            safe_location="37.7849,-122.4094",  # Nearby safe location
        )

        print("Evacuation Route Planned:")
        print(route_result)

    finally:
        await system.shutdown()


if __name__ == "__main__":
    print("Running basic usage examples...\n")
    asyncio.run(example_monitor_location())


