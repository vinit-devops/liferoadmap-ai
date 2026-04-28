#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 1 ]]; then
  echo "Usage: ./deploy.sh <ec2-host>"
  exit 1
fi

HOST="$1"
REMOTE_DIR="/opt/lifemap"

rsync -az --delete \
  --exclude ".git" \
  --exclude ".venv" \
  --exclude "__pycache__" \
  --exclude ".dart_tool" \
  --exclude "build" \
  ./ "ubuntu@${HOST}:${REMOTE_DIR}"

ssh "ubuntu@${HOST}" "cd ${REMOTE_DIR}/backend && python3 -m venv .venv && . .venv/bin/activate && pip install -U pip && pip install ."
ssh "ubuntu@${HOST}" "sudo systemctl daemon-reload && sudo systemctl restart lifemap-backend && sudo systemctl status lifemap-backend --no-pager"
