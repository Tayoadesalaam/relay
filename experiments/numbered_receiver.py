"""Receive numbered messages over TCP or UDP and report what arrived.

    python experiments/numbered_receiver.py --proto udp --port 9100 --count 100

Latency = receive time minus the sender's timestamp, so it is only meaningful when the sender
and receiver share a clock (same machine, or clocks synchronised).
"""
import argparse
import json
import socket
import statistics
import time

parser = argparse.ArgumentParser()
parser.add_argument("--proto", choices=["tcp", "udp"], required=True)
parser.add_argument("--host", default="0.0.0.0")
parser.add_argument("--port", type=int, default=9100)
parser.add_argument("--count", type=int, default=100, help="messages expected")
parser.add_argument("--idle", type=float, default=5, help="stop after this many silent seconds")
args = parser.parse_args()

received = []  # (seq, latency_seconds) in arrival order


def record(line: bytes) -> None:
    if line.strip():
        message = json.loads(line)
        received.append((message["seq"], time.time() - message["sent"]))


if args.proto == "udp":
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((args.host, args.port))
    sock.settimeout(args.idle)
    print(f"listening on UDP {args.port}")
    try:
        while len(received) < args.count:
            data, _ = sock.recvfrom(4096)  # one datagram = one message, no framing needed
            record(data)
    except socket.timeout:
        pass
else:
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((args.host, args.port))
    server.listen(1)
    print(f"listening on TCP {args.port}")
    conn, _ = server.accept()
    conn.settimeout(args.idle)
    buffer = b""  # TCP is a byte stream, so we must find message boundaries ourselves
    try:
        while len(received) < args.count:
            data = conn.recv(4096)
            if not data:
                break
            buffer += data
            while b"\n" in buffer:
                line, buffer = buffer.split(b"\n", 1)
                record(line)
    except socket.timeout:
        pass

seqs = [seq for seq, _ in received]
latencies = [latency * 1000 for _, latency in received]
out_of_order = sum(1 for earlier, later in zip(seqs, seqs[1:]) if later < earlier)
missing = sorted(set(range(1, args.count + 1)) - set(seqs))

print(f"\nprotocol         {args.proto.upper()}")
print(f"expected         {args.count}")
print(f"received         {len(seqs)}")
print(f"duplicates       {len(seqs) - len(set(seqs))}")
print(f"out of order     {out_of_order}")
print(f"missing          {len(missing)} {missing[:20]}{' ...' if len(missing) > 20 else ''}")
if latencies:
    print(f"latency ms       min {min(latencies):.2f}  mean {statistics.mean(latencies):.2f}  max {max(latencies):.2f}")
