# TCP experiments

Helper scripts and commands for the four compulsory investigations and the TCP vs UDP comparison.
Run disruptive tests (netem) only on machines you own. Use test accounts and test messages in
captures, never real passwords or private chats.

Capture on the loopback interface when everything runs on one machine, otherwise on your real
interface (`eth0`, `ens5`, `wlan0`). Start the server first: `uvicorn app.main:app --port 8000` in `backend/`.

## Experiment 1: connection establishment

```bash
sudo tshark -i lo -f "tcp port 9000" -w exp1_handshake.pcapng &
python clients/tcp_client.py --username kemi        # type a message, then /quit
sudo pkill tshark
```

In Wireshark open the file and filter `tcp.flags.syn == 1`. Note the client and server IP
addresses and ports (the client port is chosen by the OS, the server port is 9000), and the
sequence and acknowledgment numbers on SYN, SYN-ACK and ACK.

## Experiment 2: packet loss and retransmission

```bash
sudo tc qdisc add dev lo root netem loss 10%
python experiments/rtt_probe.py --count 100
sudo tc qdisc del dev lo root                        # always remove it afterwards
```

Capture during the test, then filter `tcp.analysis.retransmission || tcp.analysis.fast_retransmission`.
Look at the delay before each retransmission and how the round-trip time spikes.

## Experiment 3: normal vs abrupt termination

```bash
python clients/tcp_client.py --username kemi         # leave with /quit  -> FIN, ACK
python experiments/abrupt_client.py                   # RST
```

Filter `tcp.flags.fin == 1 || tcp.flags.reset == 1`. In `backend/logs/server.log` compare
"closed by client (FIN)" with "connection reset by peer (RST)", and note that other users
get a "left" presence message in both cases.

## Experiment 4: flow control and performance

Run `rtt_probe.py` under two conditions and compare:

```bash
python experiments/rtt_probe.py --count 100                       # baseline
sudo tc qdisc add dev lo root netem delay 100ms                   # condition 2
python experiments/rtt_probe.py --count 100
sudo tc qdisc del dev lo root
```

For throughput use `iperf3 -s` and `iperf3 -c <host>` under the same two conditions. In
Wireshark, add the column `tcp.window_size_value` (or open Statistics > TCP Stream Graphs >
Window Scaling) to see the advertised receive window.

## TCP vs UDP comparison (100 numbered messages)

```bash
# terminal 1                                          # terminal 2
python experiments/numbered_receiver.py --proto udp   python experiments/numbered_sender.py --proto udp
python experiments/numbered_receiver.py --proto tcp   python experiments/numbered_sender.py --proto tcp
```

Run each pair twice: once normally, once with `sudo tc qdisc add dev lo root netem loss 10%`
(remove it afterwards). The receiver prints received count, duplicates, out-of-order count,
missing numbers and latency. Latency compares sender and receiver clocks, so keep both on one machine.
