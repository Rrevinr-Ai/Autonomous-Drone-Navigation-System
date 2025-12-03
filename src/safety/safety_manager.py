"""
Safety Manager
Fail-safe mechanisms, collision recovery, redundant systems
"""

import logging
from typing import Dict, List
from core.data_types import Position, FlightMode

logger = logging.getLogger(__name__)


class SafetyManager:
    """Safety and redundancy management system"""
    
    def __init__(self, config: dict):
        """
        Initialize safety manager
        
        Args:
            config: Safety configuration
        """
        self.config = config
        
        # Initialize sub-modules
        from safety.failsafe import FailSafe
        from safety.collision_recovery import CollisionRecovery
        from safety.redundancy_manager import RedundancyManager
        
        self.failsafe = FailSafe(config.get('failsafe', {}))
        self.collision_recovery = CollisionRecovery(config.get('collision_recovery', {}))
        self.redundancy_manager = RedundancyManager(config.get('redundancy', {}))
    
    def start(self):
        """Start safety manager"""
        self.failsafe.start()
        self.collision_recovery.start()
        self.redundancy_manager.start()
        logger.info("Safety Manager started")
    
    def check_safety_conditions(self) -> bool:
        """
        Check all safety conditions
        
        Returns:
            True if all conditions safe, False if emergency
        """
        return self.failsafe.check_conditions()
    
    def handle_emergency(self, emergency_type: str):
        """
        Handle emergency situation
        
        Args:
            emergency_type: Type of emergency
        """
        logger.warning(f"Emergency detected: {emergency_type}")
        self.failsafe.trigger(emergency_type)
    
    def update(self):
        """Update safety manager"""
        if not self.check_safety_conditions():
            self.handle_emergency("safety_check_failed")
        
        self.failsafe.update()
        self.collision_recovery.update()
        self.redundancy_manager.update()
    
    def shutdown(self):
        """Shutdown safety manager"""
        self.failsafe.shutdown()
        self.collision_recovery.shutdown()
        self.redundancy_manager.shutdown()
        logger.info("Safety Manager shut down")

