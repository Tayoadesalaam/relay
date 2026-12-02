"""Shows TCP message framing: one message sent in tiny pieces, and two messages sent in one write.

    python clients/framing_demo.py --host 127.0.0.1 --port 9000

Run it while Wireshark is capturing to see the separate segments. The server should print
exactly two chat messages: "split into single bytes" and "second", and one more: "third".
"""
import argparse
import json
import socket
import time


def frame(message: dict) -> bytes:
    return (json.dumps(message) + "\n").encode()


parser = argparse.ArgumentParser()
parser.add_argument("--host", default="127.0.0.1")
parser.add_argument("--port", type=int, default=9000)
parser.add_argument("--username", default="framing_demo")
args = parser.parse_args()

sock = socket.create_connection((args.host, args.port))
sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)  # send each write as its own segment

sock.sendall(frame({"type": "join", "username": args.username}))

print("1. one message, sent one byte at a time")
for byte in frame({"type": "message", "text": "split into single bytes"}):
    sock.send(bytes([byte]))
    time.sleep(0.02)

print("2. two messages, sent in a single write")
sock.sendall(frame({"type": "message", "text": "second"}) + frame({"type": "message", "text": "third"}))

time.sleep(0.5)
sock.settimeout(1)
received = b""
try:
    while True:
        chunk = sock.recv(4096)
        if not chunk:
            break
        received += chunk
except socket.timeout:
    pass
print("\nServer sent back:")
for line in received.splitlines():
    print("  ", line.decode())
sock.close()
