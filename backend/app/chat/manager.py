"""The shared chat core. TCP clients and WebSocket clients both plug into this.

It knows who is online and delivers messages. It does not know how bytes reach a client:
each client brings its own `send` and `close` functions.
"""
import asyncio
import logging
from dataclasses import dataclass
from typing import Awaitable, Callable

from app.chat.protocol import message_frame
from app.database import run_db
from app.errors import ChatError
from app.services import messages
from app.timeutil import to_iso, utc_now
from app.validation import validate_text

log = logging.getLogger("relay.chat")

SEND_TIMEOUT_SECONDS = 5  # a client that cannot accept data this long is dropped


@dataclass(eq=False)
class Client:
    username: str
    transport: str  # "tcp" or "web"
    address: str
    send: Callable[[dict], Awaitable[None]]
    close: Callable[[], Awaitable[None]]


class ChatManager:
    def __init__(self):
        # Keyed by lower-case username so "Tayo" and "tayo" are the same person.
        self._clients: dict[str, Client] = {}

    def online_users(self) -> list[dict]:
        users = [{"username": c.username, "transport": c.transport} for c in self._clients.values()]
        return sorted(users, key=lambda u: u["username"].lower())

    # ---- connection lifecycle -------------------------------------------------

    async def join(self, username, transport, address, send, close) -> Client:
        key = username.casefold()
        if key in self._clients:
            raise ChatError("username_taken", "That username is already online.")
        client = Client(username, transport, address, send, close)
        self._clients[key] = client
        log.info("%s joined via %s from %s (%d online)", username, transport, address, len(self._clients))

        await self._send(client, {"type": "welcome", "username": username, "users": self.online_users()})
        await self._broadcast(self._presence("joined", username), exclude=client)
        return client

    async def leave(self, client: Client) -> None:
        """Safe to call more than once."""
        if self._clients.get(client.username.casefold()) is not client:
            return
        del self._clients[client.username.casefold()]
        log.info("%s left (%d online)", client.username, len(self._clients))
        await self._broadcast(self._presence("left", client.username))

    # ---- incoming messages ----------------------------------------------------

    async def handle(self, client: Client, message: dict) -> None:
        """Process one message from a joined client. Raises ChatError for bad input."""
        kind = message.get("type")
        try:
            if kind == "message":
                await self._group_message(client, message)
            elif kind == "dm":
                await self._direct_message(client, message)
            elif kind in {"call_invite", "call_answer", "call_candidate", "call_reject", "call_end"}:
                await self._call_signal(client, message)
            elif kind == "ping":
                await self._send(client, {"type": "pong", "ts": message.get("ts")})
            else:
                raise ChatError("unknown_type", f'Unknown message type "{kind}".')
        except ChatError:
            raise
        except Exception:
            log.exception("Unexpected error handling %s from %s", kind, client.username)
            raise ChatError("internal_error", "Something went wrong on the server.")

    async def _group_message(self, client: Client, message: dict) -> None:
        text = validate_text(message.get("text"))
        now = utc_now()
        await run_db(messages.save_message, client.username, None, text, now)
        await self._broadcast(message_frame(client.username, text, to_iso(now)))

    async def _direct_message(self, client: Client, message: dict) -> None:
        text = validate_text(message.get("text"))
        recipient = self._clients.get(str(message.get("to", "")).casefold())
        if recipient is None:
            raise ChatError("user_offline", "That user is not online.")
        if recipient is client:
            raise ChatError("invalid_recipient", "You cannot message yourself.")
        now = utc_now()
        await run_db(messages.save_message, client.username, recipient.username, text, now)
        frame = message_frame(client.username, text, to_iso(now), recipient.username)
        await asyncio.gather(self._send(recipient, frame), self._send(client, frame))

    async def _call_signal(self, client: Client, message: dict) -> None:
        recipient = self._clients.get(str(message.get("to", "")).casefold())
        if recipient is None:
            raise ChatError("user_offline", "That user is not online.")
        if recipient is client:
            raise ChatError("invalid_recipient", "You cannot call yourself.")
        if recipient.transport != "web":
            raise ChatError("call_not_supported", "That user is connected through a client that cannot receive audio calls.")

        call_id = message.get("callId")
        if not isinstance(call_id, str) or not call_id or len(call_id) > 64:
            raise ChatError("invalid_call", "Call ID is missing or invalid.")

        kind = message["type"]
        frame = {"type": kind, "from": client.username, "to": recipient.username, "callId": call_id}

        if kind in {"call_invite", "call_answer"}:
            sdp = message.get("sdp")
            if not isinstance(sdp, dict) or sdp.get("type") not in {"offer", "answer"} or not isinstance(sdp.get("sdp"), str):
                raise ChatError("invalid_call", "The call signaling payload is invalid.")
            frame["sdp"] = sdp
        elif kind == "call_candidate":
            candidate = message.get("candidate")
            if not isinstance(candidate, dict) or not isinstance(candidate.get("candidate"), str):
                raise ChatError("invalid_call", "The ICE candidate payload is invalid.")
            frame["candidate"] = candidate

        await self._send(recipient, frame)

    # ---- delivery -------------------------------------------------------------

    def _presence(self, event: str, username: str) -> dict:
        """Tells everyone who joined or left, plus the full online list so clients never drift."""
        return {"type": "presence", "event": event, "username": username, "users": self.online_users()}

    async def _broadcast(self, frame: dict, exclude: Client | None = None) -> None:
        targets = [c for c in list(self._clients.values()) if c is not exclude]
        await asyncio.gather(*(self._send(c, frame) for c in targets))

    async def _send(self, client: Client, frame: dict) -> None:
        """Send without ever raising. A client that fails or stalls is closed, and its own
        connection handler then notices and calls leave()."""
        try:
            await asyncio.wait_for(client.send(frame), SEND_TIMEOUT_SECONDS)
        except Exception as error:
            log.warning("Send to %s failed (%s); closing connection", client.username, type(error).__name__)
            try:
                await client.close()
            except Exception:
                pass
