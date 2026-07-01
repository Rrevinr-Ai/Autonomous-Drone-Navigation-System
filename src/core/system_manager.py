"""
System Manager - Coordinates all subsystems
"""

import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)


class SystemManager:
    """Main system manager that coordinates all subsystems"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the system manager
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.subsystems = {}
        self.is_running = False
        
        logger.info("Initializing System Manager...")
        self._initialize_subsystems()
    
    def _initialize_subsystems(self):
        """Initialize all subsystems"""
        # Import subsystems
        import sys
        from pathlib import Path
        src_path = Path(__file__).parent.parent
        if str(src_path) not in sys.path:
            sys.path.insert(0, str(src_path))
        
        from obstacle_detection.obstacle_detector import ObstacleDetector
        from navigation.gps_navigator import GPSNavigator
        from navigation.vision_navigator import VisionNavigator
        from path_planning.path_planner import PathPlanner
        from sensor_fusion.sensor_fusion import SensorFusion
        from flight_control.flight_controller import FlightController
        from environmental.environmental_monitor import EnvironmentalMonitor
        from ai_ml.ai_controller import AIController
        from communication.telemetry_server import TelemetryServer
        from safety.safety_manager import SafetyManager
        
        # Initialize each subsystem
        self.subsystems['obstacle_detector'] = ObstacleDetector(self.config.get('obstacle_detection', {}))
        self.subsystems['gps_navigator'] = GPSNavigator(self.config.get('gps_navigation', {}))
        self.subsystems['vision_navigator'] = VisionNavigator(self.config.get('vision_navigation', {}))
        self.subsystems['path_planner'] = PathPlanner(self.config.get('path_planning', {}))
        self.subsystems['sensor_fusion'] = SensorFusion(self.config.get('sensor_fusion', {}))
        self.subsystems['flight_controller'] = FlightController(self.config.get('flight_control', {}))
        self.subsystems['environmental_monitor'] = EnvironmentalMonitor(self.config.get('environmental', {}))
        self.subsystems['ai_controller'] = AIController(self.config.get('ai_ml', {}))
        self.subsystems['telemetry_server'] = TelemetryServer(self.config.get('communication', {}))
        self.subsystems['safety_manager'] = SafetyManager(self.config.get('safety', {}))
        
        logger.info("All subsystems initialized")
    
    def start(self, skip_vision_camera=False):
        """
        Start all subsystems
        
        Args:
            skip_vision_camera: If True, skip camera initialization for vision detector (for GUI mode)
        """
        logger.info("Starting subsystems...")
        for name, subsystem in self.subsystems.items():
            if hasattr(subsystem, 'start'):
                if name == 'obstacle_detector' and skip_vision_camera:
                    subsystem.start(skip_vision_camera=True)
                elif name == 'vision_navigator' and skip_vision_camera:
                    subsystem.start(skip_camera=True)
                else:
                    subsystem.start()
                logger.info(f"Started {name}")
        self.is_running = True
    
    def run(self):
        """Main run loop - Note: This is now handled in main.py with video display"""
        import time
        while self.is_running:
            # Main control loop
            self._update_subsystems()
            time.sleep(0.1)  # 10 Hz update rate
    
    def _update_subsystems(self):
        """Update all subsystems"""
        for subsystem in self.subsystems.values():
            if hasattr(subsystem, 'update'):
                subsystem.update()
        
        # Send telemetry data periodically (every update)
        self._send_telemetry()
    
    def _send_telemetry(self):
        """Send telemetry data to clients"""
        import time
        import random
        from core.data_types import Position, Orientation
        
        # Get telemetry from sensor fusion
        telemetry_server = self.subsystems.get('telemetry_server')
        if telemetry_server:
            # Create sample telemetry data with some variation for testing
            # In real system, this would come from actual sensors
            telemetry_data = {
                'position': {
                    'x': random.uniform(-1.0, 1.0),  # Small variation for testing
                    'y': random.uniform(-1.0, 1.0),
                    'z': 10.0 + random.uniform(-0.5, 0.5)
                },
                'orientation': {
                    'roll': random.uniform(-5.0, 5.0),
                    'pitch': random.uniform(-5.0, 5.0),
                    'yaw': random.uniform(0.0, 360.0)
                },
                'velocity': {
                    'x': random.uniform(-0.5, 0.5),
                    'y': random.uniform(-0.5, 0.5),
                    'z': random.uniform(-0.2, 0.2)
                },
                'battery_level': 85.0 + random.uniform(-1.0, 1.0),
                'gps_quality': 0.95 + random.uniform(-0.05, 0.05),
                'timestamp': time.time()
            }
            
            # Get real data from sensor fusion if available (only if non-zero values)
            sensor_fusion = self.subsystems.get('sensor_fusion')
            if sensor_fusion and hasattr(sensor_fusion, 'get_fused_data'):
                fused_data = sensor_fusion.get_fused_data()
                # Only use fused data if it has meaningful (non-zero) values
                if fused_data and (fused_data.position.x != 0.0 or fused_data.position.y != 0.0 or 
                                   fused_data.position.z != 0.0 or fused_data.orientation.roll != 0.0 or
                                   fused_data.orientation.pitch != 0.0 or fused_data.orientation.yaw != 0.0):
                    telemetry_data['position'] = {
                        'x': fused_data.position.x,
                        'y': fused_data.position.y,
                        'z': fused_data.position.z
                    }
                    telemetry_data['orientation'] = {
                        'roll': fused_data.orientation.roll,
                        'pitch': fused_data.orientation.pitch,
                        'yaw': fused_data.orientation.yaw
                    }
                    telemetry_data['velocity'] = {
                        'x': fused_data.velocity.x,
                        'y': fused_data.velocity.y,
                        'z': fused_data.velocity.z
                    }
                    if fused_data.battery_level:
                        telemetry_data['battery_level'] = fused_data.battery_level
                    if fused_data.gps_quality:
                        telemetry_data['gps_quality'] = fused_data.gps_quality
            
            # Also include obstacle count from vision detector
            obstacle_detector = self.subsystems.get('obstacle_detector')
            if obstacle_detector and hasattr(obstacle_detector, 'vision_detector'):
                vision = obstacle_detector.vision_detector
                if vision and hasattr(vision, 'last_detection_count'):
                    telemetry_data['obstacles_detected'] = vision.last_detection_count
                else:
                    telemetry_data['obstacles_detected'] = 0
            else:
                telemetry_data['obstacles_detected'] = 0
            
            # Send telemetry
            logger.info(f"📡 Sending telemetry: pos=({telemetry_data.get('position', {}).get('x', 0):.2f}, {telemetry_data.get('position', {}).get('y', 0):.2f}, {telemetry_data.get('position', {}).get('z', 0):.2f}), "
                       f"orient=({telemetry_data.get('orientation', {}).get('roll', 0):.2f}, {telemetry_data.get('orientation', {}).get('pitch', 0):.2f}, {telemetry_data.get('orientation', {}).get('yaw', 0):.2f}), "
                       f"vel=({telemetry_data.get('velocity', {}).get('x', 0):.2f}, {telemetry_data.get('velocity', {}).get('y', 0):.2f}, {telemetry_data.get('velocity', {}).get('z', 0):.2f}), "
                       f"obstacles={telemetry_data.get('obstacles_detected', 0)}")
            telemetry_server.send_telemetry(telemetry_data)
    
    def shutdown(self):
        """Shutdown all subsystems"""
        logger.info("Shutting down subsystems...")
        self.is_running = False
        for name, subsystem in self.subsystems.items():
            if hasattr(subsystem, 'shutdown'):
                subsystem.shutdown()
                logger.info(f"Shut down {name}")

