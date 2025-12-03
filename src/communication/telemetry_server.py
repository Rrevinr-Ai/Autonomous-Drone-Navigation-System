"""
Telemetry Server
Streams telemetry data for real-time monitoring using FastAPI
"""

import logging
import json
import asyncio
import threading
import time
from typing import Dict, Any, Set, Optional
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, WebSocketException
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
        
        # CORS configuration - allow specific origins for security
        allowed_origins = config.get('allowed_origins', [
            "http://localhost:3000",
            "http://localhost:5000",
            "http://127.0.0.1:3000",
            "http://127.0.0.1:5000",
            "*"  # Allow all for development, restrict in production
        ])
        
        # FastAPI app
        self.app = FastAPI(title="Drone Telemetry Server", version="2.0.0")
        
        # CORS middleware with configurable origins
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=allowed_origins if "*" not in allowed_origins else ["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
        
        # WebSocket connections with metadata
        self.active_connections: Set[WebSocket] = set()
        self.connection_metadata: Dict[WebSocket, Dict[str, Any]] = {}
        
        # Event loop reference for sending data
        self.server_loop: Optional[asyncio.AbstractEventLoop] = None
        self.server_thread: Optional[threading.Thread] = None
        
        # Connection management
        self.connection_timeout = config.get('connection_timeout', 300)  # 5 minutes
        self.heartbeat_interval = config.get('heartbeat_interval', 30)  # 30 seconds
        
        # Setup routes
        self._setup_routes()
        
        self.is_running = False
        self._shutdown_event = threading.Event()
    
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
        """Handle telemetry WebSocket connection with improved lifecycle management"""
        try:
            await websocket.accept()
            self.active_connections.add(websocket)
            self.connection_metadata[websocket] = {
                'connected_at': time.time(),
                'last_heartbeat': time.time(),
                'type': 'telemetry'
            }
            logger.info(f"✅ New telemetry connection established! Total connections: {len(self.active_connections)}")
            
            while True:
                # Receive any client messages (ping/keepalive)
                try:
                    data = await asyncio.wait_for(websocket.receive_text(), timeout=self.heartbeat_interval)
                    # Handle ping/pong
                    if data == "ping":
                        await websocket.send_text("pong")
                        if websocket in self.connection_metadata:
                            self.connection_metadata[websocket]['last_heartbeat'] = time.time()
                    elif data.startswith("heartbeat"):
                        # Update heartbeat timestamp
                        if websocket in self.connection_metadata:
                            self.connection_metadata[websocket]['last_heartbeat'] = time.time()
                except asyncio.TimeoutError:
                    # Check if connection has timed out
                    if websocket in self.connection_metadata:
                        elapsed = time.time() - self.connection_metadata[websocket]['last_heartbeat']
                        if elapsed > self.connection_timeout:
                            logger.warning(f"Connection timeout after {elapsed:.1f}s")
                            break
                except WebSocketException as e:
                    logger.warning(f"WebSocket exception: {e}")
                    break
        except WebSocketDisconnect:
            pass
        except Exception as e:
            logger.warning(f"WebSocket error: {e}")
        finally:
            self.active_connections.discard(websocket)
            self.connection_metadata.pop(websocket, None)
            logger.info(f"Telemetry connection closed. Total connections: {len(self.active_connections)}")
    
    async def _handle_mission_connection(self, websocket: WebSocket):
        """Handle mission WebSocket connection with improved error handling"""
        try:
            await websocket.accept()
            self.active_connections.add(websocket)
            self.connection_metadata[websocket] = {
                'connected_at': time.time(),
                'last_heartbeat': time.time(),
                'type': 'mission'
            }
            logger.info(f"✅ New mission connection. Total connections: {len(self.active_connections)}")
            
            while True:
                try:
                    data = await asyncio.wait_for(websocket.receive_text(), timeout=self.heartbeat_interval)
                    # Process mission commands from client
                    try:
                        command = json.loads(data)
                        # Validate command structure
                        if isinstance(command, dict):
                            await websocket.send_text(json.dumps({"ack": "mission_received", "command": command.get("type", "unknown")}))
                            if websocket in self.connection_metadata:
                                self.connection_metadata[websocket]['last_heartbeat'] = time.time()
                        else:
                            await websocket.send_text(json.dumps({"error": "Invalid command format"}))
                    except json.JSONDecodeError:
                        await websocket.send_text(json.dumps({"error": "Invalid JSON format"}))
                except asyncio.TimeoutError:
                    # Check connection timeout
                    if websocket in self.connection_metadata:
                        elapsed = time.time() - self.connection_metadata[websocket]['last_heartbeat']
                        if elapsed > self.connection_timeout:
                            logger.warning(f"Mission connection timeout after {elapsed:.1f}s")
                            break
                except WebSocketException as e:
                    logger.warning(f"WebSocket exception: {e}")
                    break
        except WebSocketDisconnect:
            pass
        except Exception as e:
            logger.warning(f"Mission connection error: {e}")
        finally:
            self.active_connections.discard(websocket)
            self.connection_metadata.pop(websocket, None)
            logger.info(f"Mission connection closed. Total connections: {len(self.active_connections)}")
    
    def start(self):
        """Start telemetry server with improved initialization"""
        if self.is_running:
            logger.warning("Telemetry server is already running")
            return
        
        def run_server():
            # Create new event loop for this thread
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            self.server_loop = loop  # Store reference for thread-safe sending
            config = uvicorn.Config(
                self.app, 
                host=self.host, 
                port=self.port, 
                log_level="info",
                access_log=True
            )
            server = uvicorn.Server(config)
            try:
                loop.run_until_complete(server.serve())
            except Exception as e:
                logger.error(f"Server error: {e}")
            finally:
                loop.close()
        
        # Start server in background thread
        self.server_thread = threading.Thread(target=run_server, daemon=True, name="TelemetryServer")
        self.server_thread.start()
        
        # Give server time to start and get event loop
        max_wait = 5  # seconds
        waited = 0
        while waited < max_wait and (not self.server_loop or not self.server_loop.is_running()):
            time.sleep(0.1)
            waited += 0.1
        
        if self.server_loop and self.server_loop.is_running():
            logger.info(f"✅ Telemetry Server started on {self.host}:{self.port}")
            logger.info(f"📡 WebSocket endpoints:")
            logger.info(f"   - ws://localhost:{self.port}/ws/telemetry")
            logger.info(f"   - ws://localhost:{self.port}/ws/mission")
            logger.info(f"🌐 HTTP endpoints:")
            logger.info(f"   - http://localhost:{self.port}/")
            logger.info(f"   - http://localhost:{self.port}/health")
            self.is_running = True
        else:
            logger.error("Failed to start telemetry server - event loop not available")
            self.is_running = False
    
    async def _broadcast_to_connections(self, message: Dict[str, Any], endpoint: str = "telemetry"):
        """Broadcast message to all active connections with improved error handling"""
        if not self.active_connections:
            return  # Silent return - no need to log warning on every update
        
        message_json = json.dumps(message, default=str)  # Handle non-serializable types
        disconnected = set()
        
        # Filter connections by endpoint type if needed
        target_connections = [
            conn for conn in self.active_connections
            if self.connection_metadata.get(conn, {}).get('type', 'telemetry') == endpoint
        ] if endpoint != "telemetry" else list(self.active_connections)
        
        if not target_connections:
            return
        
        for connection in target_connections:
            try:
                await connection.send_text(message_json)
            except (WebSocketDisconnect, WebSocketException) as e:
                logger.debug(f"Connection disconnected during broadcast: {e}")
                disconnected.add(connection)
            except Exception as e:
                logger.warning(f"Failed to send to connection: {e}")
                disconnected.add(connection)
        
        # Remove disconnected connections
        for conn in disconnected:
            self.active_connections.discard(conn)
            self.connection_metadata.pop(conn, None)
        
        if disconnected:
            logger.info(f"Removed {len(disconnected)} disconnected connection(s). Active: {len(self.active_connections)}")
    
    def send_telemetry(self, data: Dict[str, Any]):
        """
        Send telemetry data to clients with improved error handling
        
        Args:
            data: Telemetry data dictionary
        """
        if not self.is_running:
            return  # Silent return if server not running
        
        if not self.active_connections:
            return  # Silent return if no connections (prevents log spam)
        
        message = {"type": "telemetry", "data": data, "timestamp": time.time()}
        
        # Use the server's event loop for thread-safe sending
        if self.server_loop and self.server_loop.is_running():
            try:
                asyncio.run_coroutine_threadsafe(
                    self._broadcast_to_connections(message, endpoint="telemetry"),
                    self.server_loop
                )
            except Exception as e:
                logger.warning(f"Failed to schedule telemetry broadcast: {e}")
        else:
            # Fallback: try to get any running loop
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    asyncio.create_task(self._broadcast_to_connections(message, endpoint="telemetry"))
                else:
                    loop.run_until_complete(self._broadcast_to_connections(message, endpoint="telemetry"))
            except RuntimeError:
                logger.debug("No event loop available for sending telemetry")
    
    def send_mission_update(self, update: Dict[str, Any]):
        """
        Send mission update with improved error handling
        
        Args:
            update: Mission update data
        """
        if not self.is_running or not self.active_connections:
            return
        
        message = {"type": "mission_update", "data": update, "timestamp": time.time()}
        
        # Use the server's event loop for thread-safe sending
        if self.server_loop and self.server_loop.is_running():
            try:
                asyncio.run_coroutine_threadsafe(
                    self._broadcast_to_connections(message, endpoint="mission"),
                    self.server_loop
                )
            except Exception as e:
                logger.warning(f"Failed to schedule mission update broadcast: {e}")
        else:
            # Fallback: try to get any running loop
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    asyncio.create_task(self._broadcast_to_connections(message, endpoint="mission"))
                else:
                    loop.run_until_complete(self._broadcast_to_connections(message, endpoint="mission"))
            except RuntimeError:
                logger.debug("No event loop available for sending mission update")
    
    def update(self):
        """Update telemetry server - cleanup stale connections"""
        if not self.is_running:
            return
        
        # Clean up stale connections (those that haven't sent heartbeat)
        current_time = time.time()
        stale_connections = []
        
        for connection, metadata in list(self.connection_metadata.items()):
            elapsed = current_time - metadata.get('last_heartbeat', metadata.get('connected_at', 0))
            if elapsed > self.connection_timeout:
                stale_connections.append(connection)
        
        if stale_connections:
            logger.info(f"Cleaning up {len(stale_connections)} stale connection(s)")
            for conn in stale_connections:
                self.active_connections.discard(conn)
                self.connection_metadata.pop(conn, None)
                # Try to close gracefully
                if self.server_loop and self.server_loop.is_running():
                    try:
                        asyncio.run_coroutine_threadsafe(conn.close(), self.server_loop)
                    except Exception:
                        pass
    
    def shutdown(self):
        """Shutdown telemetry server with proper cleanup"""
        if not self.is_running:
            return
        
        logger.info("Shutting down Telemetry Server...")
        self.is_running = False
        self._shutdown_event.set()
        
        # Close all connections properly using the server's event loop
        if self.server_loop and self.server_loop.is_running():
            for connection in list(self.active_connections):
                try:
                    asyncio.run_coroutine_threadsafe(connection.close(), self.server_loop)
                except Exception as e:
                    logger.debug(f"Error closing connection during shutdown: {e}")
        
        # Clear connections
        self.active_connections.clear()
        self.connection_metadata.clear()
        
        # Wait for server thread to finish (with timeout)
        if self.server_thread and self.server_thread.is_alive():
            self.server_thread.join(timeout=2.0)
            if self.server_thread.is_alive():
                logger.warning("Server thread did not shut down gracefully")
        
        logger.info("✅ Telemetry Server shut down")

