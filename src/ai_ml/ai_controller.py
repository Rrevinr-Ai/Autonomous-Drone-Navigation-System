"""
AI Controller
Learning-based flight adjustments, object tracking, predictive modeling
"""

import logging
from typing import Optional, Dict
from core.data_types import Position

logger = logging.getLogger(__name__)


class AIController:
    """AI and ML controller"""
    
    def __init__(self, config: dict):
        """
        Initialize AI controller
        
        Args:
            config: AI/ML configuration
        """
        self.config = config
        
        # Initialize sub-modules
        from ai_ml.learning_controller import LearningController
        from ai_ml.object_tracker import ObjectTracker
        from ai_ml.predictive_model import PredictiveModel
        
        self.learning_controller = LearningController(config.get('learning', {}))
        self.object_tracker = ObjectTracker(config.get('object_tracking', {}))
        self.predictive_model = PredictiveModel(config.get('predictive', {}))
    
    def start(self):
        """Start AI controller"""
        self.learning_controller.start()
        self.object_tracker.start()
        self.predictive_model.start()
        logger.info("AI Controller started")
    
    def track_object(self, object_id: str) -> Optional[Position]:
        """
        Track specific object
        
        Args:
            object_id: Object identifier
            
        Returns:
            Object position or None
        """
        return self.object_tracker.track(object_id)
    
    def predict_battery_life(self, current_usage: float) -> float:
        """
        Predict remaining battery life
        
        Args:
            current_usage: Current battery usage rate
            
        Returns:
            Predicted remaining time in seconds
        """
        return self.predictive_model.predict_battery_life(current_usage)
    
    def optimize_flight_parameters(self) -> Dict:
        """
        Optimize flight parameters using learning
        
        Returns:
            Dictionary with optimized parameters
        """
        return self.learning_controller.get_optimized_parameters()
    
    def update(self):
        """Update AI controller"""
        self.learning_controller.update()
        self.object_tracker.update()
        self.predictive_model.update()
    
    def shutdown(self):
        """Shutdown AI controller"""
        self.learning_controller.shutdown()
        self.object_tracker.shutdown()
        self.predictive_model.shutdown()
        logger.info("AI Controller shut down")

