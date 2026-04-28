# LifeMap AI Deployment Guide (EC2)

This guide deploys the current monorepo to a single Ubuntu EC2 instance using:

- `systemd` for backend process management
- `nginx` as reverse proxy
- `certbot` for HTTPS

It includes a one-shot bootstrap script and manual verification steps.

## Prerequisites

- AWS EC2 instance (Ubuntu 22.04 recommended)
- Security Group inbound rules:
  - `22` from your IP only
  - `80` from `0.0.0.0/0`
  - `443` from `0.0.0.0/0`
- DNS A record pointing your API domain to EC2 public IP
- Local files ready:
  - repo path (this project root)
  - `.env` file
  - Firebase service account JSON (Admin SDK key)

## One-Shot Bootstrap Script

Create `bootstrap-ec2.sh` locally with:

```bash
#!/usr/bin/env bash
set -euo pipefail

# ---------- REQUIRED INPUTS ----------
EC2_HOST="${1:-}"                    # e.g. ubuntu@ec2-xx-xx-xx-xx.ap-south-1.compute.amazonaws.com
DOMAIN="${2:-}"                      # e.g. api.yourdomain.com
LOCAL_REPO_PATH="${3:-$PWD}"         # path to your apps repo root
LOCAL_ENV_PATH="${4:-$LOCAL_REPO_PATH/.env}"   # your local env file
LOCAL_FIREBASE_JSON="${5:-}"         # path to firebase service account json

if [[ -z "$EC2_HOST" || -z "$DOMAIN" || -z "$LOCAL_FIREBASE_JSON" ]]; then
  echo "Usage: ./bootstrap-ec2.sh <ubuntu@host> <domain> <repo_path> <env_path> <firebase_service_account_json>"
  exit 1
fi

echo "==> Syncing repo to EC2"
rsync -az --delete \
  --exclude ".git" \
  --exclude ".venv" \
  --exclude "__pycache__" \
  --exclude ".dart_tool" \
  --exclude "build" \
  "$LOCAL_REPO_PATH/" "$EC2_HOST:/opt/lifemap"

echo "==> Uploading env + firebase key"
scp "$LOCAL_ENV_PATH" "$EC2_HOST:/tmp/lifemap.env"
scp "$LOCAL_FIREBASE_JSON" "$EC2_HOST:/tmp/firebase-service-account.json"

echo "==> Running remote setup"
ssh "$EC2_HOST" "bash -s" <<'REMOTE_SCRIPT'
set -euo pipefail

sudo apt update
sudo apt install -y nginx python3.10 python3.10-venv python3-pip certbot python3-certbot-nginx

sudo mkdir -p /etc/lifemap /etc/lifemap/keys
sudo mv /tmp/lifemap.env /etc/lifemap/env
sudo mv /tmp/firebase-service-account.json /etc/lifemap/keys/firebase-service-account.json
sudo chmod 600 /etc/lifemap/keys/firebase-service-account.json

# Ensure FIREBASE_CONFIG points to server path
if grep -q '^FIREBASE_CONFIG=' /etc/lifemap/env; then
  sudo sed -i '' 's|^FIREBASE_CONFIG=.*|FIREBASE_CONFIG=/etc/lifemap/keys/firebase-service-account.json|' /etc/lifemap/env || \
  sudo sed -i 's|^FIREBASE_CONFIG=.*|FIREBASE_CONFIG=/etc/lifemap/keys/firebase-service-account.json|' /etc/lifemap/env
else
  echo 'FIREBASE_CONFIG=/etc/lifemap/keys/firebase-service-account.json' | sudo tee -a /etc/lifemap/env >/dev/null
fi

cd /opt/lifemap/backend
python3.10 -m venv .venv
. .venv/bin/activate
pip install -U pip

# Current repo packaging has setuptools discovery conflict; install runtime deps directly.
pip install fastapi "uvicorn[standard]" "sqlalchemy[asyncio]" asyncpg alembic pydantic pydantic-settings \
  python-dotenv structlog httpx websockets openai anthropic deepgram-sdk elevenlabs firebase-admin \
  "python-jose[cryptography]" boto3 orjson tenacity jsonschema greenlet

# systemd service
sudo cp /opt/lifemap/infra/systemd/lifemap-backend.service /etc/systemd/system/lifemap-backend.service
sudo systemctl daemon-reload
sudo systemctl enable lifemap-backend
sudo systemctl restart lifemap-backend

# nginx
sudo cp /opt/lifemap/infra/nginx/lifemap.conf /etc/nginx/sites-available/lifemap
sudo ln -sf /etc/nginx/sites-available/lifemap /etc/nginx/sites-enabled/lifemap
sudo nginx -t
sudo systemctl restart nginx

echo "Remote setup complete."
REMOTE_SCRIPT

# Set domain in nginx config
ssh "$EC2_HOST" "sudo sed -i '' 's/server_name _;/server_name $DOMAIN;/' /etc/nginx/sites-available/lifemap || sudo sed -i 's/server_name _;/server_name $DOMAIN;/' /etc/nginx/sites-available/lifemap; sudo nginx -t; sudo systemctl restart nginx"

echo "==> Attempting certbot"
ssh "$EC2_HOST" "sudo certbot --nginx -d $DOMAIN --non-interactive --agree-tos -m admin@$DOMAIN --redirect || true"

echo "==> Health check"
curl -sS "https://$DOMAIN/health" || curl -sS "http://$DOMAIN/health"
```

## Run Script

```bash
chmod +x bootstrap-ec2.sh
./bootstrap-ec2.sh \
  "ubuntu@<EC2_PUBLIC_DNS_OR_IP>" \
  "api.yourdomain.com" \
  "/Users/vinitkumar/personal-repos/apps" \
  "/Users/vinitkumar/personal-repos/apps/.env" \
  "/absolute/path/to/firebase-service-account.json"
```

## Post-Deployment Verification

```bash
curl https://api.yourdomain.com/health
curl -I https://api.yourdomain.com/docs
```

Check backend logs:

```bash
ssh ubuntu@<EC2_PUBLIC_DNS_OR_IP> "journalctl -u lifemap-backend -n 150 --no-pager"
```

## Required `.env` Notes

Make sure these are valid before deploy:

- `DATABASE_URL` points to production DB (not localhost)
- `FIREBASE_CONFIG` can be any placeholder locally; script rewrites it on server
- For production voice audio:
  - `AUDIO_STORAGE_MODE=s3`
  - `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`
  - `S3_BUCKET`, `CLOUDFRONT_DOMAIN`

For temporary no-AWS testing:

- `AUDIO_STORAGE_MODE=local`
- `LOCAL_AUDIO_BASE_URL=https://api.yourdomain.com`
- `LOCAL_AUDIO_DIR=local-audio-cache`

## Troubleshooting

- Backend not starting:
  - `sudo systemctl status lifemap-backend --no-pager`
  - `journalctl -u lifemap-backend -f`
- HTTPS failed:
  - confirm DNS resolves to EC2 and ports 80/443 are open, then rerun certbot
- `pip install .` failure:
  - expected currently due package discovery; script uses direct dependency install
