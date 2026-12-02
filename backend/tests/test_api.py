"""REST API and WebSocket tests (no network, uses FastAPI's TestClient)."""
import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def register(client, username, password="password123", **extra):
    return client.post("/api/auth/register", json={"username": username, "password": password, **extra})


def auth(response):
    return {"Authorization": "Bearer " + response.json()["token"]}


def test_register_login_and_profile(client):
    response = register(client, "tayo", display_name="Tayo")
    assert response.status_code == 201
    headers = auth(response)

    assert client.get("/api/me", headers=headers).json()["display_name"] == "Tayo"
    updated = client.patch("/api/me", headers=headers, json={"display_name": "Temitayo", "bio": "Builds things"})
    assert updated.json()["bio"] == "Builds things"

    login = client.post("/api/auth/login", json={"username": "TAYO", "password": "password123"})
    assert login.status_code == 200  # usernames ignore case


def test_bad_logins_and_duplicate_names(client):
    register(client, "dupe_user")
    assert register(client, "Dupe_User").status_code == 409
    assert client.post("/api/auth/login", json={"username": "dupe_user", "password": "wrong-pass"}).status_code == 401
    assert client.get("/api/me").status_code == 401
    assert register(client, "x").status_code == 422  # too short
    assert register(client, "okname", password="short").status_code == 422


def test_change_password(client):
    headers = auth(register(client, "pwuser"))
    body = {"current_password": "nope-nope", "new_password": "brand-new-pass"}
    assert client.post("/api/me/password", headers=headers, json=body).status_code == 400
    body["current_password"] = "password123"
    assert client.post("/api/me/password", headers=headers, json=body).status_code == 204
    assert client.post("/api/auth/login", json={"username": "pwuser", "password": "brand-new-pass"}).status_code == 200


def test_websocket_group_and_direct_messages_with_history(client):
    alice = register(client, "alice_w").json()["token"]
    bob = register(client, "bob_w").json()["token"]

    with client.websocket_connect(f"/ws?token={alice}") as ws_a:
        assert ws_a.receive_json()["type"] == "welcome"
        with client.websocket_connect(f"/ws?token={bob}") as ws_b:
            welcome = ws_b.receive_json()
            assert {u["username"] for u in welcome["users"]} == {"alice_w", "bob_w"}
            assert ws_a.receive_json()["event"] == "joined"

            ws_a.send_json({"type": "message", "text": "hi all"})
            assert ws_a.receive_json()["text"] == "hi all"
            assert ws_b.receive_json()["from"] == "alice_w"

            ws_b.send_json({"type": "dm", "to": "alice_w", "text": "just you"})
            assert ws_b.receive_json()["type"] == "dm"
            assert ws_a.receive_json()["text"] == "just you"

            ws_a.send_text("{{{ broken")  # malformed input is reported, not fatal
            assert ws_a.receive_json()["code"] == "malformed_json"

    headers = {"Authorization": f"Bearer {alice}"}
    group = client.get("/api/messages", headers=headers).json()
    assert any(m["text"] == "hi all" for m in group)
    direct = client.get("/api/messages", headers=headers, params={"peer": "bob_w"}).json()
    assert [m["text"] for m in direct] == ["just you"]


def test_websocket_rejects_bad_token(client):
    with client.websocket_connect("/ws?token=garbage") as ws:
        with pytest.raises(Exception):
            ws.receive_json()


def test_websocket_audio_call_signaling(client):
    alice = register(client, "alice_call").json()["token"]
    bob = register(client, "bob_call").json()["token"]

    with client.websocket_connect(f"/ws?token={alice}") as ws_a:
        ws_a.receive_json()
        with client.websocket_connect(f"/ws?token={bob}") as ws_b:
            ws_b.receive_json()
            ws_a.receive_json()

            ws_a.send_json({
                "type": "call_invite",
                "to": "bob_call",
                "callId": "call-123",
                "sdp": {"type": "offer", "sdp": "test offer"},
            })
            invite = ws_b.receive_json()
            assert invite["type"] == "call_invite"
            assert invite["from"] == "alice_call"
            assert invite["sdp"]["type"] == "offer"

            ws_b.send_json({
                "type": "call_answer",
                "to": "alice_call",
                "callId": "call-123",
                "sdp": {"type": "answer", "sdp": "test answer"},
            })
            answer = ws_a.receive_json()
            assert answer["type"] == "call_answer"
            assert answer["from"] == "bob_call"

            ws_b.send_json({
                "type": "call_candidate",
                "to": "alice_call",
                "callId": "call-123",
                "candidate": {"candidate": "candidate:1 1 UDP 1 127.0.0.1 5000 typ host"},
            })
            assert ws_a.receive_json()["candidate"]["candidate"].startswith("candidate:")
