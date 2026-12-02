"""WebSocket door for the browser. WebSocket itself runs over a TCP connection.

The browser signs in over REST, then opens /ws?token=... . Messages use the same JSON
shapes as the raw TCP protocol, one message per WebSocket frame.
"""
import logging

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from app.chat.protocol import decode_frame
from app.database import run_db
from app.errors import ChatError
from app.security import decode_token
from app.services import users

log = logging.getLogger("relay.ws")
router = APIRouter()

CLOSE_UNAUTHORIZED = 4401
CLOSE_USERNAME_IN_USE = 4409


@router.websocket("/ws")
async def chat_socket(websocket: WebSocket, token: str = Query("")):
    await websocket.accept()
    manager = websocket.app.state.manager

    username = decode_token(token)
    user = await run_db(users.get_by_username, username) if username else None
    if user is None:
        await websocket.close(code=CLOSE_UNAUTHORIZED)
        return

    address = "%s:%s" % (websocket.client.host, websocket.client.port) if websocket.client else "unknown"
    try:
        client = await manager.join(user.username, "web", address, websocket.send_json, websocket.close)
    except ChatError as error:
        await websocket.send_json(error.as_frame())
        await websocket.close(code=CLOSE_USERNAME_IN_USE)
        return

    try:
        while True:
            text = await websocket.receive_text()
            try:
                await manager.handle(client, decode_frame(text.encode()))
            except ChatError as error:
                await websocket.send_json(error.as_frame())
    except WebSocketDisconnect:
        pass
    except Exception:
        log.exception("WebSocket error for %s", user.username)
    finally:
        await manager.leave(client)
