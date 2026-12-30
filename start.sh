#!/usr/bin/env bash
set -e

cd "$(dirname "$0")"

if [ ! -f ".env" ] && [ -f ".env.example" ]; then
  cp .env.example .env
  echo "Created .env from .env.example (defaulting to AI_PROVIDER=mock)"
fi

if [ ! -d ".venv" ]; then
  python3 -m venv .venv
  .venv/bin/pip install -r requirements.txt
fi

.venv/bin/alembic upgrade head
exec .venv/bin/uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
