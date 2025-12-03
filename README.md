# Autonomous Drone Navigation System

A comprehensive autonomous navigation system for drones with obstacle detection, GPS navigation, computer vision, path planning, and real-time sensor fusion.

## Features

1. **Obstacle Detection and Avoidance** - LiDAR, ultrasonic sensors, and computer vision
2. **GPS-Based Navigation** - Precise positioning with waypoint planning and geofencing
3. **Vision-Based Navigation** - Computer vision for GPS-denied environments
4. **Path Planning and Optimization** - A*, D*, RRT algorithms with adaptive re-routing
5. **Real-Time Sensor Fusion** - IMU, GPS, barometer, magnetometer, and camera integration
6. **Autonomous Takeoff and Landing** - Automated launch/landing with RTH functionality
7. **Environmental Awareness** - Weather adaptation, terrain mapping, low-light operation
8. **AI and Machine Learning** - Learning-based adjustments, object tracking, predictive modeling
9. **Communication and Remote Monitoring** - Telemetry streaming, remote mission updates
10. **Safety and Redundancy** - Fail-safe mechanisms and collision recovery protocols

## Project Structure

```
Autonomous-Drone-Navigation-System/
├── src/
│   ├── core/                    # Core system components
│   ├── obstacle_detection/      # Obstacle detection and avoidance
│   ├── navigation/              # GPS and vision-based navigation
│   ├── path_planning/           # Path planning algorithms
│   ├── sensor_fusion/           # Sensor data fusion
│   ├── flight_control/          # Takeoff, landing, and flight control
│   ├── environmental/           # Environmental awareness
│   ├── ai_ml/                   # AI and machine learning
│   ├── communication/           # Communication and telemetry
│   ├── safety/                  # Safety and redundancy systems
│   └── gui/                     # PyQt6 GUI interface
├── config/                      # Configuration files
├── ML_Model/                    # Machine learning models (YOLO)
├── tests/                       # Unit and integration tests
├── docs/                        # Documentation
├── data/                        # Data storage
└── requirements.txt             # Python dependencies
```

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Running the Main System

```bash
python src/main.py
```

This starts the autonomous drone navigation system with all subsystems and the FastAPI telemetry server on port 5000.

### Running the GUI (PyQt6) - **Recommended for Video Feed**

To view the system output with a graphical interface including **live video feed**:

```bash
# Windows
run_gui.bat

# Linux/Mac
python src/gui/run_gui.py
```

**Important:** 
1. First, start the main system: `python src/main.py`
2. Then, in a separate terminal, start the GUI: `python src/gui/run_gui.py`

The GUI displays:
- **Live Camera Feed** - Real-time video from your laptop camera (left panel)
- **Telemetry Data** - Position, orientation, velocity, battery level, GPS quality
- **System Status** - Status of all subsystems
- **Flight Controls** - Takeoff, land, return-to-home, emergency stop
- **Mission Controls** - Start, pause, stop mission
- **System Log** - Real-time log output

### Video Feed

The GUI will automatically detect and display your laptop camera feed in the left panel. The video feed updates at ~30 FPS for smooth display.

If no camera is detected, a placeholder message will be shown and the system will continue operating normally.

## Configuration

Edit `config/config.yaml` to customize:
- Camera settings
- GPS navigation parameters
- Path planning algorithms
- Sensor fusion settings
- And more...

## License

MIT License
