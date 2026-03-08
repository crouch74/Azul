from fastapi import FastAPI, WebSocket, WebSocketDisconnect
import logging
import json
from enum import Enum
from typing import List, Dict, Optional
from engine import AzulEngine, TileColor, GameState

# 🎨 Setup logging with emojis
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Digital Azul API")

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, List[WebSocket]] = {}
        self.games: Dict[str, AzulEngine] = {}

    async def connect(self, websocket: WebSocket, room_id: str):
        await websocket.accept()
        if room_id not in self.active_connections:
            self.active_connections[room_id] = []
        self.active_connections[room_id].append(websocket)
        logger.info(f"🔌 New connection to room: {room_id}")

    def disconnect(self, websocket: WebSocket, room_id: str):
        if room_id in self.active_connections:
            self.active_connections[room_id].remove(websocket)
            logger.info(f"🔌 Disconnected from room: {room_id}")

    async def broadcast(self, room_id: str, message: dict):
        if room_id in self.active_connections:
            for connection in self.active_connections[room_id]:
                await connection.send_json(message)

manager = ConnectionManager()

@app.get("/")
async def root():
    logger.info("🚀 Root endpoint accessed")
    return {"message": "Welcome to Digital Azul API"}

@app.websocket("/ws/{room_id}")
async def websocket_endpoint(websocket: WebSocket, room_id: str):
    await manager.connect(websocket, room_id)
    
    # Initialize game if not exists
    if room_id not in manager.games:
        manager.games[room_id] = AzulEngine(num_players=2) # Default to 2 for now
        manager.games[room_id].start_round()
    
    # Send initial state
    await websocket.send_json({
        "type": "state_update",
        "state": manager.games[room_id].get_state().dict()
    })

    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            logger.info(f"📨 Received in {room_id}: {message}")
            
            engine = manager.games[room_id]
            action_type = message.get("type")
            
            success = False
            if action_type == "take_factory":
                success = engine.take_from_factory(
                    message["factory_idx"],
                    TileColor(message["color"]),
                    message.get("line_idx")
                )
            elif action_type == "take_center":
                success = engine.take_from_center(
                    TileColor(message["color"]),
                    message.get("line_idx")
                )
            
            if success:
                # Check if round is over
                if all(not f for f in engine.factories) and not [t for t in engine.center_pot if t != TileColor.FIRST_PLAYER]:
                    await engine.end_round()
                    if engine.check_game_over():
                        engine.calculate_final_bonuses()
                    else:
                        engine.start_round()
                
                await manager.broadcast(room_id, {
                    "type": "state_update",
                    "state": engine.get_state().dict()
                })
            else:
                await websocket.send_json({"type": "error", "message": "Invalid move"})

    except WebSocketDisconnect:
        manager.disconnect(websocket, room_id)
    except Exception as e:
        logger.error(f"❌ WebSocket error in {room_id}: {e}")
        manager.disconnect(websocket, room_id)
