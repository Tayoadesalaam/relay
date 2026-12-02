"""Message framing: the part of the protocol TCP does not give us for free."""
import pytest

from app.chat.protocol import FrameDecoder, FrameTooLarge, decode_frame, encode_frame
from app.errors import ChatError


def test_one_message_in_one_read():
    assert FrameDecoder().feed(b'{"type":"ping"}\n') == [b'{"type":"ping"}']


def test_message_split_across_reads():
    decoder = FrameDecoder()
    assert decoder.feed(b'{"type":"mes') == []
    assert decoder.feed(b'sage","text":"hi"}') == []
    assert decoder.feed(b"\n") == [b'{"type":"message","text":"hi"}']


def test_several_messages_in_one_read():
    frames = FrameDecoder().feed(b'{"a":1}\n{"b":2}\n{"c":')
    assert frames == [b'{"a":1}', b'{"b":2}']


def test_leftover_bytes_are_kept_for_the_next_read():
    decoder = FrameDecoder()
    decoder.feed(b'{"a":1}\n{"b":')
    assert decoder.feed(b"2}\n") == [b'{"b":2}']


def test_byte_by_byte():
    decoder = FrameDecoder()
    frames = []
    for byte in b'{"x":1}\n{"y":2}\n':
        frames += decoder.feed(bytes([byte]))
    assert frames == [b'{"x":1}', b'{"y":2}']


def test_blank_lines_are_ignored():
    assert FrameDecoder().feed(b"\n\r\n{}\n") == [b"{}"]


def test_oversized_message_is_rejected():
    with pytest.raises(FrameTooLarge):
        FrameDecoder(max_frame_bytes=10).feed(b"x" * 11)
    with pytest.raises(FrameTooLarge):
        FrameDecoder(max_frame_bytes=10).feed(b"x" * 11 + b"\n")


def test_encode_then_decode_round_trip():
    message = {"type": "message", "text": "line one\nline two, café ✓"}
    wire = encode_frame(message)
    assert wire.count(b"\n") == 1 and wire.endswith(b"\n")  # newlines in text are escaped
    assert decode_frame(wire.rstrip(b"\n")) == message


@pytest.mark.parametrize(
    "bad, code",
    [
        (b"not json", "malformed_json"),
        (b"\xff\xfe", "malformed_json"),
        (b"[1,2,3]", "malformed_message"),
        (b'{"no_type":true}', "malformed_message"),
        (b'{"type":5}', "malformed_message"),
    ],
)
def test_malformed_messages_raise_chat_error(bad, code):
    with pytest.raises(ChatError) as caught:
        decode_frame(bad)
    assert caught.value.code == code
