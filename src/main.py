"""
Main entry point for the Autonomous Drone Navigation System
Runs both the navigation system and GUI together
"""

import sys
import logging
import cv2
import threading
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.core.system_manager import SystemManager
from config.config_loader import load as load_config

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


class VideoDisplay:
    """Simple video display using OpenCV with bounding box detection"""
    
    def __init__(self, camera_id=0, obstacle_detector=None):
        self.camera_id = camera_id
        self.camera = None
        self.running = False
        self.window_name = "Drone Navigation System - Camera Feed"
        self.obstacle_detector = obstacle_detector
        self.detection_enabled = obstacle_detector is not None
    
    def start(self):
        """Start video display"""
        try:
            import platform
            if platform.system() == 'Windows':
                self.camera = cv2.VideoCapture(self.camera_id, cv2.CAP_DSHOW)
            else:
                self.camera = cv2.VideoCapture(self.camera_id)
            
            if not self.camera.isOpened():
                self.camera = cv2.VideoCapture(self.camera_id)
            
            if self.camera.isOpened():
                self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                self.camera.set(cv2.CAP_PROP_FPS, 30)
                self.running = True
                cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
                logger.info("Video display started - Press 'q' to close video window")
                if self.detection_enabled:
                    logger.info("Object detection with bounding boxes enabled")
                return True
            else:
                logger.warning("Camera not available for video display")
                return False
        except Exception as e:
            logger.warning(f"Failed to start video display: {e}")
            return False
    
    def _draw_bounding_boxes(self, frame, detections):
        """Draw bounding boxes on frame"""
        if not detections:
            return frame
        
        for detection in detections:
            if 'bbox' in detection:
                bbox = detection['bbox']
                x1, y1, x2, y2 = map(int, bbox)
                
                # Draw bounding box
                color = (0, 255, 0)  # Green for obstacles
                thickness = 2
                cv2.rectangle(frame, (x1, y1), (x2, y2), color, thickness)
                
                # Draw label with confidence
                label = detection.get('class_name', 'Object')
                confidence = detection.get('confidence', 0.0)
                label_text = f"{label}: {confidence:.2f}"
                
                # Background for text
                (text_width, text_height), baseline = cv2.getTextSize(
                    label_text, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1
                )
                cv2.rectangle(
                    frame, 
                    (x1, y1 - text_height - 10), 
                    (x1 + text_width, y1), 
                    color, 
                    -1
                )
                
                # Text
                cv2.putText(
                    frame, 
                    label_text, 
                    (x1, y1 - 5), 
                    cv2.FONT_HERSHEY_SIMPLEX, 
                    0.5, 
                    (0, 0, 0), 
                    1
                )
        
        return frame
    
    def update(self, obstacle_detector=None):
        """Update video display with bounding boxes"""
        if not self.running or not self.camera:
            return
        
        # Use provided detector or instance detector
        detector = obstacle_detector or self.obstacle_detector
        
        try:
            ret, frame = self.camera.read()
            if ret and frame is not None:
                # Run object detection if enabled
                detections = []
                if detector and hasattr(detector, 'detect_obstacles'):
                    try:
                        obstacles = detector.detect_obstacles()
                        # Convert obstacles to detection format
                        for obstacle in obstacles:
                            # This is a placeholder - actual conversion depends on obstacle format
                            pass
                    except:
                        pass
                
                # Try to get detections from vision detector if available
                if detector and hasattr(detector, 'vision_detector'):
                    vision = detector.vision_detector
                    if vision and hasattr(vision, 'detect_raw'):
                        try:
                            detections = vision.detect_raw(frame)
                        except Exception as e:
                            logger.debug(f"Detection error: {e}")
                            detections = []
                    elif vision and vision.model:
                        try:
                            detections = vision.model.detect(frame)
                        except:
                            detections = []
                
                # Draw bounding boxes
                if detections:
                    frame = self._draw_bounding_boxes(frame, detections)
                
                # Add text overlay
                cv2.putText(frame, "Drone Navigation System - Live Feed", 
                           (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                
                detection_status = f"Objects Detected: {len(detections)}" if detections else "Detection: Active"
                cv2.putText(frame, detection_status, 
                           (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
                
                cv2.putText(frame, "Press 'q' to close video window", 
                           (10, frame.shape[0] - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                
                cv2.imshow(self.window_name, frame)
                
                # Check for 'q' key to close
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    self.stop()
        except Exception as e:
            logger.warning(f"Error updating video display: {e}")
    
    def stop(self):
        """Stop video display"""
        self.running = False
        if self.camera:
            self.camera.release()
        cv2.destroyAllWindows()
        logger.info("Video display stopped")


def run_gui_thread(config, system_manager):
    """Run GUI in a separate thread"""
    try:
        from PyQt6.QtWidgets import QApplication
        from src.gui.main_window import MainWindow
        
        app = QApplication(sys.argv)
        
        # Create GUI window with reference to system manager
        window = MainWindow(system_manager=system_manager)
        window.show()
        
        logger.info("GUI started successfully")
        app.exec()
    except ImportError:
        logger.warning("PyQt6 not installed. GUI will not be available.")
        logger.info("Install with: pip install PyQt6")
    except Exception as e:
        logger.error(f"Failed to start GUI: {e}", exc_info=True)


def main():
    """Main function to initialize and run the navigation system with GUI"""
    try:
        # Load configuration
        config = load_config()
        
        # Initialize system manager first
        system_manager = SystemManager(config)
        
        # Start the system (skip vision camera since GUI will handle it)
        system_manager.start(skip_vision_camera=True)
        
        logger.info("Autonomous Drone Navigation System started successfully")
        
        # Start GUI in a separate thread
        gui_thread = None
        gui_enabled = False
        try:
            gui_thread = threading.Thread(
                target=run_gui_thread,
                args=(config, system_manager),
                daemon=True
            )
            gui_thread.start()
            logger.info("GUI thread started")
            gui_enabled = True
            # Give GUI a moment to initialize
            import time
            time.sleep(1)
        except Exception as e:
            logger.warning(f"Could not start GUI: {e}")
            logger.info("System will continue without GUI")
        
        # Initialize video display with obstacle detector reference (OpenCV window)
        # Only start OpenCV window if GUI is not available (to avoid camera conflicts)
        video_display = None
        video_display_enabled = False
        obstacle_detector = system_manager.subsystems.get('obstacle_detector')
        
        if not gui_enabled:
            # Only use OpenCV window if GUI is not running
            video_display = VideoDisplay(
                camera_id=config.get('obstacle_detection', {}).get('vision', {}).get('camera_id', 0),
                obstacle_detector=obstacle_detector
            )
            video_display_enabled = video_display.start()
            
            if video_display_enabled:
                logger.info("OpenCV video window opened - Press 'q' in video window to close it")
        else:
            logger.info("GUI is handling camera feed - OpenCV window disabled to avoid camera conflicts")
        
        # Keep running until interrupted
        try:
            while system_manager.is_running:
                # Update subsystems
                system_manager._update_subsystems()
                
                # Update video display with bounding boxes (OpenCV window)
                if video_display_enabled:
                    video_display.update(obstacle_detector)
                
                # Small delay
                import time
                time.sleep(0.033)  # ~30 FPS
                
        except KeyboardInterrupt:
            logger.info("Shutting down system...")
            if video_display_enabled:
                video_display.stop()
            system_manager.shutdown()
            logger.info("System shutdown complete")
            
    except Exception as e:
        logger.error(f"Failed to start system: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()

