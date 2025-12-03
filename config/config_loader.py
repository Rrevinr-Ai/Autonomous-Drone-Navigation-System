"""
Configuration Loader
"""

import yaml
import os
from pathlib import Path
from typing import Dict, Any

def load(config_path: str = None) -> Dict[str, Any]:
    """
    Load configuration from YAML file
    
    Args:
        config_path: Path to config file (default: config/config.yaml)
        
    Returns:
        Configuration dictionary
    """
    if config_path is None:
        config_path = Path(__file__).parent / 'config.yaml'
    
    if not os.path.exists(config_path):
        # Return default configuration
        return get_default_config()
    
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    return config

def get_default_config() -> Dict[str, Any]:
    """Get default configuration"""
    return {
        'obstacle_detection': {
            'enabled_sensors': ['vision'],
            'detection_range': 50.0,
            'min_safe_distance': 2.0,
            'vision': {
                'model_type': 'yolo',
                'model_path': 'ML_Model/yolo11n.pt',
                'confidence_threshold': 0.5,
                'camera_id': 0
            }
        },
        'gps_navigation': {
            'gps_port': '/dev/ttyUSB1',
            'baud_rate': 9600,
            'update_rate': 10,
            'geofence_enabled': True,
            'geofence_boundary': []
        },
        'vision_navigation': {
            'camera_id': 0,
            'use_stereo': False,
            'visual_odometry_enabled': True,
            'slam_enabled': False,
            'object_recognition_enabled': True
        },
        'path_planning': {
            'algorithm': 'a_star',
            'replan_enabled': True,
            'replan_threshold': 5.0
        },
        'sensor_fusion': {
            'algorithm': 'kalman_filter'
        },
        'flight_control': {
            'takeoff_landing': {
                'takeoff_speed': 1.0,
                'landing_speed': 0.5,
                'safe_altitude': 2.0
            },
            'return_to_home': {
                'rth_altitude': 20.0,
                'rth_speed': 2.0,
                'low_battery_threshold': 20.0
            }
        },
        'environmental': {
            'weather': {
                'wind_speed_threshold': 15.0
            },
            'terrain': {
                'use_lidar': True,
                'use_sonar': True
            },
            'low_light': {
                'use_thermal': False,
                'use_ir': True,
                'light_threshold': 50
            }
        },
        'ai_ml': {
            'learning': {
                'use_rl': False
            },
            'object_tracking': {
                'algorithm': 'kcf'
            }
        },
        'communication': {
            'host': '0.0.0.0',
            'port': 5000,
            'update_rate': 10
        },
        'safety': {
            'failsafe': {},
            'collision_recovery': {
                'recovery_altitude': 5.0,
                'recovery_speed': 1.0
            },
            'redundancy': {}
        }
    }

