"""
Ground Control Station Interface
"""

import logging
from typing import Dict, List
from core.data_types import Waypoint

logger = logging.getLogger(__name__)


class GroundControl:
    """Ground control station interface"""
    
    def __init__(self, config: dict):
        """
        Initialize ground control
        
        Args:
            config: Ground control configuration
        """
        self.config = config
        self.connection_type = config.get('connection_type', 'mavlink')  # 'mavlink', 'custom'
    
    def start(self):
        """Start ground control interface"""
        logger.info("Ground Control interface started")
    
    def send_waypoints(self, waypoints: List[Waypoint]):
        """
        Send waypoints to drone
        
        Args:
            waypoints: List of waypoints
        """
        # TODO: Implement waypoint transmission
        pass
    
    def receive_telemetry(self) -> Dict:
        """
        Receive telemetry from drone
        
        Returns:
            Telemetry data
        """
        # TODO: Implement telemetry reception
        return {}
    
    def shutdown(self):
        """Shutdown ground control"""
        logger.info("Ground Control interface shut down")

