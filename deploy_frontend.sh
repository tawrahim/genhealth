#!/usr/bin/env bash
# Build and deploy the Next.js frontend to Firebase Hosting (hosting-only).
# Usage:
#   ./deploy_frontend.sh <PROJECT_ID>
# Example:
#   ./deploy_frontend.sh genhealthapi

set -euo pipefail

PROJECT_ID=${1:-}

say() { printf "\033[1;34m[FE]\033[0m %s\n" "$*"; }
err() { printf "\033[1;31m[ERR]\033[0m %s\n" "$*"; }
need() { command -v "$1" >/dev/null 2>&1 || { err "Missing command: $1"; exit 1; }; }

need node
need npm
need firebase

if [[ ! -f front_end/package.json ]]; then
  err "front_end/package.json not found. Are you in the repo root?"
  exit 1
fi

say "Installing frontend deps"
(cd front_end && npm install --no-fund --no-audit)

say "Building Next.js (output:export) to front_end/out"
(cd front_end && npm run build)

if [[ -n "${PROJECT_ID}" ]]; then
  say "Selecting Firebase project: ${PROJECT_ID}"
  firebase use "${PROJECT_ID}" >/dev/null
else
  say "No project id provided. Using currently selected Firebase project."
  firebase use
fi

say "Deploying to Firebase Hosting (serving front_end/out)"
firebase deploy --only hosting

say "Done. Your Hosting site should now serve the frontend."
