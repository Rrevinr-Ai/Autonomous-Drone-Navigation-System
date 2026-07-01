"""
Main GUI Window for Drone Navigation System
PyQt-based interface showing telemetry, camera feed, and system status
"""

import sys
import json
import logging
from typing import Dict, Any
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                              QHBoxLayout, QLabel, QPushButton, QTextEdit, 
                              QGroupBox, QGridLayout, QTabWidget, QTableWidget,
                              QTableWidgetItem, QProgressBar, QFileDialog)
from PyQt6.QtCore import QTimer, Qt, QThread, pyqtSignal
from PyQt6.QtGui import QImage, QPixmap
import cv2
import numpy as np
import websockets
import asyncio

logger = logging.getLogger(__name__)


class TelemetryReceiver(QThread):
    """Thread for receiving telemetry data via WebSocket"""
    telemetry_received = pyqtSignal(dict)
    
    def __init__(self, host='localhost', port=5000):
        super().__init__()
        self.host = host
        self.port = port
        self.running = False
        self.websocket = None
    
    def run(self):
        """Run WebSocket client"""
        self.running = True
        # Create new event loop for this thread
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(self._connect())
        except Exception as e:
            logger.error(f"WebSocket client error: {e}", exc_info=True)
        finally:
            loop.close()
    
    async def _connect(self):
        """Connect to WebSocket server"""
        uri = f"ws://{self.host}:{self.port}/ws/telemetry"
        max_retries = 10  # Increase retries
        retry_count = 0
        
        logger.info(f"Attempting to connect to WebSocket: {uri}")
        
        while self.running and retry_count < max_retries:
            try:
                async with websockets.connect(uri, ping_interval=None) as websocket:
                    self.websocket = websocket
                    retry_count = 0  # Reset on successful connection
                    logger.info("WebSocket connected to telemetry server")
                    
                    # Send initial ping to keep connection alive
                    await websocket.send("ping")
                    # Emit connection status
                    self.telemetry_received.emit({"type": "connection_status", "connected": True})
                    logger.info("WebSocket connected - telemetry will be received")
                    
                    while self.running:
                        try:
                            data = await asyncio.wait_for(websocket.recv(), timeout=1.0)
                            if data and data != "ping" and data != "pong":
                                try:
                                    # Parse JSON data
                                    if isinstance(data, str):
                                        telemetry = json.loads(data)
                                    else:
                                        telemetry = data
                                    # Emit signal to update GUI (must be done on main thread)
                                    self.telemetry_received.emit(telemetry)
                                    logger.debug(f"Telemetry received: keys={list(telemetry.keys()) if isinstance(telemetry, dict) else 'N/A'}")
                                except (json.JSONDecodeError, TypeError) as e:
                                    logger.warning(f"Failed to parse telemetry: {e}, data: {str(data)[:100] if isinstance(data, str) else type(data)}")
                                    pass
                        except asyncio.TimeoutError:
                            # Send keepalive
                            try:
                                await websocket.send("ping")
                            except:
                                break
                            continue
                        except websockets.exceptions.ConnectionClosed:
                            logger.info("WebSocket connection closed")
                            break
            except (ConnectionRefusedError, OSError) as e:
                retry_count += 1
                if retry_count < max_retries:
                    logger.warning(f"WebSocket connection failed (attempt {retry_count}/{max_retries}). Retrying in 5 seconds...")
                    logger.info("Make sure the main system is running: python src/main.py")
                    await asyncio.sleep(5)
                else:
                    logger.warning("WebSocket connection failed. GUI will continue without telemetry data.")
                    logger.info("To enable telemetry, start the main system: python src/main.py")
                    break
            except Exception as e:
                logger.debug(f"WebSocket error: {e}")
                await asyncio.sleep(2)
                if self.running and retry_count < max_retries:
                    retry_count += 1
                    await self._connect()
                break
    
    def stop(self):
        """Stop the receiver"""
        self.running = False


class MainWindow(QMainWindow):
    """Main application window"""
    
    def __init__(self, system_manager=None):
        super().__init__()
        self.setWindowTitle("Autonomous Drone Navigation System")
        self.setGeometry(100, 100, 1400, 900)
        self.system_manager = system_manager  # Reference to main system manager
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QHBoxLayout(central_widget)
        
        # Left panel - Camera feed
        left_panel = self._create_camera_panel()
        main_layout.addWidget(left_panel, 2)
        
        # Right panel - Tabs with telemetry and controls
        right_panel = self._create_control_panel()
        main_layout.addWidget(right_panel, 1)
        
        # Initialize update timer first (before camera initialization)
        self.update_timer = QTimer()
        
        # Camera capture (if available) - Initialize after timer
        self.camera = None
        self.camera_enabled = False
        self.test_image_mode = False  # Flag for testing with static image
        self.test_image = None  # Store test image
        self.obstacle_detector = None  # Will be set if we can get it
        self.vision_detector = None  # Reference to vision detector from system manager
        self._initialize_camera()
        
        # Telemetry receiver (optional - will work without main system)
        self.telemetry_receiver = TelemetryReceiver()
        self.telemetry_receiver.telemetry_received.connect(self.update_telemetry)
        self.telemetry_receiver.start()
        
        # Track telemetry connection status
        self.telemetry_connected = False
        
        # Try to connect to obstacle detector for bounding boxes
        self._try_connect_detector()
        
        logger.info("GUI initialized. Camera feed and controls are available.")
        logger.info("Note: Telemetry data requires main system to be running (python src/main.py)")
    
    def _create_camera_panel(self) -> QWidget:
        """Create camera feed panel"""
        panel = QGroupBox("Camera Feed")
        layout = QVBoxLayout()
        
        # Control buttons
        button_layout = QHBoxLayout()
        self.test_image_button = QPushButton("Test with Image")
        self.test_image_button.clicked.connect(self._load_test_image)
        button_layout.addWidget(self.test_image_button)
        button_layout.addStretch()
        layout.addLayout(button_layout)
        
        # Camera display
        self.camera_label = QLabel()
        self.camera_label.setMinimumSize(800, 600)
        self.camera_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.camera_label.setStyleSheet("background-color: #000000; color: white; border: 2px solid #333333;")
        self.camera_label.setScaledContents(False)  # Don't stretch, maintain aspect ratio
        layout.addWidget(self.camera_label)
        
        # Status label
        self.camera_status_label = QLabel("Status: Disconnected")
        layout.addWidget(self.camera_status_label)
        
        panel.setLayout(layout)
        return panel
    
    def _create_control_panel(self) -> QWidget:
        """Create control and telemetry panel"""
        panel = QWidget()
        layout = QVBoxLayout()
        
        # Tab widget
        tabs = QTabWidget()
        
        # Telemetry tab
        telemetry_tab = self._create_telemetry_tab()
        tabs.addTab(telemetry_tab, "Telemetry")
        
        # System Status tab
        status_tab = self._create_status_tab()
        tabs.addTab(status_tab, "System Status")
        
        # Controls tab
        controls_tab = self._create_controls_tab()
        tabs.addTab(controls_tab, "Controls")
        
        layout.addWidget(tabs)
        panel.setLayout(layout)
        return panel
    
    def _create_telemetry_tab(self) -> QWidget:
        """Create telemetry display tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Telemetry table
        self.telemetry_table = QTableWidget()
        self.telemetry_table.setColumnCount(2)
        self.telemetry_table.setHorizontalHeaderLabels(["Parameter", "Value"])
        self.telemetry_table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.telemetry_table)
        
        # Initialize with default values
        self._initialize_telemetry_table()
        
        widget.setLayout(layout)
        return widget
    
    def _initialize_telemetry_table(self):
        """Initialize telemetry table with default values"""
        telemetry_items = [
            ("Position X", "0.0 m"),
            ("Position Y", "0.0 m"),
            ("Position Z", "0.0 m"),
            ("Roll", "0.0°"),
            ("Pitch", "0.0°"),
            ("Yaw", "0.0°"),
            ("Velocity X", "0.0 m/s"),
            ("Velocity Y", "0.0 m/s"),
            ("Velocity Z", "0.0 m/s"),
            ("GPS Quality", "N/A"),
            ("Battery Level", "N/A"),
            ("Obstacles Detected", "0"),
            ("Current Mode", "Manual"),
        ]
        
        self.telemetry_table.setRowCount(len(telemetry_items))
        for i, (param, value) in enumerate(telemetry_items):
            self.telemetry_table.setItem(i, 0, QTableWidgetItem(param))
            self.telemetry_table.setItem(i, 1, QTableWidgetItem(value))
    
    def _create_status_tab(self) -> QWidget:
        """Create system status tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # System status table
        self.status_table = QTableWidget()
        self.status_table.setColumnCount(2)
        self.status_table.setHorizontalHeaderLabels(["Subsystem", "Status"])
        self.status_table.horizontalHeader().setStretchLastSection(True)
        
        subsystems = [
            "Obstacle Detection",
            "GPS Navigation",
            "Vision Navigation",
            "Path Planning",
            "Sensor Fusion",
            "Flight Control",
            "Environmental Monitor",
            "AI Controller",
            "Telemetry Server",
            "Safety Manager"
        ]
        
        self.status_table.setRowCount(len(subsystems))
        for i, subsystem in enumerate(subsystems):
            self.status_table.setItem(i, 0, QTableWidgetItem(subsystem))
            self.status_table.setItem(i, 1, QTableWidgetItem("Active"))
        
        layout.addWidget(self.status_table)
        
        # Battery progress bar
        battery_group = QGroupBox("Battery")
        battery_layout = QVBoxLayout()
        self.battery_progress = QProgressBar()
        self.battery_progress.setRange(0, 100)
        self.battery_progress.setValue(100)
        self.battery_progress.setFormat("%p%")
        battery_layout.addWidget(self.battery_progress)
        battery_group.setLayout(battery_layout)
        layout.addWidget(battery_group)
        
        widget.setLayout(layout)
        return widget
    
    def _create_controls_tab(self) -> QWidget:
        """Create controls tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Flight controls
        controls_group = QGroupBox("Flight Controls")
        controls_layout = QGridLayout()
        
        self.takeoff_btn = QPushButton("Takeoff")
        self.land_btn = QPushButton("Land")
        self.rth_btn = QPushButton("Return to Home")
        self.emergency_btn = QPushButton("Emergency Stop")
        self.emergency_btn.setStyleSheet("background-color: red; color: white;")
        
        controls_layout.addWidget(self.takeoff_btn, 0, 0)
        controls_layout.addWidget(self.land_btn, 0, 1)
        controls_layout.addWidget(self.rth_btn, 1, 0)
        controls_layout.addWidget(self.emergency_btn, 1, 1)
        
        controls_group.setLayout(controls_layout)
        layout.addWidget(controls_group)
        
        # Mission controls
        mission_group = QGroupBox("Mission")
        mission_layout = QVBoxLayout()
        
        self.start_mission_btn = QPushButton("Start Mission")
        self.pause_mission_btn = QPushButton("Pause Mission")
        self.stop_mission_btn = QPushButton("Stop Mission")
        
        mission_layout.addWidget(self.start_mission_btn)
        mission_layout.addWidget(self.pause_mission_btn)
        mission_layout.addWidget(self.stop_mission_btn)
        
        mission_group.setLayout(mission_layout)
        layout.addWidget(mission_group)
        
        # Log output
        log_group = QGroupBox("System Log")
        log_layout = QVBoxLayout()
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(200)
        log_layout.addWidget(self.log_text)
        log_group.setLayout(log_layout)
        layout.addWidget(log_group)
        
        layout.addStretch()
        widget.setLayout(layout)
        return widget
    
    def _initialize_camera(self):
        """Initialize camera if available"""
        try:
            import platform
            
            # Prefer configured camera id, then common fallbacks
            preferred_id = 0
            if self.system_manager and self.system_manager.config:
                vision_cfg = self.system_manager.config.get('obstacle_detection', {}).get('vision', {})
                preferred_id = vision_cfg.get('camera_id', 0)
            camera_indices = []
            for idx in (preferred_id, 0, 1):
                if idx not in camera_indices:
                    camera_indices.append(idx)
            
            if platform.system() == 'Windows':
                backends = [cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY]
            else:
                backends = [cv2.CAP_V4L2, cv2.CAP_ANY]
            
            camera_found = False
            
            for camera_id in camera_indices:
                for backend in backends:
                    try:
                        if backend == cv2.CAP_ANY:
                            self.camera = cv2.VideoCapture(camera_id)
                        else:
                            self.camera = cv2.VideoCapture(camera_id, backend)
                        
                        if self.camera.isOpened():
                            # Give camera a moment to initialize
                            import time
                            time.sleep(0.1)
                            
                            # Try to read a frame to verify camera works (try multiple times)
                            ret = False
                            frame = None
                            for attempt in range(3):
                                ret, frame = self.camera.read()
                                if ret and frame is not None:
                                    break
                                time.sleep(0.1)
                            
                            if ret and frame is not None:
                                # Set camera properties (after successful read)
                                try:
                                    self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                                    self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                                    self.camera.set(cv2.CAP_PROP_FPS, 30)
                                    self.camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                                except:
                                    pass  # Some properties might not be settable
                                
                                self.camera_enabled = True
                                camera_found = True
                                logger.info(f"Camera {camera_id} initialized successfully with backend {backend}")
                                # Start the update timer now that camera is confirmed working
                                self.update_timer.timeout.connect(self.update_display)
                                self.update_timer.start(33)  # ~30 FPS for smooth video
                                break
                            else:
                                if self.camera:
                                    self.camera.release()
                                self.camera = None
                    except Exception as e:
                        logger.debug(f"Failed to open camera {camera_id} with backend {backend}: {e}")
                        if self.camera:
                            self.camera.release()
                            self.camera = None
                        continue
                
                if camera_found:
                    break
            
            if not camera_found:
                self.camera = None
                logger.warning("No camera found. GUI will work without video feed.")
                self._show_camera_placeholder()
                
        except Exception as e:
            logger.error(f"Failed to initialize camera: {e}", exc_info=True)
            self.camera = None
            self._show_camera_placeholder()
        
        if not self.camera_enabled:
            self._show_camera_placeholder()
    
    def _try_connect_detector(self):
        """Try to connect to obstacle detector for bounding boxes"""
        # First try to get detector from system manager if available
        if self.system_manager:
            obstacle_detector = self.system_manager.subsystems.get('obstacle_detector')
            if obstacle_detector and hasattr(obstacle_detector, 'vision_detector'):
                vision = obstacle_detector.vision_detector
                if vision:
                    # Store reference to vision detector for direct access
                    self.vision_detector = vision
                    if vision.model and vision.model.model:
                        logger.info("YOLO detector connected from main system - Bounding boxes will be displayed")
                        return
                    elif vision.is_initialized:
                        logger.info("Vision detector connected but model not loaded - Install ultralytics")
                        return
                    else:
                        logger.info("Vision detector not initialized yet")
                        return
        
        # Otherwise, try to detect objects directly if YOLO is available
        try:
            import sys
            from pathlib import Path
            project_root = Path(__file__).parent.parent.parent
            if str(project_root) not in sys.path:
                sys.path.insert(0, str(project_root))
            
            from src.obstacle_detection.yolo_detector import YOLODetector
            from config.config_loader import load as load_config
            
            config = load_config()
            vision_config = config.get('obstacle_detection', {}).get('vision', {})
            if vision_config.get('model_type') == 'yolo':
                model_path = vision_config.get('model_path')
                confidence = vision_config.get('confidence_threshold', 0.5)
                self.obstacle_detector = YOLODetector(model_path, confidence)
                if self.obstacle_detector.model:
                    logger.info("YOLO detector loaded - Bounding boxes will be displayed")
                else:
                    logger.info("YOLO model not available - Install ultralytics for object detection")
                    logger.info("Run: pip install ultralytics")
        except ImportError as e:
            logger.info("YOLO not available - Install ultralytics for bounding box detection")
            logger.info("Run: pip install ultralytics")
        except Exception as e:
            logger.debug(f"Could not load detector: {e}")
    
    def _show_camera_placeholder(self):
        """Show placeholder when camera is not available"""
        # Create a simple placeholder image
        placeholder_text = "Camera Not Connected\n\nNo camera detected.\nThe system will continue to operate\nwithout video feed."
        self.camera_label.setText(placeholder_text)
        self.camera_label.setStyleSheet("""
            background-color: #2b2b2b;
            color: #ffffff;
            font-size: 16px;
            font-weight: bold;
            border: 2px solid #555555;
        """)
        self.camera_status_label.setText("Status: Camera Not Available")
        self.camera_status_label.setStyleSheet("color: orange;")
    
    def _draw_bounding_boxes(self, frame, detections):
        """Draw bounding boxes on frame"""
        if not detections:
            return frame
        
        for detection in detections:
            try:
                if 'bbox' in detection:
                    bbox = detection['bbox']
                    
                    # Handle different bbox formats
                    if isinstance(bbox, (list, tuple)) and len(bbox) == 4:
                        x1, y1, x2, y2 = map(int, bbox)
                    elif isinstance(bbox, np.ndarray):
                        if bbox.size == 4:
                            x1, y1, x2, y2 = map(int, bbox.flatten())
                        else:
                            continue
                    else:
                        continue
                    
                    # Ensure coordinates are within frame bounds
                    h, w = frame.shape[:2]
                    x1 = max(0, min(x1, w))
                    y1 = max(0, min(y1, h))
                    x2 = max(0, min(x2, w))
                    y2 = max(0, min(y2, h))
                    
                    if x2 <= x1 or y2 <= y1:
                        continue  # Skip invalid boxes
                    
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
                    
                    # Ensure text doesn't go outside frame
                    text_y = max(text_height + 5, y1)
                    text_x = x1
                    
                    cv2.rectangle(
                        frame, 
                        (text_x, text_y - text_height - 5), 
                        (text_x + text_width, text_y), 
                        color, 
                        -1
                    )
                    
                    # Text
                    cv2.putText(
                        frame, 
                        label_text, 
                        (text_x, text_y - 2), 
                        cv2.FONT_HERSHEY_SIMPLEX, 
                        0.5, 
                        (0, 0, 0), 
                        1
                    )
            except Exception as e:
                logger.debug(f"Error drawing bounding box: {e}")
                continue
        
        return frame
    
    def _load_test_image(self):
        """Load an image file for testing detection"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Test Image",
            "",
            "Image Files (*.png *.jpg *.jpeg *.bmp *.tiff)"
        )
        
        if file_path:
            try:
                # Load image using OpenCV
                image = cv2.imread(file_path)
                if image is not None:
                    self.test_image = image.copy()
                    self.test_image_mode = True
                    logger.info(f"Loaded test image: {file_path}")
                    # Process the image immediately
                    self._process_test_image()
                else:
                    logger.error(f"Failed to load image: {file_path}")
            except Exception as e:
                logger.error(f"Error loading test image: {e}")
    
    def _process_test_image(self):
        """Process test image with detection"""
        if self.test_image is None:
            return
        
        frame = self.test_image.copy()
        
        # Get object detections if available
        detections = []
        try:
            # Try to get detections from vision detector (from system manager)
            if self.vision_detector and hasattr(self.vision_detector, 'detect_raw'):
                if self.vision_detector.is_initialized:
                    detections = self.vision_detector.detect_raw(frame)
            # Fallback to local detector
            elif self.obstacle_detector:
                if hasattr(self.obstacle_detector, 'model') and self.obstacle_detector.model:
                    detections = self.obstacle_detector.detect(frame)
                elif hasattr(self.obstacle_detector, 'detect'):
                    detections = self.obstacle_detector.detect(frame)
        except Exception as e:
            logger.debug(f"Detection error: {e}", exc_info=True)
            detections = []
        
        # Draw bounding boxes if detections available
        if detections:
            frame = self._draw_bounding_boxes(frame, detections)
        
        # Add overlay text
        cv2.putText(frame, "Drone Navigation System - Test Image", 
                   (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        if detections:
            cv2.putText(frame, f"Objects Detected: {len(detections)}", 
                       (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
        
        # Convert BGR to RGB for Qt display
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = frame_rgb.shape
        bytes_per_line = ch * w
        
        # Create QImage from frame
        qt_image = QImage(frame_rgb.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
        pixmap = QPixmap.fromImage(qt_image)
        
        # Scale to fit label while maintaining aspect ratio
        scaled_pixmap = pixmap.scaled(
            self.camera_label.size(), 
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        
        # Display the frame
        self.camera_label.setPixmap(scaled_pixmap)
        self.camera_label.setText("")  # Clear placeholder text
        status_text = f"Status: Test Image - {len(detections)} objects detected"
        self.camera_status_label.setText(status_text)
        self.camera_status_label.setStyleSheet("color: green; font-weight: bold;")
    
    def update_display(self):
        """Update camera display with video feed and bounding boxes"""
        # If in test image mode, don't update from camera
        if self.test_image_mode:
            return
        
        if not self.camera_enabled:
            return  # Don't try to update if camera is not enabled
        
        try:
            if self.camera and self.camera.isOpened():
                ret, frame = self.camera.read()
                if ret and frame is not None:
                    # Get object detections if available
                    detections = []
                    try:
                        # Try to get detections from vision detector (from system manager)
                        if self.vision_detector and hasattr(self.vision_detector, 'detect_raw'):
                            if self.vision_detector.is_initialized:
                                detections = self.vision_detector.detect_raw(frame)
                        # Fallback to local detector
                        elif self.obstacle_detector:
                            if hasattr(self.obstacle_detector, 'model') and self.obstacle_detector.model:
                                detections = self.obstacle_detector.detect(frame)
                            elif hasattr(self.obstacle_detector, 'detect'):
                                detections = self.obstacle_detector.detect(frame)
                    except Exception as e:
                        logger.debug(f"Detection error: {e}", exc_info=True)
                        detections = []
                    
                    # Draw bounding boxes if detections available
                    if detections:
                        frame = self._draw_bounding_boxes(frame, detections)
                    
                    # Add overlay text
                    cv2.putText(frame, "Drone Navigation System - Live Feed", 
                               (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    if detections:
                        cv2.putText(frame, f"Objects Detected: {len(detections)}", 
                                   (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
                    
                    # Convert BGR to RGB for Qt display
                    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    h, w, ch = frame_rgb.shape
                    bytes_per_line = ch * w
                    
                    # Create QImage from frame
                    qt_image = QImage(frame_rgb.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
                    pixmap = QPixmap.fromImage(qt_image)
                    
                    # Scale to fit label while maintaining aspect ratio
                    scaled_pixmap = pixmap.scaled(
                        self.camera_label.size(), 
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation
                    )
                    
                    # Display the frame
                    self.camera_label.setPixmap(scaled_pixmap)
                    self.camera_label.setText("")  # Clear placeholder text
                    status_text = f"Status: Connected - Video Feed Active"
                    if detections:
                        status_text += f" ({len(detections)} objects)"
                    self.camera_status_label.setText(status_text)
                    self.camera_status_label.setStyleSheet("color: green; font-weight: bold;")
                else:
                    # Camera disconnected during operation
                    logger.warning("Camera frame read failed")
                    if self.camera_enabled:
                        self.camera_enabled = False
                        self.update_timer.stop()  # Stop trying to update
                        self._show_camera_placeholder()
            else:
                # Camera not opened
                logger.warning("Camera not opened")
                if self.camera_enabled:
                    self.camera_enabled = False
                    self.update_timer.stop()
                    self._show_camera_placeholder()
        except Exception as e:
            logger.error(f"Error updating camera display: {e}", exc_info=True)
            if self.camera_enabled:
                self.camera_enabled = False
                self.update_timer.stop()
                self._show_camera_placeholder()
    
    def update_telemetry(self, data: Dict[str, Any]):
        """Update telemetry display from received data"""
        # Handle connection status updates
        if isinstance(data, dict) and data.get('type') == 'connection_status':
            self.telemetry_connected = data.get('connected', False)
            logger.info(f"Telemetry connection status: {self.telemetry_connected}")
            return
        
        # Handle both direct data and wrapped data
        if isinstance(data, str):
            try:
                data = json.loads(data)
            except:
                logger.warning(f"Failed to parse telemetry string: {data[:100]}")
                return
        
        # Extract telemetry data - handle different formats
        if isinstance(data, dict):
            if 'type' in data and data['type'] == 'telemetry' and 'data' in data:
                telemetry = data['data']
            elif 'data' in data:
                telemetry = data['data']
            else:
                telemetry = data
        else:
            logger.warning(f"Telemetry data is not a dict: {type(data)}")
            return
        
        # Debug logging
        if isinstance(telemetry, dict):
            logger.info(f"📥 GUI received telemetry with keys: {list(telemetry.keys())}")
            logger.info(f"   Position: {telemetry.get('position', {})}")
            logger.info(f"   Orientation: {telemetry.get('orientation', {})}")
            logger.info(f"   Velocity: {telemetry.get('velocity', {})}")
            logger.info(f"   Obstacles: {telemetry.get('obstacles_detected', 'N/A')}")
        else:
            logger.warning(f"❌ Telemetry is not a dict: {type(telemetry)}")
            return
        
        # Update position
        if 'position' in telemetry and isinstance(telemetry['position'], dict):
            pos = telemetry['position']
            x = pos.get('x', 0.0)
            y = pos.get('y', 0.0)
            z = pos.get('z', 0.0)
            self._update_table_item("Position X", f"{x:.2f} m")
            self._update_table_item("Position Y", f"{y:.2f} m")
            self._update_table_item("Position Z", f"{z:.2f} m")
        
        # Update orientation
        if 'orientation' in telemetry and isinstance(telemetry['orientation'], dict):
            orient = telemetry['orientation']
            roll = orient.get('roll', 0.0)
            pitch = orient.get('pitch', 0.0)
            yaw = orient.get('yaw', 0.0)
            self._update_table_item("Roll", f"{roll:.2f}°")
            self._update_table_item("Pitch", f"{pitch:.2f}°")
            self._update_table_item("Yaw", f"{yaw:.2f}°")
        
        # Update velocity
        if 'velocity' in telemetry and isinstance(telemetry['velocity'], dict):
            vel = telemetry['velocity']
            vx = vel.get('x', 0.0)
            vy = vel.get('y', 0.0)
            vz = vel.get('z', 0.0)
            self._update_table_item("Velocity X", f"{vx:.2f} m/s")
            self._update_table_item("Velocity Y", f"{vy:.2f} m/s")
            self._update_table_item("Velocity Z", f"{vz:.2f} m/s")
        
        # Update battery
        if 'battery_level' in telemetry:
            battery = float(telemetry['battery_level'])
            self._update_table_item("Battery Level", f"{battery:.1f}%")
            if hasattr(self, 'battery_progress'):
                self.battery_progress.setValue(int(battery))
        
        # Update GPS quality
        if 'gps_quality' in telemetry:
            quality = float(telemetry['gps_quality'])
            self._update_table_item("GPS Quality", f"{quality:.2f}")
        
        # Update obstacles detected
        if 'obstacles_detected' in telemetry:
            obstacles = int(telemetry['obstacles_detected'])
            # Check table item name - might be "Obstacles Detected" or "Obstacles ..."
            self._update_table_item("Obstacles Detected", str(obstacles))
            # Also try alternative name
            self._update_table_item("Obstacles ...", str(obstacles))
    
    def _update_table_item(self, param: str, value: str):
        """Update a specific table item"""
        found = False
        for i in range(self.telemetry_table.rowCount()):
            item = self.telemetry_table.item(i, 0)
            if item and item.text() == param:
                self.telemetry_table.setItem(i, 1, QTableWidgetItem(value))
                found = True
                logger.debug(f"Updated table: {param} = {value}")
                break
        
        if not found:
            logger.warning(f"Could not find table item: {param}")
    
    def add_log(self, message: str):
        """Add message to log"""
        self.log_text.append(message)
    
    def closeEvent(self, event):
        """Handle window close event"""
        if self.telemetry_receiver:
            self.telemetry_receiver.stop()
        if self.camera:
            self.camera.release()
        self.test_image_mode = False
        self.test_image = None
        event.accept()


def run_gui():
    """Run the GUI application"""
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    run_gui()

