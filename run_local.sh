#!/usr/bin/env bash
# Convenience wrapper to mirror `project_setup.sh` but focused on running the API locally.
# - Ensures a Python virtualenv exists (reuses logic from project_setup.sh)
# - Installs requirements if missing
# - Loads `.env` (falling back to `.env.example` if needed)
# - Starts uvicorn with auto-reload

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

say() { printf "\033[1;34m[LOCAL]\033[0m %s\n" "$*"; }
warn() { printf "\033[1;33m[WARN ]\033[0m %s\n" "$*"; }
err() { printf "\033[1;31m[ERROR]\033[0m %s\n" "$*"; }

lc() { printf '%s' "$1" | tr '[:upper:]' '[:lower:]'; }

ensure_venv() {
  if [[ -d .venv ]]; then
    say "Using existing virtualenv at .venv"
    return
  fi
  say "Creating Python virtualenv at .venv"
  local pybin
  if command -v python3.11 >/dev/null 2>&1; then
    pybin="$(command -v python3.11)"
  elif command -v python3 >/dev/null 2>&1; then
    pybin="$(command -v python3)"
  else
    err "python3 interpreter not found on PATH"
    exit 1
  fi
  "$pybin" -m venv .venv
}

ensure_requirements() {
  # shellcheck disable=SC1091
  source .venv/bin/activate
  if [[ ! -f .venv/.requirements-installed ]] || [[ requirements.txt -nt .venv/.requirements-installed ]]; then
    say "Installing Python requirements"
    python -m pip install -U pip >/dev/null
    pip install -r requirements.txt >/dev/null
    touch .venv/.requirements-installed
  else
    say "Requirements already installed (skip)"
  fi
}

ensure_env() {
  if [[ ! -f .env ]]; then
    warn ".env not found; copying from .env.example"
    if [[ -f .env.example ]]; then
      cp .env.example .env
      warn "Review .env and update values (defaults copied from example)."
    else
      err ".env missing and .env.example not found; cannot proceed."
      exit 1
    fi
  fi
}

load_env() {
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
}

ensure_frontend_env() {
  if ! command -v npm >/dev/null 2>&1; then
    err "npm not found on PATH. Install Node.js (>=18) to run the frontend."
    exit 1
  fi
  if [[ ! -f front_end/.env.local ]]; then
    warn "front_end/.env.local not found; copying from .env.local.example"
    if [[ -f front_end/.env.local.example ]]; then
      cp front_end/.env.local.example front_end/.env.local
      warn "Update front_end/.env.local with your Firebase & API configuration."
    else
      err "front_end/.env.local missing and front_end/.env.local.example not found."
      exit 1
    fi
  fi
}

ensure_frontend_deps() {
  pushd front_end >/dev/null
  local marker=".deps-installed"
  if [[ ! -f $marker ]] || [[ package.json -nt $marker ]] || [[ package-lock.json -nt $marker ]]; then
    say "Installing frontend dependencies (npm install)"
    npm install
    touch "$marker"
  else
    say "Frontend dependencies already installed (skip)"
  fi
  popd >/dev/null
}

start_backend_foreground() {
  ensure_venv
  ensure_requirements
  ensure_env
  load_env
  say "Starting backend at http://localhost:8000 (Ctrl+C to stop)"
  # shellcheck disable=SC1091
  source .venv/bin/activate
  exec uvicorn app.main:app --reload
}

start_frontend_foreground() {
  ensure_frontend_env
  ensure_frontend_deps
  say "Starting frontend at http://localhost:3000 (Ctrl+C to stop)"
  cd front_end
  exec npm run dev
}

start_both() {
  ensure_venv
  ensure_requirements
  ensure_env
  load_env
  ensure_frontend_env
  ensure_frontend_deps

  cleanup() {
    if [[ -n "${BACKEND_PID:-}" ]] && ps -p "$BACKEND_PID" >/dev/null 2>&1; then
      say "Stopping backend (PID $BACKEND_PID)"
      kill "$BACKEND_PID" >/dev/null 2>&1 || true
      wait "$BACKEND_PID" 2>/dev/null || true
    fi
  }
  trap cleanup EXIT INT TERM

  # shellcheck disable=SC1091
  source .venv/bin/activate
  say "Starting backend in background on http://localhost:8000"
  uvicorn app.main:app --reload &
  BACKEND_PID=$!

  say "Starting frontend at http://localhost:3000"
  cd front_end
  npm run dev
}

prompt_choice() {
  echo "Select what to run:"
  echo "  1) Backend only (FastAPI at http://localhost:8000)"
  echo "  2) Frontend only (Next.js at http://localhost:3000)"
  echo "  3) Both frontend and backend"
  echo
  read -r -p "Choice [1]: " choice
  choice="${choice:-1}"
  case "$choice" in
    1) start_backend_foreground ;;
    2) start_frontend_foreground ;;
    3) start_both ;;
    *) warn "Invalid choice: $choice"; prompt_choice ;;
  esac
}

prompt_choice "$@"
