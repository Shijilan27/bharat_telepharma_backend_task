from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User, UserRole
from app.core.dependencies import get_current_user
from app.utils.logger import logger
import json
from typing import Dict

router = APIRouter()

# Store active WebSocket connections
active_connections: Dict[int, WebSocket] = {}


@router.websocket("/ws/status/{user_id}")
async def websocket_status_endpoint(websocket: WebSocket, user_id: int):
    """WebSocket endpoint for real-time status updates"""
    try:
        await websocket.accept()
        
        # Store connection
        active_connections[user_id] = websocket
        
        logger.info(f"WebSocket connection established for user {user_id}")
        
        # Send initial status
        await websocket.send_text(json.dumps({
            "type": "status_update",
            "user_id": user_id,
            "status": "online"
        }))
        
        # Keep connection alive and handle incoming messages
        while True:
            try:
                # Wait for messages from client
                data = await websocket.receive_text()
                message = json.loads(data)
                
                # Handle different message types
                if message.get("type") == "status_update":
                    # Broadcast status update to all connected clients
                    status_message = {
                        "type": "status_update",
                        "user_id": user_id,
                        "status": message.get("status", "online")
                    }
                    
                    # Send to all connected clients
                    for connection in active_connections.values():
                        try:
                            await connection.send_text(json.dumps(status_message))
                        except:
                            # Remove disconnected clients
                            pass
                    
                    logger.info(f"Status update for user {user_id}: {message.get('status')}")
                
            except WebSocketDisconnect:
                break
            except Exception as e:
                logger.error(f"WebSocket error for user {user_id}: {str(e)}")
                break
                
    except Exception as e:
        logger.error(f"WebSocket connection error: {str(e)}")
    finally:
        # Clean up connection
        if user_id in active_connections:
            del active_connections[user_id]
        
        # Notify other clients about disconnection
        disconnect_message = {
            "type": "status_update",
            "user_id": user_id,
            "status": "offline"
        }
        
        for connection in active_connections.values():
            try:
                await connection.send_text(json.dumps(disconnect_message))
            except:
                pass
        
        logger.info(f"WebSocket connection closed for user {user_id}")


async def broadcast_status_update(user_id: int, status: str):
    """Broadcast status update to all connected clients"""
    message = {
        "type": "status_update",
        "user_id": user_id,
        "status": status
    }
    
    for connection in active_connections.values():
        try:
            await connection.send_text(json.dumps(message))
        except:
            # Remove disconnected clients
            pass 