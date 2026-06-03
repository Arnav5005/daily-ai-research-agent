#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON="$PROJECT_DIR/.venv/bin/python"
mkdir -p "$HOME/.config/systemd/user"

cat > "$HOME/.config/systemd/user/daily-ai-research-agent.service" <<EOF
[Unit]
Description=Local Daily AI Research Agent

[Service]
WorkingDirectory=$PROJECT_DIR
ExecStart=$PYTHON run.py --check-due
EOF

cat > "$HOME/.config/systemd/user/daily-ai-research-agent.timer" <<EOF
[Unit]
Description=Run Daily AI Research Agent at 07:00 Asia/Kolkata and catch missed runs

[Timer]
OnCalendar=*-*-* 07:00:00
Persistent=true
Unit=daily-ai-research-agent.service

[Install]
WantedBy=timers.target
EOF

systemctl --user daemon-reload
systemctl --user enable --now daily-ai-research-agent.timer
echo "Installed user systemd timer: daily-ai-research-agent.timer"
