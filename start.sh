#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

if [ ! -x ".venv/bin/python" ]; then
  echo "[erro] Ambiente virtual .venv não encontrado. Crie com: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt"
  exit 1
fi

if [ ! -d "frontend/node_modules" ]; then
  echo "[info] Instalando dependências do frontend (npm install)..."
  npm --prefix frontend install
fi

cleanup() {
  echo ""
  echo "Encerrando backend e frontend..."
  [ -n "${BACKEND_PID:-}" ] && kill "$BACKEND_PID" 2>/dev/null || true
  [ -n "${FRONTEND_PID:-}" ] && kill "$FRONTEND_PID" 2>/dev/null || true
}
trap cleanup INT TERM EXIT

echo "Subindo Backend FastAPI em http://localhost:8000 ..."
.venv/bin/uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!

echo "Subindo Frontend React (Vite) em http://localhost:5173 ..."
npm --prefix frontend run dev -- --host &
FRONTEND_PID=$!

echo ""
echo "Aplicação pronta:"
echo "  - Dashboard : http://localhost:5173"
echo "  - API Docs  : http://localhost:8000/docs"
echo "Pressione Ctrl+C para encerrar ambos os serviços."
echo ""

wait
