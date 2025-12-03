"""
Telemetry Server
Streams telemetry data for real-time monitoring using FastAPI
"""

import logging
import json
import asyncio
import threading
from typing import Dict, Any, Set, Optional
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

logger = logging.getLogger(__name__)


class TelemetryServer:
    """Telemetry server for remote monitoring using FastAPI"""
    
    def __init__(self, config: dict):
        """
        Initialize telemetry server
        
        Args:
            config: Communication configuration
        """
        self.config = config
        self.host = config.get('host', '0.0.0.0')
        self.port = config.get('port', 5000)
        self.update_rate = config.get('update_rate', 10)  # Hz
        
        # FastAPI app
        self.app = FastAPI(title="Drone Telemetry Server")
        
        # CORS middleware
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
        
        # WebSocket connections
        self.active_connections: Set[WebSocket] = set()
        
        # Event loop reference for sending data
        self.server_loop: Optional[asyncio.AbstractEventLoop] = None
        
        # Setup routes
        self._setup_routes()
        
        self.is_running = False
        self.server_task = None
    
    def _setup_routes(self):
        """Setup FastAPI routes"""
        
        @self.app.get("/")
        async def root():
            return {"message": "Drone Telemetry Server", "status": "running"}
        
        @self.app.get("/health")
        async def health():
            return {"status": "healthy", "connections": len(self.active_connections)}
        
        @self.app.websocket("/ws/telemetry")
        async def websocket_telemetry(websocket: WebSocket):
            await self._handle_telemetry_connection(websocket)
        
        @self.app.websocket("/ws/mission")
        async def websocket_mission(websocket: WebSocket):
            await self._handle_mission_connection(websocket)
    
    async def _handle_telemetry_connection(self, websocket: WebSocket):
        """Handle telemetry WebSocket connection"""
        await websocket.accept()
        self.active_connections.add(websocket)
        logger.info(f"✅ New telemetry connection established! Total connections: {len(self.active_connections)}")
        
        try:
            while True:
                # Receive any client messages (ping/keepalive)
                try:
                    data = await asyncio.wait_for(websocket.receive_text(), timeout=1.0)
                    # Handle ping/pong
                    if data == "ping":
                        await websocket.send_text("pong")
                except asyncio.TimeoutError:
                    # Timeout is normal - just continue waiting
                    pass
        except WebSocketDisconnect:
            pass
        except Exception as e:
            logger.warning(f"WebSocket error: {e}")
        finally:
            self.active_connections.discard(websocket)
            logger.info(f"Telemetry connection closed. Total connections: {len(self.active_connections)}")
    
    async def _handle_mission_connection(self, websocket: WebSocket):
        """Handle mission WebSocket connection"""
        await websocket.accept()
        self.active_connections.add(websocket)
        logger.info(f"New mission connection. Total connections: {len(self.active_connections)}")
        
        try:
            while True:
                data = await websocket.receive_text()
                # Process mission commands from client
                await websocket.send_text(json.dumps({"ack": "mission_received"}))
        except WebSocketDisconnect:
            self.active_connections.remove(websocket)
            logger.info(f"Mission connection closed. Total connections: {len(self.active_connections)}")
    
    def start(self):
        """Start telemetry server"""
        def run_server():
            # Create new event loop for this thread
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            self.server_loop = loop  # Store reference for thread-safe sending
            config = uvicorn.Config(self.app, host=self.host, port=self.port, log_level="info")
            server = uvicorn.Server(config)
            loop.run_until_complete(server.serve())
        
        # Start server in background thread
        self.server_thread = threading.Thread(target=run_server, daemon=True, name="TelemetryServer")
        self.server_thread.start()
        
        # Give server time to start and get event loop
        import time
        time.sleep(0.5)
        
        logger.info(f"Telemetry Server started on {self.host}:{self.port}")
        logger.info(f"WebSocket endpoints: ws://localhost:{self.port}/ws/telemetry, ws://localhost:{self.port}/ws/mission")
        self.is_running = True
    
    async def _broadcast_to_connections(self, message: Dict[str, Any], endpoint: str = "telemetry"):
        """Broadcast message to all active connections"""
        if not self.active_connections:
            logger.warning("⚠️ No active connections to send telemetry to")
            return
        
        message_json = json.dumps(message)
        disconnected = set()
        
        logger.info(f"📨 Broadcasting to {len(self.active_connections)} connections: {message.get('type', 'unknown')}")
        
        for connection in list(self.active_connections):  # Create a copy to iterate safely
            try:
                await connection.send_text(message_json)
                logger.info(f"✅ Telemetry sent successfully to connection")
            except Exception as e:
                logger.warning(f"❌ Failed to send to connection: {e}")
                disconnected.add(connection)
        
        # Remove disconnected connections
        self.active_connections -= disconnected
    
    def send_telemetry(self, data: Dict[str, Any]):
        """
        Send telemetry data to clients
        
        Args:
            data: Telemetry data dictionary
        """
        if not self.is_running:
            logger.warning("⚠️ Telemetry server not running - cannot send data")
            return
        
        if not self.active_connections:
            logger.warning("⚠️ No active WebSocket connections - GUI may not be connected")
            return
        
        message = {"type": "telemetry", "data": data}
        logger.info(f"📤 TelemetryServer: Broadcasting to {len(self.active_connections)} connections")
        logger.info(f"   Data keys: {list(data.keys())}")
        logger.info(f"   Position: {data.get('position', {})}")
        logger.info(f"   Orientation: {data.get('orientation', {})}")
        logger.info(f"   Velocity: {data.get('velocity', {})}")
        logger.info(f"   Obstacles: {data.get('obstacles_detected', 0)}")
        
        # Use the server's event loop for thread-safe sending
        if self.server_loop and self.server_loop.is_running():
            try:
                future = asyncio.run_coroutine_threadsafe(
                    self._broadcast_to_connections(message),
                    self.server_loop
                )
                # Don't wait for result, just schedule it
                logger.info("✅ Telemetry scheduled for sending via server loop")
            except Exception as e:
                logger.warning(f"❌ Failed to send telemetry via server loop: {e}")
        else:
            # Fallback: try to get any running loop
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    asyncio.create_task(self._broadcast_to_connections(message))
                else:
                    loop.run_until_complete(self._broadcast_to_connections(message))
            except RuntimeError:
                logger.warning("No event loop available for sending telemetry")
    
    def send_mission_update(self, update: Dict[str, Any]):
        """
        Send mission update
        
        Args:
            update: Mission update data
        """
        if self.is_running and self.active_connections:
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    asyncio.create_task(self._broadcast_to_connections({"type": "mission_update", "data": update}))
                else:
                    loop.run_until_complete(self._broadcast_to_connections({"type": "mission_update", "data": update}))
            except RuntimeError:
                asyncio.run(self._broadcast_to_connections({"type": "mission_update", "data": update}))
    
    def update(self):
        """Update telemetry server"""
        pass
    
    def shutdown(self):
        """Shutdown telemetry server"""
        self.is_running = False
        # Close all connections
        for connection in list(self.active_connections):
            try:
                asyncio.run(connection.close())
            except:
                pass
        self.active_connections.clear()
        logger.info("Telemetry Server shut down")

