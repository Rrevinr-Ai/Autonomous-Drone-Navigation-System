"""
Computer Vision-based Obstacle Detection
Uses CNN, YOLO for object detection
"""

import logging
import cv2
import numpy as np
from typing import List, Optional
from core.data_types import Obstacle, Position

logger = logging.getLogger(__name__)


class VisionDetector:
    """Computer vision-based obstacle detector"""
    
    def __init__(self, config: dict):
        """
        Initialize vision detector
        
        Args:
            config: Vision detector configuration
        """
        self.config = config
        self.model_type = config.get('model_type', 'yolo')  # 'yolo', 'cnn', etc.
        self.model_path = config.get('model_path', None)
        self.confidence_threshold = config.get('confidence_threshold', 0.5)
        self.camera_id = config.get('camera_id', 0)
        
        self.model = None
        self.camera = None
        self.is_initialized = False
        self.last_detection_count = 0  # Track last detection count for telemetry
    
    def start(self, skip_camera=False):
        """
        Start vision detector
        
        Args:
            skip_camera: If True, skip camera initialization (for GUI mode)
        """
        # Initialize camera only if not skipping (GUI will provide frames)
        if not skip_camera:
            import platform
            if platform.system() == 'Windows':
                self.camera = cv2.VideoCapture(self.camera_id, cv2.CAP_DSHOW)
            else:
                self.camera = cv2.VideoCapture(self.camera_id)
            
            if not self.camera.isOpened():
                logger.warning(f"Failed to open camera {self.camera_id} - will use provided frames")
                self.camera = None
        else:
            logger.info("Camera initialization skipped - will use provided frames")
            self.camera = None  # Explicitly set to None
        
        # Load model (always load model, even without camera)
        if self.model_type == 'yolo':
            from obstacle_detection.yolo_detector import YOLODetector
            self.model = YOLODetector(self.model_path, self.confidence_threshold)
        elif self.model_type == 'cnn':
            from obstacle_detection.cnn_detector import CNNDetector
            self.model = CNNDetector(self.model_path, self.confidence_threshold)
        
        # Initialize even if camera is skipped (model can still work with provided frames)
        self.is_initialized = True
        if self.model and self.model.model:
            logger.info("Vision detector started - Model loaded, ready for frame-based detection")
        else:
            logger.warning("Vision detector started but model not loaded")
    
    def detect(self, frame: np.ndarray = None) -> List[Obstacle]:
        """
        Detect obstacles using computer vision
        
        Args:
            frame: Optional frame to detect on (if None, captures from camera)
        
        Returns:
            List of detected obstacles
        """
        if not self.is_initialized:
            return []
        
        # Capture frame if not provided
        if frame is None:
            if not self.camera:
                return []
            ret, frame = self.camera.read()
            if not ret:
                return []
        
        # Run detection
        if self.model:
            detections = self.model.detect(frame)
            obstacles = self._convert_detections_to_obstacles(detections)
            return obstacles
        
        return []
    
    def detect_raw(self, frame: np.ndarray = None) -> List[dict]:
        """
        Get raw detections (with bounding boxes) for display
        
        Args:
            frame: Frame to detect on (required if camera is not available)
        
        Returns:
            List of detection dictionaries with bbox, confidence, class_name
        """
        if not self.is_initialized:
            return []
        
        # Frame must be provided if camera is not available
        if frame is None:
            if not self.camera:
                logger.debug("No frame provided and no camera available")
                return []
            ret, frame = self.camera.read()
            if not ret:
                return []
        
        if frame is None:
            return []
        
        # Run detection and return raw results
        if self.model and self.model.model:
            try:
                detections = self.model.detect(frame)
                # Ensure detections are in the correct format
                formatted_detections = []
                for det in detections:
                    if isinstance(det, dict):
                        # Ensure bbox is a list/tuple of 4 numbers
                        if 'bbox' in det:
                            bbox = det['bbox']
                            if isinstance(bbox, np.ndarray):
                                bbox = bbox.tolist()
                            elif not isinstance(bbox, (list, tuple)):
                                continue
                            if len(bbox) == 4:
                                formatted_detections.append({
                                    'bbox': bbox,
                                    'confidence': det.get('confidence', 0.0),
                                    'class_name': det.get('class_name', 'Object'),
                                    'class_id': det.get('class_id', 0)
                                })
                
                # Update detection count for telemetry
                self.last_detection_count = len(formatted_detections)
                return formatted_detections
            except Exception as e:
                logger.debug(f"Detection error in detect_raw: {e}")
                self.last_detection_count = 0
                return []
        
        self.last_detection_count = 0
        return []
    
    def _convert_detections_to_obstacles(self, detections) -> List[Obstacle]:
        """Convert vision detections to obstacle objects"""
        obstacles = []
        # TODO: Implement conversion logic
        return obstacles
    
    def shutdown(self):
        """Shutdown vision detector"""
        if self.camera:
            self.camera.release()
        self.is_initialized = False
        logger.info("Vision detector shut down")

