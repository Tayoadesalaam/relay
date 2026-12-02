"""The chat wire protocol: newline-delimited JSON ("NDJSON") over TCP.

TCP is a stream of bytes with no message boundaries. One send() on the client can arrive as
several recv()s, and several send()s can arrive as one. To tell messages apart, every message
is one line of JSON ended by "\\n". `FrameDecoder` turns the raw byte stream back into messages.

The same JSON messages are used over WebSocket, where the browser delivers one message per
frame and no extra framing is needed. See docs/PROTOCOL.md.
"""
import json

from app.errors import ChatError

MAX_FRAME_BYTES = 4096  # longest allowed message line, including JSON syntax


class FrameTooLarge(Exception):
    """A single message grew past MAX_FRAME_BYTES without ending."""


class FrameDecoder:
    """Collects bytes as they arrive and hands back complete lines.

    Partial data stays in the buffer until the rest arrives, so a message split across
    several reads is still decoded once, and several messages in one read are all returned.
    """

    def __init__(self, max_frame_bytes: int = MAX_FRAME_BYTES):
        self._buffer = bytearray()
        self._max = max_frame_bytes

    def feed(self, data: bytes) -> list[bytes]:
        self._buffer.extend(data)
        frames = []
        while True:
            end = self._buffer.find(b"\n")
            if end == -1:
                break
            frame = bytes(self._buffer[:end])
            del self._buffer[: end + 1]
            if len(frame) > self._max:
                raise FrameTooLarge()
            if frame.strip():  # ignore blank lines
                frames.append(frame)
        if len(self._buffer) > self._max:  # no newline yet and already too long
            raise FrameTooLarge()
        return frames


def encode_frame(message: dict) -> bytes:
    """One message as one line. json.dumps escapes newlines inside strings, so the line is safe."""
    return (json.dumps(message, ensure_ascii=False, separators=(",", ":")) + "\n").encode()


def decode_frame(frame: bytes) -> dict:
    """Parse one message. Raises ChatError (never anything else) for bad input."""
    if len(frame) > MAX_FRAME_BYTES:
        raise ChatError("frame_too_large", f"Message is longer than {MAX_FRAME_BYTES} bytes.")
    try:
        message = json.loads(frame.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ChatError("malformed_json", "Message is not valid UTF-8 JSON.")
    if not isinstance(message, dict) or not isinstance(message.get("type"), str):
        raise ChatError("malformed_message", 'Message must be a JSON object with a string "type".')
    return message


def message_frame(sender: str, text: str, ts: str, recipient: str | None = None) -> dict:
    """The shape of a chat message, used for live delivery and for saved history."""
    if recipient is None:
        return {"type": "message", "from": sender, "text": text, "ts": ts}
    return {"type": "dm", "from": sender, "to": recipient, "text": text, "ts": ts}
