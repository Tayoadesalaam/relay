# Relay message protocol

Every message is a JSON object with a `"type"`. Text is UTF-8.

## Framing (raw TCP)

TCP delivers a stream of bytes, not messages. One `send()` can arrive as several `recv()` calls and
several sends can arrive as one. Relay marks message boundaries with a newline:

```
{"type":"message","text":"hello"}\n
```

- One message per line, ended by `\n`. JSON escapes newlines inside strings, so a message never
  contains a raw newline.
- The server keeps unfinished bytes in a buffer until the `\n` arrives (`FrameDecoder` in
  `backend/app/chat/protocol.py`), and returns every complete line when several arrive together.
- A message may be at most 4096 bytes. Longer input gets an error and the connection is closed.
- Blank lines are ignored.

Over WebSocket, the browser delivers one message per frame, so no extra framing is needed. The
messages are the same JSON.

## Client to server

| Message | Fields | Notes |
|---|---|---|
| `join` | `username` | TCP only, and must be the first message. 3 to 20 letters, numbers or underscores. Names of registered accounts are reserved for the web app. |
| `message` | `text` | Group chat. 1 to 1000 characters. |
| `dm` | `to`, `text` | Direct message. The recipient must be online. |
| `ping` | `ts` (optional) | Server replies with `pong` and the same `ts`. Used to measure round-trip time. |
| `call_invite` | `to`, `callId`, `sdp` | Web browser asks another web user for an audio call. |
| `call_answer` | `to`, `callId`, `sdp` | Web browser accepts and returns a WebRTC SDP answer. |
| `call_candidate` | `to`, `callId`, `candidate` | WebRTC ICE candidate for NAT traversal. |
| `call_reject` / `call_end` | `to`, `callId` | Decline or terminate an audio call. |

Browser users do not send `join`. They sign in over REST and open `/ws?token=...`.

## Server to client

| Message | Fields |
|---|---|
| `welcome` | `username`, `users` (list of `{username, transport}`) |
| `presence` | `event` (`joined` or `left`), `username`, `users` |
| `message` | `from`, `text`, `ts` (UTC, ISO 8601) |
| `dm` | `from`, `to`, `text`, `ts`. Sent to both people. |
| `pong` | `ts` |
| `error` | `code`, `message` |
| `call_*` | `from`, `to`, `callId`, plus `sdp` or `candidate` where applicable | WebRTC signaling relayed by the server. |

## Errors

Bad input gets an `error` message and the connection stays open, except for `frame_too_large`
and `join_timeout`, which close it.

| Code | Meaning |
|---|---|
| `malformed_json` | Not valid UTF-8 JSON |
| `malformed_message` | Not an object with a string `type` |
| `unknown_type` | Type not recognised |
| `not_joined` / `already_joined` | `join` missing, or sent twice |
| `invalid_username` / `username_taken` / `username_reserved` | Username rejected |
| `invalid_text` | Empty, too long, or not a string |
| `user_offline` / `invalid_recipient` | Direct message target problem |
| `frame_too_large` | Over 4096 bytes. Connection closed. |
| `join_timeout` | No `join` within 30 seconds. Connection closed. |
| `internal_error` | Unexpected server problem (details are in the server log) |

## Example session

```
client -> {"type":"join","username":"kemi"}
server -> {"type":"welcome","username":"kemi","users":[{"username":"kemi","transport":"tcp"}]}
client -> {"type":"message","text":"hello"}
server -> {"type":"message","from":"kemi","text":"hello","ts":"2026-12-02T10:50:12.237328+00:00"}
```
