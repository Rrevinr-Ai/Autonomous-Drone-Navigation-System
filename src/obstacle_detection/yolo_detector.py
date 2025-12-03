"""
YOLO-based Object Detector
"""

import logging
import os
from pathlib import Path
from typing import List, Tuple
import numpy as np

logger = logging.getLogger(__name__)


class YOLODetector:
    """YOLO object detector wrapper"""
    
    def __init__(self, model_path: str = None, confidence_threshold: float = 0.5):
        """
        Initialize YOLO detector
        
        Args:
            model_path: Path to YOLO model weights (relative or absolute)
            confidence_threshold: Minimum confidence for detections
        """
        self.model_path = self._resolve_model_path(model_path)
        self.confidence_threshold = confidence_threshold
        self.model = None
        self._load_model()
    
    def _resolve_model_path(self, model_path: str) -> str:
        """
        Resolve model path to absolute path
        
        Args:
            model_path: Relative or absolute path
            
        Returns:
            Absolute path to model
        """
        if model_path is None:
            return None
        
        # If already absolute, return as is
        if os.path.isabs(model_path):
            return model_path
        
        # Resolve relative to project root
        project_root = Path(__file__).parent.parent.parent
        resolved_path = project_root / model_path
        
        if resolved_path.exists():
            return str(resolved_path)
        
        # If not found, return original path (might be downloaded by ultralytics)
        return model_path
    
    def _load_model(self):
        """Load YOLO model"""
        try:
            # Using ultralytics YOLO
            from ultralytics import YOLO
            if self.model_path:
                logger.info(f"Loading YOLO model from: {self.model_path}")
                self.model = YOLO(self.model_path)
            else:
                # Use default YOLOv8 model
                logger.info("Loading default YOLOv8 model")
                self.model = YOLO('yolov8n.pt')
            logger.info("YOLO model loaded successfully")
        except ImportError:
            logger.error("ultralytics package not installed. Install with: pip install ultralytics")
            self.model = None
        except Exception as e:
            logger.error(f"Failed to load YOLO model: {e}")
            self.model = None
    
    def detect(self, image: np.ndarray) -> List[dict]:
        """
        Detect objects in image
        
        Args:
            image: Input image (BGR format)
            
        Returns:
            List of detections with bounding boxes and confidence
        """
        if self.model is None:
            return []
        
        try:
            results = self.model(image, conf=self.confidence_threshold)
            detections = []
            
            for result in results:
                boxes = result.boxes
                for box in boxes:
                    detection = {
                        'bbox': box.xyxy[0].cpu().numpy(),  # [x1, y1, x2, y2]
                        'confidence': float(box.conf[0]),
                        'class_id': int(box.cls[0]),
                        'class_name': self.model.names[int(box.cls[0])]
                    }
                    detections.append(detection)
            
            return detections
        except Exception as e:
            logger.error(f"Detection error: {e}")
            return []

