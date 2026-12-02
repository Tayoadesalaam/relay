"""End-to-end tests against the real TCP server using raw sockets."""
import asyncio
import json

import pytest

from app.chat.manager import ChatManager
from app.chat.protocol import encode_frame
from app.chat.tcp_server import TcpChatServer
from app.database import init_db
from app.services import users


class Conn:
    """A tiny test client: speaks newline-delimited JSON over a raw TCP connection."""

    def __init__(self, reader, writer):
        self.reader, self.writer = reader, writer

    @classmethod
    async def open(cls, port):
        return cls(*await asyncio.open_connection("127.0.0.1", port))

    async def send(self, **message):
        self.writer.write(encode_frame(message))
        await self.writer.drain()

    async def recv(self, timeout=2):
        line = await asyncio.wait_for(self.reader.readline(), timeout)
        return json.loads(line) if line else None

    async def join(self, username):
        await self.send(type="join", username=username)
        welcome = await self.recv()
        assert welcome["type"] == "welcome", welcome
        return welcome

    async def close(self):
        self.writer.close()
        await self.writer.wait_closed()


@pytest.fixture
async def server():
    init_db()
    srv = TcpChatServer(ChatManager(), "127.0.0.1", 0)
    await srv.start()
    yield srv
    await srv.stop()


async def test_join_returns_welcome_with_online_users(server):
    a = await Conn.open(server.port)
    welcome = await a.join("alice")
    assert welcome["users"] == [{"username": "alice", "transport": "tcp"}]
    await a.close()


async def test_three_clients_group_chat(server):
    a, b, c = [await Conn.open(server.port) for _ in range(3)]
    for conn, name in [(a, "alice"), (b, "bob"), (c, "carol")]:
        await conn.join(name)
    await a.recv()  # bob joined
    await a.recv()  # carol joined
    await b.recv()  # carol joined

    await a.send(type="message", text="hello everyone")
    for conn in (a, b, c):
        frame = await conn.recv()
        assert frame["type"] == "message" and frame["from"] == "alice" and frame["text"] == "hello everyone"
    for conn in (a, b, c):
        await conn.close()


async def test_direct_message_only_reaches_two_people(server):
    a, b, c = [await Conn.open(server.port) for _ in range(3)]
    for conn, name in [(a, "alice"), (b, "bob"), (c, "carol")]:
        await conn.join(name)
    await a.recv(), await a.recv(), await b.recv()  # presence frames

    await a.send(type="dm", to="bob", text="secret")
    assert (await a.recv())["type"] == "dm"
    assert (await b.recv())["text"] == "secret"
    with pytest.raises(asyncio.TimeoutError):
        await c.recv(timeout=0.3)
    for conn in (a, b, c):
        await conn.close()


async def test_message_split_into_single_bytes(server):
    a, b = await Conn.open(server.port), await Conn.open(server.port)
    await a.join("alice")
    await b.join("bob")
    await a.recv()  # bob joined

    for byte in encode_frame({"type": "message", "text": "split me"}):
        b.writer.write(bytes([byte]))
        await b.writer.drain()
        await asyncio.sleep(0.001)
    assert (await a.recv())["text"] == "split me"
    await a.close(), await b.close()


async def test_two_messages_in_one_write(server):
    a, b = await Conn.open(server.port), await Conn.open(server.port)
    await a.join("alice")
    await b.join("bob")
    await a.recv()

    b.writer.write(encode_frame({"type": "message", "text": "one"}) + encode_frame({"type": "message", "text": "two"}))
    await b.writer.drain()
    assert [(await a.recv())["text"], (await a.recv())["text"]] == ["one", "two"]
    await a.close(), await b.close()


async def test_malformed_input_does_not_drop_the_connection(server):
    a = await Conn.open(server.port)
    await a.join("alice")
    a.writer.write(b"this is not json\n")
    await a.writer.drain()
    assert (await a.recv())["code"] == "malformed_json"

    await a.send(type="message", text="   ")
    assert (await a.recv())["code"] == "invalid_text"
    await a.send(type="nonsense")
    assert (await a.recv())["code"] == "unknown_type"

    await a.send(type="message", text="still here")  # connection survived all of that
    assert (await a.recv())["text"] == "still here"
    await a.close()


async def test_must_join_first_and_username_rules(server):
    a = await Conn.open(server.port)
    await a.send(type="message", text="hi")
    assert (await a.recv())["code"] == "not_joined"
    await a.send(type="join", username="no spaces!")
    assert (await a.recv())["code"] == "invalid_username"
    await a.join("alice")
    await a.send(type="join", username="alice2")
    assert (await a.recv())["code"] == "already_joined"
    await a.close()


async def test_duplicate_username_is_rejected_ignoring_case(server):
    a, b = await Conn.open(server.port), await Conn.open(server.port)
    await a.join("Alice")
    await b.send(type="join", username="alice")
    assert (await b.recv())["code"] == "username_taken"
    await a.close(), await b.close()


async def test_registered_usernames_are_reserved_for_web_accounts(server):
    from app.database import SessionLocal

    with SessionLocal() as db:
        users.create_user(db, "webuser", "password123")
    a = await Conn.open(server.port)
    await a.send(type="join", username="WebUser")
    assert (await a.recv())["code"] == "username_reserved"
    await a.close()


async def test_oversized_message_closes_the_connection(server):
    a = await Conn.open(server.port)
    await a.join("alice")
    a.writer.write(b"x" * 5000)
    await a.writer.drain()
    assert (await a.recv())["code"] == "frame_too_large"
    assert await a.recv() is None  # server closed the connection
    await a.close()


async def test_disconnect_and_reconnect_while_others_stay_connected(server):
    a, b = await Conn.open(server.port), await Conn.open(server.port)
    await a.join("alice")
    await b.join("bob")
    await a.recv()

    await b.close()  # bob leaves
    left = await a.recv()
    assert left["event"] == "left" and left["users"] == [{"username": "alice", "transport": "tcp"}]

    b2 = await Conn.open(server.port)  # bob reconnects with the same name
    await b2.join("bob")
    assert (await a.recv())["event"] == "joined"
    await a.send(type="message", text="welcome back")
    assert (await b2.recv())["text"] == "welcome back"
    await a.close(), await b2.close()


async def test_abrupt_termination_is_cleaned_up(server):
    a, b = await Conn.open(server.port), await Conn.open(server.port)
    await a.join("alice")
    await b.join("bob")
    await a.recv()

    b.writer.transport.abort()  # drops the connection without a clean close
    left = await a.recv()
    assert left["event"] == "left" and left["username"] == "bob"
    await a.close()


async def test_ping_is_answered(server):
    a = await Conn.open(server.port)
    await a.join("alice")
    await a.send(type="ping", ts=123)
    assert await a.recv() == {"type": "pong", "ts": 123}
    await a.close()
