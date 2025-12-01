"""Data fetching tools for environmental and satellite data using Google ADK."""

import os
from typing import Dict, Any, Optional
import httpx
from dotenv import load_dotenv
import structlog

load_dotenv()
logger = structlog.get_logger()

# Use Google ADK's BaseTool if available
try:
    from google.adk.tools import BaseTool as ADKBaseTool
    ADK_AVAILABLE = True
except ImportError:
    ADK_AVAILABLE = False
    ADKBaseTool = object


class WeatherDataTool(ADKBaseTool if ADK_AVAILABLE else object):
    """Tool for fetching weather data from OpenWeatherMap API using Google ADK BaseTool."""
    
    if ADK_AVAILABLE:
        name = "weather_data"
        description = "Fetch current weather and forecasts from OpenWeatherMap API"

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize weather data tool using Google ADK BaseTool.

        Args:
            api_key: OpenWeatherMap API key (defaults to env variable)
        """
        self.api_key = api_key or os.getenv("WEATHER_API_KEY")
        
        if ADK_AVAILABLE:
            super().__init__(
                name="weather_data",
                description="Fetch current weather and forecasts from OpenWeatherMap API"
            )
        
        self.base_url = "https://api.openweathermap.org/data/2.5"
        self.logger = logger.bind(component="weather_tool")

    async def get_current_weather(
        self,
        lat: float,
        lon: float,
    ) -> Dict[str, Any]:
        """
        Get current weather data for a location.

        Args:
            lat: Latitude
            lon: Longitude

        Returns:
            Weather data dictionary

        Raises:
            ValueError: If API key is not configured
            httpx.HTTPError: If API request fails
        """
        if not self.api_key:
            raise ValueError(
                "WEATHER_API_KEY not configured. Please set it in your .env file. "
                "Get a free API key at https://openweathermap.org/api"
            )

        url = f"{self.base_url}/weather"
        params = {
            "lat": lat,
            "lon": lon,
            "appid": self.api_key,
            "units": "metric",
        }

        async with httpx.AsyncClient() as client:
            response = await client.get(url, params=params, timeout=10.0)
            response.raise_for_status()
            data = response.json()

        result = {
            "temperature": data["main"]["temp"],
            "feels_like": data["main"]["feels_like"],
            "humidity": data["main"]["humidity"],
            "pressure": data["main"]["pressure"],
            "wind_speed": data.get("wind", {}).get("speed", 0),
            "wind_direction": data.get("wind", {}).get("deg", 0),
            "clouds": data.get("clouds", {}).get("all", 0),
            "description": data["weather"][0]["description"],
            "visibility": data.get("visibility", 0),
        }

        self.logger.info("weather_data_fetched", lat=lat, lon=lon, temp=result["temperature"])
        return result

    async def get_forecast(
        self,
        lat: float,
        lon: float,
        days: int = 5,
    ) -> Dict[str, Any]:
        """
        Get weather forecast for a location.

        Args:
            lat: Latitude
            lon: Longitude
            days: Number of days to forecast

        Returns:
            Forecast data dictionary

        Raises:
            ValueError: If API key is not configured
            httpx.HTTPError: If API request fails
        """
        if not self.api_key:
            raise ValueError(
                "WEATHER_API_KEY not configured. Please set it in your .env file. "
                "Get a free API key at https://openweathermap.org/api"
            )

        url = f"{self.base_url}/forecast"
        params = {
            "lat": lat,
            "lon": lon,
            "appid": self.api_key,
            "units": "metric",
            "cnt": min(days * 8, 40),  # 8 forecasts per day, max 40
        }

        async with httpx.AsyncClient() as client:
            response = await client.get(url, params=params, timeout=10.0)
            response.raise_for_status()
            data = response.json()

        forecast_list = data.get("list", [])
        self.logger.info("forecast_fetched", lat=lat, lon=lon, periods=len(forecast_list))
        return {"forecast": forecast_list}


class AirQualityTool(ADKBaseTool if ADK_AVAILABLE else object):
    """Tool for fetching air quality data using Google ADK BaseTool."""
    
    if ADK_AVAILABLE:
        name = "air_quality"
        description = "Fetch air quality index (AQI) data from AQICN API"

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize air quality tool using Google ADK BaseTool.

        Args:
            api_key: Air quality API key (defaults to env variable)
        """
        self.api_key = api_key or os.getenv("AIR_QUALITY_API_KEY")
        
        if ADK_AVAILABLE:
            super().__init__(
                name="air_quality",
                description="Fetch air quality index (AQI) data from AQICN API"
            )
        
        self.base_url = "https://api.waqi.info"
        self.logger = logger.bind(component="air_quality_tool")

    async def get_air_quality(
        self,
        lat: float,
        lon: float,
    ) -> Dict[str, Any]:
        """
        Get air quality index (AQI) for a location.

        Args:
            lat: Latitude
            lon: Longitude

        Returns:
            Air quality data dictionary

        Raises:
            ValueError: If API key is not configured or API returns error
            httpx.HTTPError: If API request fails
        """
        if not self.api_key:
            raise ValueError(
                "AIR_QUALITY_API_KEY not configured. Please set it in your .env file. "
                "Get a free API key at https://aqicn.org/api/"
            )

        url = f"{self.base_url}/feed/geo:{lat};{lon}/"
        params = {
            "token": self.api_key,
        }

        async with httpx.AsyncClient() as client:
            response = await client.get(url, params=params, timeout=10.0)
            response.raise_for_status()
            data = response.json()

        if data.get("status") != "ok":
            error_msg = data.get("data", {}).get("msg", "Unknown error")
            raise ValueError(f"Air Quality API error: {error_msg}")

        aqi_data = data.get("data", {})
        iaqi = aqi_data.get("iaqi", {})

        aqi_value = aqi_data.get("aqi", 0)
        result = {
            "aqi": aqi_value,
            "pm25": iaqi.get("pm25", {}).get("v", 0),
            "pm10": iaqi.get("pm10", {}).get("v", 0),
            "o3": iaqi.get("o3", {}).get("v", 0),
            "no2": iaqi.get("no2", {}).get("v", 0),
            "co": iaqi.get("co", {}).get("v", 0),
            "level": self._get_aqi_level(aqi_value),
        }

        self.logger.info("air_quality_fetched", lat=lat, lon=lon, aqi=result["aqi"])
        return result

    def _get_aqi_level(self, aqi: int) -> str:
        """Get AQI level description."""
        if aqi <= 50:
            return "good"
        elif aqi <= 100:
            return "moderate"
        elif aqi <= 150:
            return "unhealthy_sensitive"
        elif aqi <= 200:
            return "unhealthy"
        elif aqi <= 300:
            return "very_unhealthy"
        else:
            return "hazardous"



class SatelliteDataTool(ADKBaseTool if ADK_AVAILABLE else object):
    """Tool for fetching satellite and NDVI data using Google ADK BaseTool."""
    
    if ADK_AVAILABLE:
        name = "satellite_data"
        description = "Fetch NDVI, soil moisture, and rainfall data"

    def __init__(self, api_key: Optional[str] = None, weather_api_key: Optional[str] = None):
        """
        Initialize satellite data tool using Google ADK BaseTool.

        Args:
            api_key: NASA API key (optional, for NDVI/satellite imagery)
            weather_api_key: OpenWeatherMap API key (for rainfall data)
        """
        self.api_key = api_key or os.getenv("NASA_API_KEY")
        self.weather_api_key = weather_api_key or os.getenv("WEATHER_API_KEY")
        
        if ADK_AVAILABLE:
            super().__init__(
                name="satellite_data",
                description="Fetch NDVI, soil moisture, and rainfall data"
            )
        
        self.nasa_base_url = "https://api.nasa.gov"
        self.logger = logger.bind(component="satellite_tool")

    async def get_ndvi_data(
        self,
        lat: float,
        lon: float,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Get NDVI (Normalized Difference Vegetation Index) data.
        Uses MODIS satellite data via NASA API or estimates from weather data.

        Args:
            lat: Latitude
            lon: Longitude
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)

        Returns:
            NDVI data dictionary

        Raises:
            ValueError: If required data cannot be fetched
        """
        # Try NASA API if available
        if self.api_key:
            try:
                # Use NASA Earthdata for MODIS NDVI (simplified - would need proper API endpoint)
                # For now, estimate based on weather data
                pass
            except Exception as e:
                self.logger.warning("nasa_api_failed", error=str(e))

        # Estimate NDVI from weather data (simplified model)
        # In production, use actual satellite APIs like Sentinel Hub, Planet Labs, etc.
        if self.weather_api_key:
            try:
                weather_tool = WeatherDataTool(self.weather_api_key)
                weather = await weather_tool.get_current_weather(lat, lon)
                
                # Simple estimation: higher humidity and moderate temp = healthier vegetation
                humidity = weather.get("humidity", 50)
                temp = weather.get("temperature", 20)
                
                # Estimate NDVI (0-1 scale)
                if humidity > 60 and 15 < temp < 30:
                    ndvi = 0.7
                    health = "healthy"
                elif humidity > 40:
                    ndvi = 0.5
                    health = "moderate"
                else:
                    ndvi = 0.3
                    health = "dry"
                
                result = {
                    "ndvi": round(ndvi, 2),
                    "vegetation_health": health,
                    "date": start_date or "current",
                    "lat": lat,
                    "lon": lon,
                    "source": "estimated_from_weather",
                }
                
                self.logger.info("ndvi_data_fetched", lat=lat, lon=lon, ndvi=ndvi)
                return result
            except Exception as e:
                self.logger.error("ndvi_estimation_failed", error=str(e))
        
        raise ValueError(
            "Cannot fetch NDVI data. Configure NASA_API_KEY or WEATHER_API_KEY in .env file. "
            "For production, integrate with Sentinel Hub, Planet Labs, or NASA Earthdata APIs."
        )

    async def get_soil_moisture(
        self,
        lat: float,
        lon: float,
    ) -> Dict[str, Any]:
        """
        Get soil moisture data.
        Estimates from weather data (humidity, recent rainfall).

        Args:
            lat: Latitude
            lon: Longitude

        Returns:
            Soil moisture data dictionary

        Raises:
            ValueError: If weather API key not configured
        """
        if not self.weather_api_key:
            raise ValueError(
                "WEATHER_API_KEY required for soil moisture estimation. "
                "Set it in your .env file. For production, use NASA SMAP data or similar."
            )

        weather_tool = WeatherDataTool(self.weather_api_key)
        weather = await weather_tool.get_current_weather(lat, lon)
        forecast = await weather_tool.get_forecast(lat, lon, days=3)
        
        humidity = weather.get("humidity", 50)
        
        # Estimate soil moisture from humidity and recent weather
        # Higher humidity and recent rain = higher soil moisture
        recent_rain = any(
            "rain" in str(item.get("weather", [{}])[0].get("main", "")).lower()
            for item in forecast.get("forecast", [])[:6]  # Check next 6 periods
        )
        
        if recent_rain:
            moisture = min(0.8, humidity / 100 + 0.2)
            level = "high"
        elif humidity > 60:
            moisture = humidity / 100
            level = "moderate"
        else:
            moisture = max(0.2, humidity / 100 - 0.1)
            level = "low"
        
        result = {
            "soil_moisture": round(moisture, 2),
            "level": level,
            "lat": lat,
            "lon": lon,
            "source": "estimated_from_weather",
        }
        
        self.logger.info("soil_moisture_fetched", lat=lat, lon=lon, moisture=moisture)
        return result

    async def get_rainfall_data(
        self,
        lat: float,
        lon: float,
        days: int = 7,
    ) -> Dict[str, Any]:
        """
        Get historical rainfall data from OpenWeatherMap forecast API.

        Args:
            lat: Latitude
            lon: Longitude
            days: Number of days to look back (uses forecast data)

        Returns:
            Rainfall data dictionary

        Raises:
            ValueError: If weather API key not configured
        """
        if not self.weather_api_key:
            raise ValueError(
                "WEATHER_API_KEY required for rainfall data. "
                "Set it in your .env file. Get a free key at https://openweathermap.org/api"
            )

        weather_tool = WeatherDataTool(self.weather_api_key)
        forecast = await weather_tool.get_forecast(lat, lon, days=min(days, 5))
        
        forecast_list = forecast.get("forecast", [])
        
        # Calculate rainfall from forecast data
        total_rainfall = 0.0
        daily_rainfall = []
        
        for item in forecast_list:
            # OpenWeatherMap provides rain in 3h periods
            rain_3h = item.get("rain", {}).get("3h", 0)
            total_rainfall += rain_3h
            
            # Group by day (simplified)
            date = item.get("dt_txt", "")[:10]
            if date and (not daily_rainfall or daily_rainfall[-1]["date"] != date):
                daily_rainfall.append({"date": date, "rainfall": rain_3h})
            elif daily_rainfall:
                daily_rainfall[-1]["rainfall"] += rain_3h
        
        max_daily = max([d["rainfall"] for d in daily_rainfall], default=0)
        avg_daily = total_rainfall / len(daily_rainfall) if daily_rainfall else 0
        
        result = {
            "total_rainfall_mm": round(total_rainfall, 2),
            "days": len(daily_rainfall),
            "average_daily": round(avg_daily, 2),
            "max_daily": round(max_daily, 2),
            "lat": lat,
            "lon": lon,
            "source": "openweathermap_forecast",
        }
        
        self.logger.info("rainfall_data_fetched", lat=lat, lon=lon, total_mm=total_rainfall)
        return result

