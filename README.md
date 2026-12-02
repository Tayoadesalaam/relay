# Relay

A multi-user chat built on raw TCP sockets, with a minimal black-and-white web app on top.
Built for the Data Communication and Networking practical (TCP/IP transport layer).

## How it works

```
 browser (React)  --HTTP/WebSocket-->  FastAPI  --+
                                                  +--> ChatManager (who is online, delivery)
 terminal client  -----raw TCP, port 9000-->  TCP server --+
```

One Python process runs both doors. The raw TCP server uses newline-delimited JSON and its own
message framing. The WebSocket door lets the browser join the same chat (WebSocket runs over TCP).
Browser users and terminal users can talk to each other.

- Group chat plus direct messages
- Browser-to-browser audio calls using WebRTC; the server relays SDP and ICE signaling
- Accounts (register, sign in, profile) for the web app. Terminal users join with a nickname.
- Message history in SQLite
- Server connection and error log in `backend/logs/server.log`

## Project layout

```
backend/
  app/
    main.py            app startup, serves the built frontend
    config.py          settings from environment / .env
    api/               REST routes (auth, history) and the WebSocket route
    chat/
      protocol.py      message framing and message shapes
      manager.py       who is online, group and direct delivery
      tcp_server.py    the raw TCP server
    services/          database operations (users, messages)
    models.py, database.py, security.py, validation.py, schemas.py
  tests/               framing, TCP server and API tests
frontend/src/
  pages/               sign in / register, chat, profile
  components/          sidebar, message list, composer, ...
  hooks/useChat.js     WebSocket connection and chat state
  styles/              design tokens and screen styles
clients/               terminal TCP client, framing demo
experiments/           TCP investigations and TCP vs UDP scripts
docs/                  PROTOCOL.md, DEPLOY.md
deploy/                Caddyfile, systemd service
```

## Run it (development)

Needs Python 3.11+ and Node 20+.

```bash
# terminal 1: backend (HTTP on 8000, raw TCP on 9000)
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000

# terminal 2: frontend (http://localhost:5173)
cd frontend
npm install
npm run dev
```

Open http://localhost:5173, create two accounts in two browsers, and chat.

Join from a terminal as well:

```bash
python clients/tcp_client.py --username kemi
```

## Run it (single server)

```bash
cd frontend && npm install && npm run build      # creates frontend/dist
cd ../backend && uvicorn app.main:app --port 8000
```

FastAPI serves the built app at http://localhost:8000.

## Tests

```bash
cd backend && pytest
```

Covers message framing (split, combined, oversized, malformed), the TCP server with several
clients, reconnects and abrupt disconnects, and the REST and WebSocket API.

## More

- Message format: `docs/PROTOCOL.md`
- Wireshark and netem experiments, TCP vs UDP: `experiments/README.md`
- Cloud deployment: `docs/DEPLOY.md`

Never commit `.env`, databases or logs. They are in `.gitignore`.

## Audio calls

Audio calls are direct Web-to-Web calls. The FastAPI WebSocket is used only to signal call setup:
offer/answer SDP and ICE candidates. Microphone media travels peer-to-peer using WebRTC, not through
the TCP or WebSocket servers. A public TURN relay is not configured; calls on networks that block
direct UDP may fail. This is intentional for the local/deployment baseline, while a TURN service
can be added as a deployment hardening step.
