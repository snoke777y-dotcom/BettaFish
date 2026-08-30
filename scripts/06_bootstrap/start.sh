#!/usr/bin/env bash
# Cross-platform bootstrap (macOS / Linux).
# Stdio UTF-8 only — do not enable Python UTF-8 mode (PYTHONUTF8).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

export PYTHONIOENCODING=utf-8
export PYTHONUNBUFFERED=1
unset PYTHONUTF8 || true

if [[ -x "$ROOT/.venv/bin/python" ]]; then
  PY="$ROOT/.venv/bin/python"
elif command -v python3 >/dev/null 2>&1; then
  PY="$(command -v python3)"
else
  PY="${PYTHON:-python}"
fi

exec "$PY" "$ROOT/scripts/06_bootstrap/start.py" "$@"
