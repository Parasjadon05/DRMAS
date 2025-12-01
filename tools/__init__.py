"""Custom tools for DRMAS agents."""

from .tomtom_tools import TomTomMapsTool
from .data_fetching_tools import WeatherDataTool, AirQualityTool, SatelliteDataTool

try:
    from .gemini_tool import GeminiTool
    __all__ = [
        "TomTomMapsTool",
        "WeatherDataTool",
        "AirQualityTool",
        "SatelliteDataTool",
        "GeminiTool",
    ]
except ImportError:
    __all__ = [
        "TomTomMapsTool",
        "WeatherDataTool",
        "AirQualityTool",
        "SatelliteDataTool",
    ]

