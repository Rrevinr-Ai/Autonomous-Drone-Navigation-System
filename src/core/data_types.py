"""
Common data types and structures used across the system
"""

from dataclasses import dataclass
from typing import List, Tuple, Optional
from enum import Enum
import numpy as np


class FlightMode(Enum):
    """Flight modes"""
    MANUAL = "manual"
    GPS_NAVIGATION = "gps_navigation"
    VISION_NAVIGATION = "vision_navigation"
    OBSTACLE_AVOIDANCE = "obstacle_avoidance"
    RETURN_TO_HOME = "return_to_home"
    LANDING = "landing"
    EMERGENCY = "emergency"


@dataclass
class Position:
    """3D position"""
    x: float
    y: float
    z: float
    
    def to_array(self) -> np.ndarray:
        return np.array([self.x, self.y, self.z])


@dataclass
class Orientation:
    """Orientation (roll, pitch, yaw)"""
    roll: float
    pitch: float
    yaw: float
    
    def to_array(self) -> np.ndarray:
        return np.array([self.roll, self.pitch, self.yaw])


@dataclass
class Waypoint:
    """Navigation waypoint"""
    position: Position
    altitude: float
    speed: float
    action: Optional[str] = None  # e.g., "hover", "photo", "land"


@dataclass
class Obstacle:
    """Detected obstacle"""
    position: Position
    size: Tuple[float, float, float]  # width, height, depth
    confidence: float
    velocity: Optional[Position] = None  # For moving obstacles
    obstacle_type: Optional[str] = None  # e.g., "static", "dynamic", "ground"


@dataclass
class SensorData:
    """Fused sensor data"""
    position: Position
    orientation: Orientation
    velocity: Position
    acceleration: Position
    timestamp: float
    gps_quality: Optional[float] = None
    battery_level: Optional[float] = None


@dataclass
class Path:
    """Planned path"""
    waypoints: List[Waypoint]
    total_distance: float
    estimated_time: float
    algorithm: str  # e.g., "A*", "RRT", "D*"

