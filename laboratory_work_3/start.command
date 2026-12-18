#!/bin/zsh
set -e

LAB_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_DIR="$(cd "$LAB_DIR/../../../.." && pwd)"

if [[ -f "$LAB_DIR/.env" ]]; then
    set -a
    source "$LAB_DIR/.env"
    set +a
fi

cd "$LAB_DIR/airport_project"
exec "$REPO_DIR/.venv/bin/python" manage.py runserver 127.0.0.1:8003
