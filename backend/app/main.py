"""Relay: a multi-user chat over raw TCP, with a browser app on top.

Start it with:  uvicorn app.main:app --port 8000
That one process runs the HTTP/WebSocket server (port 8000) and the raw TCP chat server (TCP_PORT).
"""
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api import auth, messages, ws
from app.chat.manager import ChatManager
from app.chat.tcp_server import TcpChatServer
from app.config import settings
from app.database import init_db
from app.logging_config import setup_logging

log = logging.getLogger("relay")


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    init_db()
    app.state.manager = ChatManager()
    tcp_server = TcpChatServer(app.state.manager, settings.tcp_host, settings.tcp_port)
    await tcp_server.start()
    app.state.tcp_server = tcp_server
    yield
    await tcp_server.stop()


app = FastAPI(title="Relay", lifespan=lifespan)
app.include_router(auth.router)
app.include_router(messages.router)
app.include_router(ws.router)


@app.get("/api/health", tags=["system"])
def health():
    return {"status": "ok", "online": len(app.state.manager.online_users())}


def serve_frontend(dist: Path) -> None:
    """Serve the built React app (and its client-side routes) from the same server."""
    if not (dist / "index.html").exists():
        return  # development: Vite serves the frontend instead
    app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            raise HTTPException(status_code=404)
        file = (dist / path).resolve()
        if path and file.is_file() and file.is_relative_to(dist.resolve()):
            return FileResponse(file)
        return FileResponse(dist / "index.html")  # React Router handles the rest


serve_frontend(settings.frontend_dir)
