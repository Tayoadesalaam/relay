"""Measure round-trip time to the chat server over raw TCP using its ping message.

    python experiments/rtt_probe.py --host 127.0.0.1 --port 9000 --count 50
"""
import argparse
import json
import socket
import statistics
import time

parser = argparse.ArgumentParser()
parser.add_argument("--host", default="127.0.0.1")
parser.add_argument("--port", type=int, default=9000)
parser.add_argument("--count", type=int, default=50)
parser.add_argument("--username", default="rtt_probe")
args = parser.parse_args()

sock = socket.create_connection((args.host, args.port))
reader = sock.makefile("rb")
sock.sendall(json.dumps({"type": "join", "username": args.username}).encode() + b"\n")
reader.readline()  # welcome

rtts = []
for i in range(args.count):
    start = time.perf_counter()
    sock.sendall(json.dumps({"type": "ping", "ts": i}).encode() + b"\n")
    while json.loads(reader.readline()).get("type") != "pong":
        pass  # skip any chat traffic that arrives meanwhile
    rtts.append((time.perf_counter() - start) * 1000)
    time.sleep(0.05)

print(f"pings   {len(rtts)}")
print(f"rtt ms  min {min(rtts):.2f}  mean {statistics.mean(rtts):.2f}  max {max(rtts):.2f}  stdev {statistics.pstdev(rtts):.2f}")
sock.close()
