"""Command-line chat client over a raw TCP socket. Standard library only.

    python clients/tcp_client.py --host 127.0.0.1 --port 9000 --username kemi

Type a line to message everyone. Other commands:
    /dm <user> <text>   private message
    /ping               measure round-trip time
    /quit               leave
"""
import argparse
import asyncio
import json
import sys
import time


def show(frame: dict) -> None:
    kind = frame.get("type")
    if kind == "welcome":
        names = ", ".join(u["username"] for u in frame["users"])
        print(f"* connected as {frame['username']}. online: {names}")
    elif kind == "presence":
        print(f"* {frame['username']} {frame['event']}")
    elif kind == "message":
        print(f"[{frame['from']}] {frame['text']}")
    elif kind == "dm":
        print(f"[{frame['from']} -> {frame['to']}] {frame['text']}")
    elif kind == "pong":
        print(f"* round trip {(time.perf_counter() - frame['ts']) * 1000:.2f} ms")
    elif kind == "error":
        print(f"! {frame['code']}: {frame['message']}")


async def receive(reader: asyncio.StreamReader) -> None:
    """Read bytes, split them into lines (message framing), and print each message."""
    buffer = b""
    while True:
        data = await reader.read(1024)
        if not data:
            print("* server closed the connection")
            return
        buffer += data
        while b"\n" in buffer:
            line, buffer = buffer.split(b"\n", 1)
            if line.strip():
                show(json.loads(line))


def send(writer: asyncio.StreamWriter, message: dict) -> None:
    writer.write((json.dumps(message) + "\n").encode())


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=9000)
    parser.add_argument("--username", required=True)
    args = parser.parse_args()

    reader, writer = await asyncio.open_connection(args.host, args.port)
    send(writer, {"type": "join", "username": args.username})
    listener = asyncio.create_task(receive(reader))

    loop = asyncio.get_running_loop()
    while not listener.done():
        line = (await loop.run_in_executor(None, sys.stdin.readline)).strip()
        if not line or listener.done():
            if not line and sys.stdin.closed:
                break
            continue
        if line == "/quit":
            break
        if line == "/ping":
            send(writer, {"type": "ping", "ts": time.perf_counter()})
        elif line.startswith("/dm "):
            _, _, rest = line.partition(" ")
            to, _, text = rest.partition(" ")
            send(writer, {"type": "dm", "to": to, "text": text})
        else:
            send(writer, {"type": "message", "text": line})
        await writer.drain()

    writer.close()
    await writer.wait_closed()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, ConnectionError) as error:
        print("*", type(error).__name__)
