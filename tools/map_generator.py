"""Map Generator - Creates static map images with evacuation routes."""

import os
from typing import Dict, Any, List, Optional
import httpx
import base64
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
import structlog
from dotenv import load_dotenv

load_dotenv()
logger = structlog.get_logger()


class MapGenerator:
    """Generates static map images showing disaster location and evacuation routes."""
    
    def __init__(self):
        """Initialize map generator."""
        self.logger = logger.bind(component="map_generator")
        self.google_maps_api_key = os.getenv("GOOGLE_MAPS_API_KEY")
        self.tomtom_api_key = os.getenv("TOMTOM_API_KEY")
    
    async def generate_evacuation_map(
        self,
        location: Dict[str, Any],
        evacuation_routes: Optional[List[Dict[str, Any]]] = None,
        shelters: Optional[List[Dict[str, Any]]] = None,
        map_size: str = "600x400",
    ) -> bytes:
        """
        Generate static map image with evacuation routes.
        
        Args:
            location: Location dict with name, latitude, longitude
            evacuation_routes: List of evacuation routes with waypoints
            shelters: List of shelter locations
            map_size: Map size (width x height)
        
        Returns:
            Map image as bytes (PNG format)
        """
        lat = location.get("latitude")
        lon = location.get("longitude")
        
        if not lat or not lon:
            raise ValueError("Location must have latitude and longitude")
        
        # Try Google Maps Static API first, fallback to TomTom
        if self.google_maps_api_key:
            return await self._generate_google_maps_image(
                lat, lon, evacuation_routes, shelters, map_size
            )
        elif self.tomtom_api_key:
            return await self._generate_tomtom_maps_image(
                lat, lon, evacuation_routes, shelters, map_size
            )
        else:
            # Fallback: Generate simple map using PIL
            return await self._generate_simple_map(
                lat, lon, evacuation_routes, shelters, map_size
            )
    
    async def _generate_google_maps_image(
        self,
        lat: float,
        lon: float,
        evacuation_routes: Optional[List[Dict]],
        shelters: Optional[List[Dict]],
        map_size: str,
    ) -> bytes:
        """Generate map using Google Maps Static API."""
        base_url = "https://maps.googleapis.com/maps/api/staticmap"
        
        params = {
            "center": f"{lat},{lon}",
            "zoom": 13,
            "size": map_size,
            "key": self.google_maps_api_key,
            "maptype": "roadmap",
        }
        
        # Build markers list - Google Maps requires separate markers parameters
        markers_list = []
        
        # Add disaster location marker (red)
        markers_list.append(f"color:red|label:A|{lat},{lon}")
        
        # Add shelter markers (green)
        if shelters:
            for i, shelter in enumerate(shelters[:5]):  # Limit to 5 shelters
                s_lat = shelter.get("latitude")
                s_lon = shelter.get("longitude")
                if s_lat and s_lon:
                    label = chr(65 + i + 1) if i < 25 else str(i + 1)  # B, C, D, etc.
                    markers_list.append(f"color:green|label:{label}|{s_lat},{s_lon}")
        
        # Add evacuation route paths
        paths_list = []
        if evacuation_routes:
            for i, route in enumerate(evacuation_routes[:3]):  # Limit to 3 routes
                waypoints = route.get("waypoints", [])
                if waypoints and len(waypoints) >= 2:
                    path_str = "|".join([f"{wp['lat']},{wp['lon']}" for wp in waypoints])
                    color = ["0x0000FF", "0x00FF00", "0xFF00FF"][i % 3]  # Blue, Green, Magenta
                    paths_list.append(f"color:{color}|weight:5|{path_str}")
        
        # Build URL manually to handle multiple markers and paths parameters
        # httpx doesn't handle multiple params with same name well, so build URL manually
        from urllib.parse import urlencode
        
        # Build params dict, then manually add multiple markers/paths
        base_params = {
            "center": f"{lat},{lon}",
            "zoom": "13",
            "size": map_size,
            "key": self.google_maps_api_key,
            "maptype": "roadmap",
        }
        
        # Start with base URL and base params
        url_parts = [base_url + "?" + urlencode(base_params)]
        
        # Add markers (multiple markers parameters)
        for marker in markers_list:
            url_parts.append(f"markers={marker}")
        
        # Add paths (multiple path parameters)
        for path in paths_list:
            url_parts.append(f"path={path}")
        
        # Build final URL
        final_url = "&".join(url_parts)
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(final_url, timeout=10.0)
                response.raise_for_status()
                
                # Check if response is actually an image
                content_type = response.headers.get("content-type", "")
                if "image" not in content_type:
                    # Check if it's an error response
                    if response.text.startswith("<?xml") or "error" in response.text.lower():
                        error_msg = response.text[:200] if len(response.text) < 200 else response.text[:200] + "..."
                        raise ValueError(f"Google Maps API error: {error_msg}")
                    raise ValueError(f"Expected image, got {content_type}")
                
                self.logger.info("map_image_generated", provider="google_maps", size=map_size)
                return response.content
                
        except Exception as e:
            self.logger.warning("google_maps_failed", error=str(e))
            # Fallback to simple map
            return await self._generate_simple_map(lat, lon, evacuation_routes, shelters, map_size)
    
    async def _generate_tomtom_maps_image(
        self,
        lat: float,
        lon: float,
        evacuation_routes: Optional[List[Dict]],
        shelters: Optional[List[Dict]],
        map_size: str,
    ) -> bytes:
        """Generate map using TomTom Static Maps API."""
        width, height = map_size.split("x")
        
        base_url = f"https://api.tomtom.com/map/1/staticimage"
        
        # Build markers string - TomTom format: lat,lon,color,label|lat,lon,color,label
        markers_parts = []
        
        # Disaster location marker (red)
        markers_parts.append(f"{lat},{lon},red,A")
        
        # Shelter markers (green)
        if shelters:
            for i, shelter in enumerate(shelters[:5]):
                s_lat = shelter.get("latitude")
                s_lon = shelter.get("longitude")
                if s_lat and s_lon:
                    label = chr(66 + i) if i < 25 else str(i + 1)  # B, C, D, etc.
                    markers_parts.append(f"{s_lat},{s_lon},green,{label}")
        
        # Build URL with markers
        markers_str = "|".join(markers_parts)
        
        params = {
            "key": self.tomtom_api_key,
            "center": f"{lat},{lon}",
            "zoom": 13,
            "width": width,
            "height": height,
            "format": "png",
            "markers": markers_str,
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(base_url, params=params, timeout=10.0)
                response.raise_for_status()
                
                # Check if response is actually an image
                content_type = response.headers.get("content-type", "")
                if "image" not in content_type:
                    raise ValueError(f"Expected image, got {content_type}")
                
                self.logger.info("map_image_generated", provider="tomtom", size=map_size)
                return response.content
                
        except Exception as e:
            self.logger.warning("tomtom_maps_failed", error=str(e))
            # Try without markers if markers failed
            if "markers" in str(e) or "400" in str(e):
                try:
                    params_no_markers = {
                        "key": self.tomtom_api_key,
                        "center": f"{lat},{lon}",
                        "zoom": 13,
                        "width": width,
                        "height": height,
                        "format": "png",
                    }
                    async with httpx.AsyncClient() as client:
                        response = await client.get(base_url, params=params_no_markers, timeout=10.0)
                        response.raise_for_status()
                        self.logger.info("map_image_generated", provider="tomtom_no_markers", size=map_size)
                        return response.content
                except Exception as e2:
                    self.logger.warning("tomtom_maps_failed_no_markers", error=str(e2))
            
            return await self._generate_simple_map(lat, lon, evacuation_routes, shelters, map_size)
    
    async def _generate_simple_map(
        self,
        lat: float,
        lon: float,
        evacuation_routes: Optional[List[Dict]],
        shelters: Optional[List[Dict]],
        map_size: str,
    ) -> bytes:
        """Generate simple map image using PIL (fallback)."""
        width, height = map_size.split("x")
        width, height = int(width), int(height)
        
        # Create image with light gray background
        img = Image.new("RGB", (width, height), color="#f0f0f0")
        draw = ImageDraw.Draw(img)
        
        # Draw grid lines
        for i in range(0, width, 50):
            draw.line([(i, 0), (i, height)], fill="#e0e0e0", width=1)
        for i in range(0, height, 50):
            draw.line([(0, i), (width, i)], fill="#e0e0e0", width=1)
        
        # Center point (disaster location)
        center_x, center_y = width // 2, height // 2
        
        # Draw evacuation routes (blue lines)
        if evacuation_routes:
            for route in evacuation_routes[:3]:
                waypoints = route.get("waypoints", [])
                if len(waypoints) >= 2:
                    points = []
                    for wp in waypoints:
                        # Simple projection (for demo)
                        x = center_x + int((wp.get("lon", lon) - lon) * 10000)
                        y = center_y + int((wp.get("lat", lat) - lat) * 10000)
                        points.append((x, y))
                    
                    if len(points) >= 2:
                        draw.line(points, fill="#0066ff", width=4)
        
        # Draw disaster location marker (red circle)
        draw.ellipse(
            [center_x - 10, center_y - 10, center_x + 10, center_y + 10],
            fill="#ff0000",
            outline="#ffffff",
            width=2,
        )
        draw.text((center_x + 15, center_y - 8), "A", fill="#000000")
        
        # Draw shelter markers (green circles)
        if shelters:
            for i, shelter in enumerate(shelters[:5]):
                s_lat = shelter.get("latitude", lat)
                s_lon = shelter.get("longitude", lon)
                x = center_x + int((s_lon - lon) * 10000)
                y = center_y + int((s_lat - lat) * 10000)
                
                draw.ellipse(
                    [x - 8, y - 8, x + 8, y + 8],
                    fill="#00ff00",
                    outline="#ffffff",
                    width=2,
                )
                label = chr(66 + i) if i < 25 else str(i + 1)
                draw.text((x + 12, y - 6), label, fill="#000000")
        
        # Add legend
        legend_y = height - 80
        draw.rectangle([10, legend_y, width - 10, height - 10], fill="#ffffff", outline="#cccccc")
        draw.text((20, legend_y + 10), "A: Alert Location", fill="#000000")
        draw.text((20, legend_y + 30), "B-E: Safe Shelters", fill="#000000")
        draw.text((20, legend_y + 50), "Blue Lines: Evacuation Routes", fill="#0066ff")
        
        # Convert to bytes
        img_bytes = BytesIO()
        img.save(img_bytes, format="PNG")
        img_bytes.seek(0)
        
        self.logger.info("simple_map_generated", size=map_size)
        return img_bytes.read()
    
    def image_to_base64(self, image_bytes: bytes) -> str:
        """Convert image bytes to base64 string."""
        return base64.b64encode(image_bytes).decode("utf-8")
    
    async def generate_and_encode_map(
        self,
        location: Dict[str, Any],
        evacuation_routes: Optional[List[Dict[str, Any]]] = None,
        shelters: Optional[List[Dict[str, Any]]] = None,
    ) -> str:
        """
        Generate map image and return as base64 string.
        
        Returns:
            Base64 encoded image string
        """
        image_bytes = await self.generate_evacuation_map(
            location, evacuation_routes, shelters
        )
        return self.image_to_base64(image_bytes)

