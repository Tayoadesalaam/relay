"""The raw TCP chat server, built directly on asyncio streams (no HTTP, no WebSocket).

One TCP connection = one client. The first message on a connection must be a "join".
"""
import asyncio
import logging
import socket

from app.chat.manager import ChatManager, Client
from app.chat.protocol import FrameDecoder, FrameTooLarge, decode_frame, encode_frame
from app.database import run_db
from app.errors import ChatError
from app.services import users
from app.validation import validate_username

log = logging.getLogger("relay.tcp")

READ_SIZE = 1024  # deliberately small: messages often arrive split or combined, and we handle both
JOIN_TIMEOUT_SECONDS = 30  # a connection that never joins is closed


class TcpChatServer:
    def __init__(self, manager: ChatManager, host: str, port: int):
        self._manager = manager
        self._host = host
        self._port = port
        self._server: asyncio.AbstractServer | None = None
        self._writers: set[asyncio.StreamWriter] = set()

    @property
    def port(self) -> int:
        """The real port, useful when started with port 0 in tests."""
        return self._server.sockets[0].getsockname()[1]

    async def start(self) -> None:
        self._server = await asyncio.start_server(self._handle_connection, self._host, self._port)
        log.info("TCP chat server listening on %s:%s", self._host, self.port)

    async def stop(self) -> None:
        if self._server is None:
            return
        self._server.close()
        for writer in list(self._writers):  # wait_closed() waits for open connections, so close them
            writer.close()
        await self._server.wait_closed()
        log.info("TCP chat server stopped")

    # ---- one connection -------------------------------------------------------

    async def _handle_connection(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        peer = "%s:%s" % writer.get_extra_info("peername")[:2]
        log.info("TCP connection opened from %s", peer)
        self._writers.add(writer)
        _enable_keepalive(writer)

        decoder = FrameDecoder()
        client: Client | None = None
        reason = "closed by client (FIN)"

        try:
            while True:
                timeout = None if client else JOIN_TIMEOUT_SECONDS
                data = await asyncio.wait_for(reader.read(READ_SIZE), timeout)
                if not data:  # empty read = the client sent FIN
                    break
                try:
                    frames = decoder.feed(data)
                except FrameTooLarge:
                    await self._send_error(writer, ChatError("frame_too_large", "Message is too long."))
                    reason = "message too large"
                    break
                for frame in frames:
                    try:
                        client = await self._process(client, frame, writer, peer)
                    except ChatError as error:
                        log.info("Rejected input from %s: %s", peer, error.code)
                        await self._send_error(writer, error)
        except asyncio.TimeoutError:
            await self._send_error(writer, ChatError("join_timeout", "Send a join message first."))
            reason = "no join within %ss" % JOIN_TIMEOUT_SECONDS
        except (ConnectionResetError, BrokenPipeError):
            reason = "connection reset by peer (RST)"
        except Exception:
            log.exception("Unexpected error on connection from %s", peer)
            reason = "server error"
        finally:
            if client:
                await self._manager.leave(client)
            self._writers.discard(writer)
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass
            log.info("TCP connection from %s closed: %s", peer, reason)

    async def _process(self, client: Client | None, frame: bytes, writer, peer: str) -> Client | None:
        """Handle one decoded line. Returns the joined client (or None if not joined yet)."""
        message = decode_frame(frame)

        if client is None:
            if message["type"] != "join":
                raise ChatError("not_joined", 'Send {"type":"join","username":"..."} first.')
            return await self._join(message, writer, peer)

        if message["type"] == "join":
            raise ChatError("already_joined", "You have already joined.")
        await self._manager.handle(client, message)
        return client

    async def _join(self, message: dict, writer: asyncio.StreamWriter, peer: str) -> Client:
        username = validate_username(message.get("username"))
        # Registered usernames belong to web accounts; TCP clients cannot pretend to be them.
        if await run_db(users.is_registered, username):
            raise ChatError("username_reserved", "That username belongs to a registered account.")

        async def send(frame: dict) -> None:
            writer.write(encode_frame(frame))
            await writer.drain()

        async def close() -> None:
            writer.close()

        return await self._manager.join(username, "tcp", peer, send, close)

    @staticmethod
    async def _send_error(writer: asyncio.StreamWriter, error: ChatError) -> None:
        try:
            writer.write(encode_frame(error.as_frame()))
            await writer.drain()
        except Exception:
            pass  # the connection is already gone


def _enable_keepalive(writer: asyncio.StreamWriter) -> None:
    """Ask the OS to probe idle connections so a vanished client is eventually noticed."""
    sock = writer.get_extra_info("socket")
    if sock is not None:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
