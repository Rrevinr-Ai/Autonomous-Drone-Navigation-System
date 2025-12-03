"""
Simple script to test telemetry data flow
"""
import sys
import time
import logging
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Configure logging to see all messages
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

from src.core.system_manager import SystemManager
from config.config_loader import load

logger = logging.getLogger(__name__)

def test_telemetry():
    """Test telemetry data generation and sending"""
    logger.info("=" * 60)
    logger.info("Testing Telemetry Data Flow")
    logger.info("=" * 60)
    
    # Load config
    config = load()
    
    # Initialize system manager
    logger.info("Initializing SystemManager...")
    system_manager = SystemManager(config)
    
    # Start system (skip camera for faster startup)
    logger.info("Starting subsystems...")
    system_manager.start(skip_vision_camera=True)
    
    # Wait a moment for everything to initialize
    logger.info("Waiting for initialization...")
    time.sleep(2)
    
    # Send telemetry a few times
    logger.info("\n" + "=" * 60)
    logger.info("Sending test telemetry data (5 times)...")
    logger.info("=" * 60)
    
    for i in range(5):
        logger.info(f"\n--- Telemetry Send #{i+1} ---")
        system_manager._send_telemetry()
        time.sleep(0.5)
    
    # Check obstacle detector
    logger.info("\n" + "=" * 60)
    logger.info("Checking Obstacle Detector...")
    logger.info("=" * 60)
    obstacle_detector = system_manager.subsystems.get('obstacle_detector')
    if obstacle_detector:
        vision = getattr(obstacle_detector, 'vision_detector', None)
        if vision:
            count = getattr(vision, 'last_detection_count', None)
            logger.info(f"Vision detector last_detection_count: {count}")
        else:
            logger.warning("Vision detector not found")
    else:
        logger.warning("Obstacle detector not found")
    
    # Check telemetry server
    logger.info("\n" + "=" * 60)
    logger.info("Checking Telemetry Server...")
    logger.info("=" * 60)
    telemetry_server = system_manager.subsystems.get('telemetry_server')
    if telemetry_server:
        logger.info(f"Telemetry server is_running: {telemetry_server.is_running}")
        logger.info(f"Active connections: {len(telemetry_server.active_connections)}")
        logger.info(f"Server loop running: {telemetry_server.server_loop.is_running() if telemetry_server.server_loop else 'No loop'}")
    else:
        logger.warning("Telemetry server not found")
    
    # Shutdown
    logger.info("\n" + "=" * 60)
    logger.info("Shutting down...")
    logger.info("=" * 60)
    system_manager.shutdown()
    
    logger.info("\n✅ Test complete!")

if __name__ == "__main__":
    test_telemetry()

