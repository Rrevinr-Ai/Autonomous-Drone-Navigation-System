"""
Environmental Monitor
Weather and wind adaptation, terrain mapping, low-light operation
"""

import logging
from typing import Dict, Optional
from core.data_types import Position

logger = logging.getLogger(__name__)


class EnvironmentalMonitor:
    """Environmental monitoring system"""
    
    def __init__(self, config: dict):
        """
        Initialize environmental monitor
        
        Args:
            config: Environmental monitoring configuration
        """
        self.config = config
        
        # Initialize sub-modules
        from environmental.weather_monitor import WeatherMonitor
        from environmental.terrain_mapper import TerrainMapper
        from environmental.low_light_handler import LowLightHandler
        
        self.weather_monitor = WeatherMonitor(config.get('weather', {}))
        self.terrain_mapper = TerrainMapper(config.get('terrain', {}))
        self.low_light_handler = LowLightHandler(config.get('low_light', {}))
    
    def start(self):
        """Start environmental monitoring"""
        self.weather_monitor.start()
        self.terrain_mapper.start()
        self.low_light_handler.start()
        logger.info("Environmental Monitor started")
    
    def get_weather_conditions(self) -> Dict:
        """
        Get current weather conditions
        
        Returns:
            Dictionary with weather data
        """
        return self.weather_monitor.get_conditions()
    
    def get_terrain_height(self, position: Position) -> Optional[float]:
        """
        Get terrain height at position
        
        Args:
            position: Position to check
            
        Returns:
            Terrain height or None
        """
        return self.terrain_mapper.get_height(position)
    
    def is_low_light(self) -> bool:
        """
        Check if low-light conditions
        
        Returns:
            True if low-light conditions detected
        """
        return self.low_light_handler.is_low_light()
    
    def update(self):
        """Update environmental monitoring"""
        self.weather_monitor.update()
        self.terrain_mapper.update()
        self.low_light_handler.update()
    
    def shutdown(self):
        """Shutdown environmental monitoring"""
        self.weather_monitor.shutdown()
        self.terrain_mapper.shutdown()
        self.low_light_handler.shutdown()
        logger.info("Environmental Monitor shut down")

