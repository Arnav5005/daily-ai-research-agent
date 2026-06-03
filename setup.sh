#!/usr/bin/env bash
set -euo pipefail

python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
mkdir -p data logs

if ! command -v ollama >/dev/null 2>&1; then
  echo "Ollama is not installed. Install it from https://ollama.com/download"
  echo "Then run: ollama pull qwen3:8b"
else
  ollama pull qwen3:8b
fi

cp -n .env.example .env || true
echo "Edit .env with EMAIL_ADDRESS and EMAIL_PASSWORD before running."
