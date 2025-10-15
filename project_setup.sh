#!/usr/bin/env bash
# One-time setup and optional deploy helper for the GenHealth API.
# - Creates a Python venv and installs requirements
# - Helps you generate a .env file (local run)
# - Optionally deploys to Cloud Run and configures Firebase Hosting
#
# Usage:
#   chmod +x project_setup.sh
#   ./project_setup.sh

set -euo pipefail

say() { printf "\033[1;34m[SETUP]\033[0m %s\n" "$*"; }
warn() { printf "\033[1;33m[WARN ]\033[0m %s\n" "$*"; }
err() { printf "\033[1;31m[ERROR]\033[0m %s\n" "$*"; }

need() { command -v "$1" >/dev/null 2>&1 || { err "Missing required command: $1"; return 1; }; }

lc() { printf '%s' "$1" | tr '[:upper:]' '[:lower:]'; }

ask_yn() {
  local prompt="$1"; shift || true
  local default="${1:-y}"
  local dstr
  if [[ "$default" == "y" ]]; then dstr="Y/n"; else dstr="y/N"; fi
  while true; do
    read -r -p "$prompt [$dstr] " ans || ans=""
    ans="${ans:-$default}"
    case "$(lc "$ans")" in
      y|yes) return 0;;
      n|no)  return 1;;
    esac
  done
}

read_default() {
  local prompt="$1"; shift
  local def="${1:-}"
  local var
  if [[ -n "$def" ]]; then
    read -r -p "$prompt [$def]: " var || var=""
    echo "${var:-$def}"
  else
    read -r -p "$prompt: " var || var=""
    echo "$var"
  fi
}

say "Welcome! This will set up the project for local dev and optional deploy."

# 1) Python venv
if [[ ! -d .venv ]]; then
  say "Creating Python 3.11 virtual environment at .venv"
  if ! command -v python3.11 >/dev/null 2>&1; then
    warn "python3.11 not found. Falling back to system python3."
  fi
  PYBIN="${PYBIN:-$(command -v python3.11 || command -v python3 || true)}"
  [[ -n "$PYBIN" ]] || { err "No python3 found on PATH"; exit 1; }
  "$PYBIN" -m venv .venv
fi

say "Activating venv and installing requirements"
# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install -U pip >/dev/null
pip install -r requirements.txt

# 2) .env configuration
validate_env() {
  local ok=0
  local env_val back_val proj_val prefix_val creds_val openai_val
  env_val=$(grep -E '^ENVIRONMENT=' .env | cut -d= -f2- | tail -n1 || true)
  back_val=$(grep -E '^DATA_BACKEND=' .env | cut -d= -f2- | tail -n1 || true)
  proj_val=$(grep -E '^GOOGLE_PROJECT_ID=' .env | cut -d= -f2- | tail -n1 || true)
  prefix_val=$(grep -E '^FIRESTORE_PREFIX=' .env | cut -d= -f2- | tail -n1 || true)
  creds_val=$(grep -E '^GOOGLE_CREDENTIALS_FILE=' .env | cut -d= -f2- | tail -n1 || true)
  openai_val=$(grep -E '^OPENAI_API_KEY=' .env | cut -d= -f2- | tail -n1 || true)

  # Presence checks
  if [[ -z "$env_val" ]]; then warn "ENVIRONMENT missing."; ok=1; fi
  if [[ -z "$back_val" ]]; then warn "DATA_BACKEND missing."; ok=1; fi

  # Value checks
  if [[ -n "$env_val" && ! "$env_val" =~ ^(local|staging|prod)$ ]]; then warn "ENVIRONMENT must be local|staging|prod"; ok=1; fi
  if [[ -n "$back_val" && ! "$back_val" =~ ^(memory|firestore)$ ]]; then warn "DATA_BACKEND must be memory|firestore"; ok=1; fi

  # Cross checks
  if [[ "$(lc "$back_val")" == "firestore" ]]; then
    if [[ "$(lc "$env_val")" == "local" ]]; then
      if [[ -z "$creds_val" ]]; then warn "GOOGLE_CREDENTIALS_FILE required for local Firestore"; ok=1; fi
      if [[ -n "$creds_val" && ! -f "$creds_val" ]]; then warn "GOOGLE_CREDENTIALS_FILE path not found: $creds_val"; ok=1; fi
    else
      if [[ -z "$proj_val" ]]; then warn "GOOGLE_PROJECT_ID required for staging/prod Firestore"; ok=1; fi
    fi
  fi

  if [[ -z "$prefix_val" ]]; then warn "FIRESTORE_PREFIX missing (recommended)."; fi
  if [[ -z "$openai_val" ]]; then warn "OPENAI_API_KEY missing; LLM extraction will be disabled."; fi

  return $ok
}

append_missing_keys() {
  # Only append if not present; never overwrite existing lines
  local add_line
  add_line() { grep -qE "^$1=" .env || printf '%s=%s\n' "$1" "$2" >> .env; }
  add_line ENVIRONMENT local
  add_line DATA_BACKEND memory
  add_line GOOGLE_PROJECT_ID ""
  add_line FIRESTORE_PREFIX dev_
  add_line GOOGLE_CREDENTIALS_FILE ""
  add_line OPENAI_API_KEY ""
}

if [[ ! -f .env ]]; then
  say "Creating .env from template"
  cp .env.example .env

  say "Configuring .env (first-time setup)."
  # First-time guided setup (non-destructive for future runs)
  ENVIRONMENT=$(read_default "Environment (local|staging|prod)" "local")
  DATA_BACKEND=$(read_default "Data backend (memory|firestore)" "firestore")
  GCPID=$(read_default "Google Cloud project id (for Firestore/Deploy)" "")
  FPREFIX=$(read_default "Firestore collection prefix (e.g., dev_ or stg_)" "dev_")
  if [[ "$(lc "$DATA_BACKEND")" == "firestore" && "$(lc "$ENVIRONMENT")" == "local" ]]; then
    GCREDS=$(read_default "Absolute path to Firestore service account JSON (local only)" "")
  else
    GCREDS=""
  fi
  # Write values (safe here because this is a new file)
  sed -i.bak -E "s|^ENVIRONMENT=.*$|ENVIRONMENT=${ENVIRONMENT}|" .env && rm -f .env.bak
  sed -i.bak -E "s|^DATA_BACKEND=.*$|DATA_BACKEND=${DATA_BACKEND}|" .env && rm -f .env.bak
  [[ -n "$GCPID" ]] && sed -i.bak -E "s|^GOOGLE_PROJECT_ID=.*$|GOOGLE_PROJECT_ID=${GCPID}|" .env && rm -f .env.bak
  sed -i.bak -E "s|^FIRESTORE_PREFIX=.*$|FIRESTORE_PREFIX=${FPREFIX}|" .env && rm -f .env.bak
  [[ -n "$GCREDS" ]] && sed -i.bak -E "s|^GOOGLE_CREDENTIALS_FILE=.*$|GOOGLE_CREDENTIALS_FILE=${GCREDS}|" .env && rm -f .env.bak

  say "LLM extraction uses OpenAI. You'll need an OpenAI API key to enable the LLM path."
  if ask_yn "Do you want to set your OpenAI API key now?" y; then
    read -r -s -p "Enter OPENAI_API_KEY (sk-...): " OAI || OAI=""; echo
    if [[ -n "$OAI" ]]; then
      OAI_ESC=$(printf '%s' "$OAI" | sed -e 's/[\/&]/\\&/g')
      if grep -qE '^OPENAI_API_KEY=' .env; then
        sed -i.bak -E "s|^OPENAI_API_KEY=.*$|OPENAI_API_KEY=${OAI_ESC}|" .env && rm -f .env.bak
      else
        printf '\nOPENAI_API_KEY=%s\n' "$OAI_ESC" >> .env
      fi
    else
      warn "Skipping OpenAI key for now. LLM extraction will be unavailable until configured."
    fi
  fi
  say ".env created."
else
  say "Found existing .env; validating without overwriting."
  if validate_env; then
    say ".env validation passed."
  else
    warn ".env has issues (see warnings above)."
    if ask_yn "Append any missing keys with safe defaults now?" y; then
      append_missing_keys
      say "Missing keys appended. Review and edit .env as needed."
    else
      warn "Skipping auto-fix. Please update .env manually." 
    fi
  fi
fi

# 3) Offer to run locally (skip if already running)
BASE_URL=${BASE_URL:-http://localhost:8000}
if curl -s -m 2 "${BASE_URL}/health" >/dev/null 2>&1; then
  say "Detected API already running at ${BASE_URL}; skipping local start."
else
  if ask_yn "Start the API locally now? (uvicorn with reload)" y; then
    say "Starting server on ${BASE_URL} (Ctrl+C to stop)"
    # The app reads .env via python-dotenv; exporting shell vars is not required here.
    uvicorn app.main:app --reload
  else
    say "You can start later with: uvicorn app.main:app --reload"
  fi
fi

# 4) Offer deploy to Cloud Run
if ask_yn "Deploy to Cloud Run now?" n; then
  need gcloud || { err "Install gcloud (Google Cloud SDK) and try again."; exit 1; }
  need firebase || warn "Firebase CLI not found; Hosting deploy will be skipped. Install via: npm i -g firebase-tools"
  PROJECT_INPUT=$(read_default "GCP project id for deploy" "${GCPID:-}")
  REGION_INPUT=$(read_default "Region" "us-central1")

  # Pass OpenAI key via environment to deploy.sh so it can create the Secret
  if grep -qE '^OPENAI_API_KEY=' .env; then
    export OPENAI_API_KEY="$(grep -E '^OPENAI_API_KEY=' .env | cut -d= -f2- | tail -n1)"
  fi

  say "Running deploy.sh ..."
  if [[ ! -x ./deploy.sh ]]; then chmod +x ./deploy.sh; fi
  ./deploy.sh "${PROJECT_INPUT}" "${REGION_INPUT}"

  say "Deploy complete. To get your Cloud Run URL:"
  echo "  gcloud run services describe genhealth-api --region ${REGION_INPUT} --project ${PROJECT_INPUT} --format='value(status.url)'"
  say "If you configured Firebase Hosting, your Hosting URL will proxy to Cloud Run."
fi

say "Setup finished. Happy building!"
