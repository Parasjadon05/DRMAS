"""Supply Chain Agent - Suggests rescue supply needs."""

from typing import Dict, Any, List
from core.agent_base import BaseAgent


class SupplyChainAgent(BaseAgent):
    """Agent that suggests rescue supply needs based on disaster type and scale."""

    def __init__(self, memory=None):
        """Initialize supply chain agent."""
        super().__init__(
            name="supply_chain_agent",
            description="Analyzes disaster situation and suggests required supplies and resources",
            memory=memory,
        )

    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Suggest required supplies based on disaster situation.

        Expected context:
            - disaster_type: str (fire, flood, air_quality, etc.)
            - risk_level: str (low, medium, high, critical)
            - affected_population: int (optional)
            - location: dict with location info

        Returns:
            Supply recommendations
        """
        disaster_type = context.get("disaster_type", "general")
        risk_level = context.get("risk_level", "low")
        affected_population = context.get("affected_population", 1000)

        # Base supplies needed
        supplies = {}
        priority = []

        # Fire-related supplies
        if disaster_type == "fire":
            supplies["firefighting"] = {
                "water": f"{affected_population * 100} liters",
                "fire_extinguishers": max(10, affected_population // 100),
                "fire_trucks": max(2, affected_population // 500),
            }
            supplies["safety"] = {
                "n95_masks": affected_population * 2,
                "goggles": affected_population,
                "first_aid_kits": max(20, affected_population // 50),
            }
            priority.extend(["firefighting", "safety"])

        # Flood-related supplies
        elif disaster_type == "flood":
            supplies["shelter"] = {
                "tents": max(10, affected_population // 10),
                "blankets": affected_population * 2,
                "sleeping_bags": affected_population,
            }
            supplies["food_water"] = {
                "bottled_water": f"{affected_population * 5} liters",
                "non_perishable_food": f"{affected_population * 3} meals",
                "water_purification_tablets": affected_population * 10,
            }
            supplies["medical"] = {
                "first_aid_kits": max(20, affected_population // 50),
                "antibiotics": "As needed",
                "tetanus_shots": "As needed",
            }
            priority.extend(["shelter", "food_water", "medical"])

        # Air quality supplies
        elif disaster_type == "air_quality":
            supplies["respiratory"] = {
                "n95_masks": affected_population * 3,
                "air_purifiers": max(10, affected_population // 100),
                "oxygen_tanks": max(5, affected_population // 200),
            }
            priority.extend(["respiratory"])

        # General emergency supplies
        supplies["communication"] = {
            "radios": max(5, affected_population // 200),
            "satellite_phones": max(2, affected_population // 500),
            "batteries": "Multiple packs",
        }

        supplies["logistics"] = {
            "vehicles": max(2, affected_population // 500),
            "fuel": "As needed",
            "generators": max(2, affected_population // 500),
        }

        # Adjust quantities based on risk level
        multiplier = {
            "low": 0.5,
            "medium": 1.0,
            "high": 1.5,
            "critical": 2.0,
        }.get(risk_level, 1.0)

        # Scale supplies
        for category in supplies:
            if isinstance(supplies[category], dict):
                for item, quantity in supplies[category].items():
                    if isinstance(quantity, (int, float)):
                        supplies[category][item] = int(quantity * multiplier)

        # Generate procurement recommendations
        recommendations = []
        if risk_level in ["high", "critical"]:
            recommendations.append("Immediate procurement required")
            recommendations.append("Contact local suppliers and emergency services")
        if risk_level == "critical":
            recommendations.append("Request assistance from neighboring regions")
            recommendations.append("Activate emergency supply chains")

        return {
            "disaster_type": disaster_type,
            "risk_level": risk_level,
            "affected_population": affected_population,
            "supplies": supplies,
            "priority_order": priority,
            "recommendations": recommendations,
            "estimated_cost": "Calculate based on local prices",
        }


