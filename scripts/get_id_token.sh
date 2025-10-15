#!/usr/bin/env bash
# Obtain a Firebase ID token (JWT) for an email/password user using a Web API Key.
# Usage examples:
#   scripts/get_id_token.sh -k <WEB_API_KEY> -e tester@example.com -p 'Passw0rd!'  # sign in
#   scripts/get_id_token.sh -k <WEB_API_KEY> -e tester@example.com -p 'Passw0rd!' --signup  # create then sign in
#   WEB_API_KEY=... scripts/get_id_token.sh -e tester@example.com -p 'Passw0rd!'
set -euo pipefail

API_KEY="${WEB_API_KEY:-}"
EMAIL=""
PASSWORD=""
DO_SIGNUP=false
QUIET=false

usage() {
  cat <<USAGE
Get Firebase ID token via REST (email/password).

Options:
  -k, --api-key <key>     Firebase Web API Key (or set WEB_API_KEY env)
  -e, --email <email>     User email
  -p, --password <pass>   User password (omit to be prompted securely)
      --signup            Create the user if it does not exist
  -q, --quiet             Print only the token on stdout
  -h, --help              Show this help

Examples:
  $0 -k AIza... -e user@example.com -p 'Passw0rd!'
  WEB_API_KEY=AIza... $0 -e user@example.com --signup
USAGE
}

err() { echo "[ERR] $*" >&2; }
need() { command -v "$1" >/dev/null 2>&1 || { err "Missing dependency: $1"; exit 1; }; }

while [[ $# -gt 0 ]]; do
  case "$1" in
    -k|--api-key) API_KEY="$2"; shift 2 ;;
    -e|--email) EMAIL="$2"; shift 2 ;;
    -p|--password) PASSWORD="$2"; shift 2 ;;
    --signup) DO_SIGNUP=true; shift ;;
    -q|--quiet) QUIET=true; shift ;;
    -h|--help) usage; exit 0 ;;
    *) err "Unknown arg: $1"; usage; exit 2 ;;
  esac
done

if [[ -z "$API_KEY" ]]; then err "Missing API key. Use -k or set WEB_API_KEY env."; exit 2; fi
if [[ -z "$EMAIL" ]]; then err "Missing email. Use -e."; exit 2; fi
if [[ -z "${PASSWORD}" ]]; then
  read -r -s -p "Password for ${EMAIL}: " PASSWORD; echo
fi

need curl
need jq

sign_up() {
  local resp
  resp=$(curl -sS "https://identitytoolkit.googleapis.com/v1/accounts:signUp?key=${API_KEY}" \
    -H "Content-Type: application/json" \
    --data-binary @- <<JSON
{"email":"${EMAIL}","password":"${PASSWORD}","returnSecureToken":true}
JSON
  )
  # If error, bubble up but ignore EMAIL_EXISTS when --signup isn't strictly required
  local err_msg
  err_msg=$(echo "$resp" | jq -r '.error.message // empty')
  if [[ -n "$err_msg" && "$err_msg" != "EMAIL_EXISTS" ]]; then
    err "Signup failed: $err_msg"; exit 1
  fi
}

sign_in() {
  curl -sS "https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key=${API_KEY}" \
    -H "Content-Type: application/json" \
    --data-binary @- <<JSON
{"email":"${EMAIL}","password":"${PASSWORD}","returnSecureToken":true}
JSON
}

if $DO_SIGNUP; then
  sign_up
fi

RESP=$(sign_in)
TOKEN=$(echo "$RESP" | jq -r '.idToken // empty')
if [[ -z "$TOKEN" ]]; then
  err "Sign-in failed: $(echo "$RESP" | jq -r '.error.message // .error | @json')"
  exit 1
fi

if $QUIET; then
  echo "$TOKEN"
else
  echo "ID token obtained for ${EMAIL} (length: ${#TOKEN})"
  echo
  echo "Export in your shell:"
  echo "  export TOKEN=${TOKEN}"
  echo
  echo "Example API call (replace <BASE_URL>):"
  echo "  curl -sS -H \"Authorization: Bearer \$TOKEN\" \"<BASE_URL>/api/v1/orders?limit=10\" | jq ."
fi

