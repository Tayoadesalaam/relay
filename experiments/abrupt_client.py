"""Join the chat, then die abruptly so the server sees a TCP reset (RST) instead of a normal FIN.

    python experiments/abrupt_client.py --username abrupt

A normal disconnect (close, or /quit in the CLI client) sends FIN. Setting SO_LINGER to zero
makes close() send RST immediately. Compare the two in Wireshark and in logs/server.log.
"""
import argparse
import json
import socket
import struct
import time

parser = argparse.ArgumentParser()
parser.add_argument("--host", default="127.0.0.1")
parser.add_argument("--port", type=int, default=9000)
parser.add_argument("--username", default="abrupt")
args = parser.parse_args()

sock = socket.create_connection((args.host, args.port))
sock.sendall(json.dumps({"type": "join", "username": args.username}).encode() + b"\n")
time.sleep(1)
sock.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
sock.close()
print("closed with RST")
