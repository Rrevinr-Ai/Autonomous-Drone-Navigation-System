"""
Obstacle Detection System
Uses LiDAR, ultrasonic sensors, and computer vision
"""

import logging
import numpy as np
from typing import List, Optional
from core.data_types import Obstacle, Position

logger = logging.getLogger(__name__)


class ObstacleDetector:
    """Main obstacle detection system"""
    
    def __init__(self, config: dict):
        """
        Initialize obstacle detector
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.enabled_sensors = config.get('enabled_sensors', ['lidar', 'ultrasonic', 'vision'])
        self.detection_range = config.get('detection_range', 50.0)  # meters
        self.min_safe_distance = config.get('min_safe_distance', 2.0)  # meters
        
        # Initialize sensor modules
        self.lidar = None
        self.ultrasonic = None
        self.vision_detector = None
        
        if 'lidar' in self.enabled_sensors:
            from obstacle_detection.lidar_sensor import LidarSensor
            self.lidar = LidarSensor(config.get('lidar', {}))
        
        if 'ultrasonic' in self.enabled_sensors:
            from obstacle_detection.ultrasonic_sensor import UltrasonicSensor
            self.ultrasonic = UltrasonicSensor(config.get('ultrasonic', {}))
        
        if 'vision' in self.enabled_sensors:
            from obstacle_detection.vision_detector import VisionDetector
            self.vision_detector = VisionDetector(config.get('vision', {}))
        
        logger.info("Obstacle Detector initialized")
    
    def start(self, skip_vision_camera=False):
        """
        Start obstacle detection
        
        Args:
            skip_vision_camera: If True, skip camera initialization for vision detector (for GUI mode)
        """
        if self.lidar:
            self.lidar.start()
        if self.ultrasonic:
            self.ultrasonic.start()
        if self.vision_detector:
            self.vision_detector.start(skip_camera=skip_vision_camera)
        logger.info("Obstacle Detector started")
    
    def detect_obstacles(self) -> List[Obstacle]:
        """
        Detect obstacles using all available sensors
        
        Returns:
            List of detected obstacles
        """
        obstacles = []
        
        # Collect detections from all sensors
        if self.lidar:
            lidar_obstacles = self.lidar.scan()
            obstacles.extend(lidar_obstacles)
        
        if self.ultrasonic:
            ultrasonic_obstacles = self.ultrasonic.scan()
            obstacles.extend(ultrasonic_obstacles)
        
        if self.vision_detector:
            vision_obstacles = self.vision_detector.detect()
            obstacles.extend(vision_obstacles)
        
        # Merge and filter obstacles
        merged_obstacles = self._merge_obstacles(obstacles)
        
        return merged_obstacles
    
    def _merge_obstacles(self, obstacles: List[Obstacle]) -> List[Obstacle]:
        """Merge overlapping obstacles from different sensors"""
        # TODO: Implement obstacle merging logic
        return obstacles
    
    def is_path_clear(self, start: Position, end: Position) -> bool:
        """
        Check if path between two points is clear
        
        Args:
            start: Start position
            end: End position
            
        Returns:
            True if path is clear, False otherwise
        """
        obstacles = self.detect_obstacles()
        # TODO: Implement path clearance check
        return True
    
    def update(self):
        """Update obstacle detection"""
        # Continuous monitoring
        pass
    
    def shutdown(self):
        """Shutdown obstacle detection"""
        if self.lidar:
            self.lidar.shutdown()
        if self.ultrasonic:
            self.ultrasonic.shutdown()
        if self.vision_detector:
            self.vision_detector.shutdown()

