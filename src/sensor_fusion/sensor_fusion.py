"""
Real-Time Sensor Fusion
Integrates data from IMU, GPS, barometer, magnetometer, and cameras
"""

import logging
import numpy as np
from typing import Optional
from core.data_types import SensorData, Position, Orientation

logger = logging.getLogger(__name__)


class SensorFusion:
    """Sensor fusion system"""
    
    def __init__(self, config: dict):
        """
        Initialize sensor fusion
        
        Args:
            config: Sensor fusion configuration
        """
        self.config = config
        self.fusion_algorithm = config.get('algorithm', 'kalman_filter')  # 'kalman_filter', 'ekf', 'ukf'
        
        # Initialize sensors
        from sensor_fusion.imu import IMU
        from sensor_fusion.gps_sensor import GPSSensor
        from sensor_fusion.barometer import Barometer
        from sensor_fusion.magnetometer import Magnetometer
        
        self.imu = IMU(config.get('imu', {}))
        self.gps = GPSSensor(config.get('gps', {}))
        self.barometer = Barometer(config.get('barometer', {}))
        self.magnetometer = Magnetometer(config.get('magnetometer', {}))
        
        # Initialize fusion filter
        if self.fusion_algorithm == 'kalman_filter':
            from sensor_fusion.kalman_filter import KalmanFilter
            self.filter = KalmanFilter(config.get('kalman_filter', {}))
        elif self.fusion_algorithm == 'ekf':
            from sensor_fusion.extended_kalman_filter import ExtendedKalmanFilter
            self.filter = ExtendedKalmanFilter(config.get('ekf', {}))
        elif self.fusion_algorithm == 'ukf':
            from sensor_fusion.unscented_kalman_filter import UnscentedKalmanFilter
            self.filter = UnscentedKalmanFilter(config.get('ukf', {}))
        
        self.fused_data = None
    
    def start(self):
        """Start sensor fusion"""
        self.imu.start()
        self.gps.start()
        self.barometer.start()
        self.magnetometer.start()
        logger.info("Sensor Fusion started")
    
    def update(self):
        """Update sensor fusion"""
        # Read sensor data
        imu_data = self.imu.read()
        gps_data = self.gps.read()
        barometer_data = self.barometer.read()
        magnetometer_data = self.magnetometer.read()
        
        # Fuse sensor data
        self.fused_data = self.filter.fuse(
            imu_data=imu_data,
            gps_data=gps_data,
            barometer_data=barometer_data,
            magnetometer_data=magnetometer_data
        )
    
    def get_fused_data(self) -> Optional[SensorData]:
        """
        Get fused sensor data
        
        Returns:
            Fused sensor data
        """
        return self.fused_data
    
    def shutdown(self):
        """Shutdown sensor fusion"""
        self.imu.shutdown()
        self.gps.shutdown()
        self.barometer.shutdown()
        self.magnetometer.shutdown()
        logger.info("Sensor Fusion shut down")

