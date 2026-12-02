"""Send numbered messages over TCP or UDP, for the TCP vs UDP comparison.

    python experiments/numbered_sender.py --proto udp --port 9100 --count 100
"""
import argparse
import json
import socket
import time

parser = argparse.ArgumentParser()
parser.add_argument("--proto", choices=["tcp", "udp"], required=True)
parser.add_argument("--host", default="127.0.0.1")
parser.add_argument("--port", type=int, default=9100)
parser.add_argument("--count", type=int, default=100)
parser.add_argument("--interval", type=float, default=0.02, help="seconds between messages")
args = parser.parse_args()

if args.proto == "tcp":
    sock = socket.create_connection((args.host, args.port))
else:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

for seq in range(1, args.count + 1):
    payload = json.dumps({"seq": seq, "sent": time.time()}).encode() + b"\n"
    if args.proto == "tcp":
        sock.sendall(payload)
    else:
        sock.sendto(payload, (args.host, args.port))
    time.sleep(args.interval)

sock.close()
print(f"sent {args.count} {args.proto.upper()} messages")
