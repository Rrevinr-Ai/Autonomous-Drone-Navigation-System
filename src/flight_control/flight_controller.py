"""
Flight Controller
Handles autonomous takeoff, landing, and flight control
"""

import logging
from typing import Optional
from core.data_types import Position, Waypoint, FlightMode

logger = logging.getLogger(__name__)


class FlightController:
    """Main flight controller"""
    
    def __init__(self, config: dict):
        """
        Initialize flight controller
        
        Args:
            config: Flight control configuration
        """
        self.config = config
        self.current_mode = FlightMode.MANUAL
        self.target_position = None
        self.current_position = None
        
        # Initialize sub-modules
        from flight_control.takeoff_landing import TakeoffLanding
        from flight_control.return_to_home import ReturnToHome
        
        self.takeoff_landing = TakeoffLanding(config.get('takeoff_landing', {}))
        self.return_to_home = ReturnToHome(config.get('return_to_home', {}))
    
    def start(self):
        """Start flight controller"""
        self.takeoff_landing.start()
        self.return_to_home.start()
        logger.info("Flight Controller started")
    
    def takeoff(self, target_altitude: float = 10.0) -> bool:
        """
        Execute autonomous takeoff
        
        Args:
            target_altitude: Target altitude in meters
            
        Returns:
            True if takeoff successful
        """
        self.current_mode = FlightMode.MANUAL
        return self.takeoff_landing.execute_takeoff(target_altitude)
    
    def land(self, landing_position: Optional[Position] = None) -> bool:
        """
        Execute autonomous landing
        
        Args:
            landing_position: Optional specific landing position
            
        Returns:
            True if landing successful
        """
        self.current_mode = FlightMode.LANDING
        return self.takeoff_landing.execute_landing(landing_position)
    
    def execute_return_to_home(self) -> bool:
        """
        Execute return-to-home
        
        Returns:
            True if RTH initiated
        """
        self.current_mode = FlightMode.RETURN_TO_HOME
        return self.return_to_home.execute()
    
    def set_target_position(self, position: Position):
        """
        Set target position for navigation
        
        Args:
            position: Target position
        """
        self.target_position = position
    
    def update(self):
        """Update flight controller"""
        # Continuous control loop
        pass
    
    def shutdown(self):
        """Shutdown flight controller"""
        self.takeoff_landing.shutdown()
        self.return_to_home.shutdown()
        logger.info("Flight Controller shut down")

