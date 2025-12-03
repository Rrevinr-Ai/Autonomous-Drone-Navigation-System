"""
Test script to run object detection on a single image
Usage: python test_image_detection.py <image_path>
"""

import sys
import cv2
import logging
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "src"))

from config.config_loader import load as load_config
from obstacle_detection.vision_detector import VisionDetector

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def test_image_detection(image_path: str):
    """Test object detection on an image"""
    # Load configuration
    config = load_config()
    vision_config = config.get('obstacle_detection', {}).get('vision', {})
    
    # Initialize vision detector (skip camera)
    detector = VisionDetector(vision_config)
    detector.start(skip_camera=True)
    
    if not detector.is_initialized or not detector.model or not detector.model.model:
        logger.error("Vision detector not initialized or model not loaded")
        logger.info("Make sure ultralytics is installed: pip install ultralytics")
        return
    
    # Load image
    logger.info(f"Loading image: {image_path}")
    image = cv2.imread(image_path)
    
    if image is None:
        logger.error(f"Failed to load image: {image_path}")
        return
    
    logger.info(f"Image loaded: {image.shape}")
    
    # Run detection
    logger.info("Running object detection...")
    detections = detector.detect_raw(image)
    
    logger.info(f"Found {len(detections)} objects")
    
    # Draw bounding boxes
    for i, det in enumerate(detections):
        bbox = det.get('bbox', [])
        class_name = det.get('class_name', 'Object')
        confidence = det.get('confidence', 0.0)
        logger.info(f"  {i+1}. {class_name}: {confidence:.2f} at {bbox}")
        
        if len(bbox) == 4:
            x1, y1, x2, y2 = map(int, bbox)
            # Draw bounding box
            cv2.rectangle(image, (x1, y1), (x2, y2), (0, 255, 0), 2)
            # Draw label
            label = f"{class_name}: {confidence:.2f}"
            cv2.putText(image, label, (x1, y1 - 10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
    
    # Save output image
    output_path = image_path.replace('.', '_detected.')
    cv2.imwrite(output_path, image)
    logger.info(f"Output saved to: {output_path}")
    
    # Display image
    cv2.imshow("Object Detection Test", image)
    logger.info("Press any key to close...")
    cv2.waitKey(0)
    cv2.destroyAllWindows()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python test_image_detection.py <image_path>")
        print("Example: python test_image_detection.py test_image.jpg")
        sys.exit(1)
    
    image_path = sys.argv[1]
    test_image_detection(image_path)

