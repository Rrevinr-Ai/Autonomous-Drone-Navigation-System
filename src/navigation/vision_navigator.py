"""
Vision-Based Navigation System
Uses cameras and computer vision for localization and mapping
Operates in GPS-denied environments using visual odometry
"""

import logging
import numpy as np
from typing import Optional, Dict, List
from core.data_types import Position, Orientation

logger = logging.getLogger(__name__)


class VisionNavigator:
    """Vision-based navigation system"""
    
    def __init__(self, config: dict):
        """
        Initialize vision navigator
        
        Args:
            config: Vision navigation configuration
        """
        self.config = config
        self.camera_id = config.get('camera_id', 0)
        self.use_stereo = config.get('use_stereo', False)
        self.visual_odometry_enabled = config.get('visual_odometry_enabled', True)
        self.slam_enabled = config.get('slam_enabled', True)
        
        # Visual Odometry
        self.visual_odometry = None
        if self.visual_odometry_enabled:
            from navigation.visual_odometry import VisualOdometry
            self.visual_odometry = VisualOdometry(config.get('visual_odometry', {}))
        
        # SLAM
        self.slam = None
        if self.slam_enabled:
            from navigation.slam import SLAM
            self.slam = SLAM(config.get('slam', {}))
        
        # Object Recognition
        self.object_recognizer = None
        if config.get('object_recognition_enabled', True):
            from navigation.object_recognizer import ObjectRecognizer
            self.object_recognizer = ObjectRecognizer(config.get('object_recognition', {}))
        
        self.camera = None
        self.is_initialized = False
    
    def start(self, skip_camera=False):
        """Start vision navigation"""
        if not skip_camera:
            import cv2
            import platform
            if platform.system() == 'Windows':
                self.camera = cv2.VideoCapture(self.camera_id, cv2.CAP_DSHOW)
            elif hasattr(cv2, 'CAP_V4L2'):
                self.camera = cv2.VideoCapture(self.camera_id, cv2.CAP_V4L2)
            else:
                self.camera = cv2.VideoCapture(self.camera_id)
            if not self.camera.isOpened():
                logger.error(f"Failed to open camera {self.camera_id}")
                return
        else:
            logger.info("Camera initialization skipped - GUI will provide frames")
        
        if self.visual_odometry:
            self.visual_odometry.start()
        
        if self.slam:
            self.slam.start()
        
        if self.object_recognizer:
            self.object_recognizer.start()
        
        self.is_initialized = True
        logger.info("Vision Navigator started")
    
    def get_position(self) -> Optional[Position]:
        """
        Get current position from visual odometry/SLAM
        
        Returns:
            Current position estimate
        """
        if not self.is_initialized:
            return None
        
        # Get position from visual odometry or SLAM
        if self.slam:
            return self.slam.get_position()
        elif self.visual_odometry:
            return self.visual_odometry.get_position()
        
        return None
    
    def get_orientation(self) -> Optional[Orientation]:
        """Get current orientation"""
        if self.visual_odometry:
            return self.visual_odometry.get_orientation()
        return None
    
    def recognize_landmarks(self) -> List[Dict]:
        """
        Recognize landmarks or targets
        
        Returns:
            List of recognized landmarks
        """
        if not self.object_recognizer:
            return []
        
        ret, frame = self.camera.read()
        if not ret:
            return []
        
        return self.object_recognizer.recognize(frame)
    
    def update(self):
        """Update vision navigation"""
        if not self.is_initialized or not self.camera:
            return
        
        ret, frame = self.camera.read()
        if not ret:
            return
        
        # Update visual odometry
        if self.visual_odometry:
            self.visual_odometry.process_frame(frame)
        
        # Update SLAM
        if self.slam:
            self.slam.process_frame(frame)
    
    def shutdown(self):
        """Shutdown vision navigator"""
        if self.camera:
            self.camera.release()
        
        if self.visual_odometry:
            self.visual_odometry.shutdown()
        
        if self.slam:
            self.slam.shutdown()
        
        if self.object_recognizer:
            self.object_recognizer.shutdown()
        
        self.is_initialized = False
        logger.info("Vision Navigator shut down")

