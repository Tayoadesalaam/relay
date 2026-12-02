# Deploying to AWS EC2

These steps use one small Ubuntu server. The same shape works on Azure or GCP.

## Before you start

- Check the provider's current free-tier rules and what your account includes. They change.
- Create a billing alert (AWS Billing > Budgets) before you launch anything.
- Plan to stop or terminate everything when you are done (see "Clean up").

## 1. Create the server

1. EC2 > Launch instance. Choose Ubuntu 24.04 and the smallest free-tier eligible type. Create a key pair and keep the `.pem` file private.
2. Security group, inbound rules (nothing else):

| Port | Source | Purpose |
|---|---|---|
| 22 (SSH) | Your own IP only | Administration |
| 80, 443 (TCP) | Anywhere | Web app and HTTPS certificate |
| 9000 (TCP) | Anywhere | Raw TCP chat |

3. Optional: point a domain name at the instance's public IP (an Elastic IP keeps it from changing).

## 2. Install

```bash
ssh -i key.pem ubuntu@<public-ip>
sudo apt update && sudo apt install -y python3-venv nodejs npm caddy git
sudo mkdir -p /opt/relay && sudo chown ubuntu /opt/relay
git clone <your-repo-url> /opt/relay && cd /opt/relay

# backend
cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env
python3 -c "import secrets; print(secrets.token_urlsafe(48))"   # paste into SECRET_KEY in .env

# frontend
cd ../frontend && npm ci && npm run build
```

## 3. Run

```bash
sudo cp /opt/relay/deploy/relay.service /etc/systemd/system/
sudo systemctl enable --now relay
sudo cp /opt/relay/deploy/Caddyfile /etc/caddy/Caddyfile      # edit the domain first
sudo systemctl reload caddy
```

- Restart: `sudo systemctl restart relay`
- Stop: `sudo systemctl stop relay`
- Logs: `journalctl -u relay -f` and `backend/logs/server.log`

## 4. Check it

- Web: open `https://<your-domain>` in two browsers, register two users and chat.
- Raw TCP: `python clients/tcp_client.py --host <public-ip> --port 9000 --username kemi`

## TLS

The web app and its WebSocket use HTTPS (`wss`) through Caddy. The raw TCP port is plain TCP:
messages on it are not encrypted. That is deliberate so the packet captures are readable for the
assignment. TCP chat users join with a nickname only, and no passwords cross that port. For
real use you would wrap it in TLS (for example with `asyncio.start_server(ssl=...)`).

## Clean up

Terminate the instance, release any Elastic IP, and delete the key pair and security group if you
no longer need them. Check the billing page the next day to confirm nothing is still running.
