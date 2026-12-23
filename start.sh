#!/usr/bin/env bash
set -euo pipefail

# Render single-service launcher for SentinelTrap AI
# 1. Runs FastAPI backend internally on 127.0.0.1:8000
# 2. Runs Streamlit Officer Dashboard publicly on 0.0.0.0:${PORT:-8501}

export BACKEND_URL="http://127.0.0.1:8000"
export PUBLIC_BACKEND_URL="${PUBLIC_BACKEND_URL:-http://127.0.0.1:8000}"
export DB_PATH="${DB_PATH:-/app/data/sentineltrap.db}"
export EXPORTS_DIR="${EXPORTS_DIR:-/app/exports}"
export AUTO_SEED_DEMO_DATA="${AUTO_SEED_DEMO_DATA:-true}"
export ENABLE_LLM_EXTRACTION_FALLBACK="${ENABLE_LLM_EXTRACTION_FALLBACK:-false}"

echo "[SentinelTrap AI] Starting FastAPI backend on 127.0.0.1:8000 ..."
uvicorn backend.main:app --host 127.0.0.1 --port 8000 &
BACKEND_PID=$!

# Ensure background FastAPI stops cleanly when container stops
trap 'kill "${BACKEND_PID}" 2>/dev/null || true' EXIT INT TERM

# Wait for backend health endpoint before starting Streamlit
for i in $(seq 1 30); do
  if python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=2)" 2>/dev/null; then
    echo "[SentinelTrap AI] FastAPI backend is ONLINE."
    break
  fi
  sleep 1
done

RENDER_PORT="${PORT:-8501}"
echo "[SentinelTrap AI] Starting Streamlit Dashboard on 0.0.0.0:${RENDER_PORT} ..."
exec streamlit run dashboard/app.py \
  --server.address 0.0.0.0 \
  --server.port "${RENDER_PORT}" \
  --server.headless true \
  --browser.gatherUsageStats false
