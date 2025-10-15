#!/usr/bin/env bash
set -euo pipefail

# Deploy FastAPI to Cloud Run and wire Firebase Hosting rewrites.
# Usage: ./deploy.sh [PROJECT_ID] [REGION]

PROJECT_ID=${1:-genhealthapi}
REGION=${2:-us-central1}
SERVICE=${SERVICE:-genhealth-api}
SA_NAME=${SA_NAME:-genhealth-api-sa}
SA_EMAIL="${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"

echo "Project: ${PROJECT_ID}  Region: ${REGION}  Service: ${SERVICE}"

echo "==> Ensuring required Google APIs are enabled"
gcloud services enable \
  run.googleapis.com \
  cloudbuild.googleapis.com \
  secretmanager.googleapis.com \
  firestore.googleapis.com \
  --project "${PROJECT_ID}"

echo "==> Creating service account (if missing): ${SA_EMAIL}"
if ! gcloud iam service-accounts describe "${SA_EMAIL}" --project "${PROJECT_ID}" >/dev/null 2>&1; then
  gcloud iam service-accounts create "${SA_NAME}" \
    --display-name "GenHealth API SA" \
    --project "${PROJECT_ID}"
fi

echo "==> Granting roles to service account"
gcloud projects add-iam-policy-binding "${PROJECT_ID}" \
  --member="serviceAccount:${SA_EMAIL}" \
  --role="roles/datastore.user" >/dev/null

# Allow reading secrets if using Secret Manager for OpenAI key
gcloud projects add-iam-policy-binding "${PROJECT_ID}" \
  --member="serviceAccount:${SA_EMAIL}" \
  --role="roles/secretmanager.secretAccessor" >/dev/null || true

# Prepare optional secrets args string to avoid unbound issues with set -u
SECRET_ARGS=""

echo "==> Preparing Secret Manager (OPENAI_API_KEY)"

# Try to source OPENAI_API_KEY from .env if not provided in environment
if [[ -z "${OPENAI_API_KEY:-}" ]] && [[ -f .env ]]; then
  ENV_VAL=$(grep -E '^OPENAI_API_KEY=' .env | tail -n1 | cut -d= -f2- || true)
  # Strip quotes and whitespace
  ENV_VAL="${ENV_VAL%\r}"
  ENV_VAL="${ENV_VAL%\n}"
  ENV_VAL="${ENV_VAL%\"}"; ENV_VAL="${ENV_VAL#\"}"
  ENV_VAL="${ENV_VAL%\'}";  ENV_VAL="${ENV_VAL#\'}"
  if [[ -n "$ENV_VAL" ]]; then OPENAI_API_KEY="$ENV_VAL"; fi
fi

# If still empty, prompt interactively (can press Enter to skip)
if [[ -z "${OPENAI_API_KEY:-}" ]]; then
  read -r -s -p "Enter OpenAI API key for Secret Manager (leave blank to skip): " OPENAI_API_KEY || true
  echo
fi

if [[ -n "${OPENAI_API_KEY:-}" ]]; then
  if ! gcloud secrets describe OPENAI_API_KEY --project "${PROJECT_ID}" >/dev/null 2>&1; then
    printf %s "${OPENAI_API_KEY}" | gcloud secrets create OPENAI_API_KEY --data-file=- --project "${PROJECT_ID}"
  else
    printf %s "${OPENAI_API_KEY}" | gcloud secrets versions add OPENAI_API_KEY --data-file=- --project "${PROJECT_ID}"
  fi
  SECRET_ARGS="--set-secrets OPENAI_API_KEY=OPENAI_API_KEY:latest"
else
  # If secret exists already, still wire it to the service
  if gcloud secrets describe OPENAI_API_KEY --project "${PROJECT_ID}" >/dev/null 2>&1; then
    echo "Reusing existing Secret Manager secret OPENAI_API_KEY"
    SECRET_ARGS="--set-secrets OPENAI_API_KEY=OPENAI_API_KEY:latest"
  else
    echo "NOTE: OPENAI_API_KEY not set and secret not found; LLM extraction will be disabled until configured."
    SECRET_ARGS=""
  fi
fi

echo "==> Deploying to Cloud Run (source build using Dockerfile)"
gcloud run deploy "${SERVICE}" \
  --source . \
  --region "${REGION}" \
  --project "${PROJECT_ID}" \
  --allow-unauthenticated \
  --service-account "${SA_EMAIL}" \
  --concurrency=80 \
  --min-instances=0 \
  --max-instances=10 \
  --set-env-vars ENVIRONMENT=staging,DATA_BACKEND=firestore,GOOGLE_PROJECT_ID="${PROJECT_ID}",FIRESTORE_PREFIX=stg_,OPENAI_MODEL=gpt-4o-mini \
  ${SECRET_ARGS}

CR_URL=$(gcloud run services describe "${SERVICE}" --region "${REGION}" --project "${PROJECT_ID}" --format='value(status.url)')
echo "Cloud Run URL: ${CR_URL}"

# echo "==> Deploying Firebase Hosting (rewrites to Cloud Run)"
# # Build frontend static export if present
# if [[ -f front_end/package.json ]]; then
#   echo "Building frontend (Next.js output:export)"
#   (cd front_end && npm install --no-fund --no-audit && npm run build)
# else
#   echo "No front_end/package.json found; skipping frontend build."
# fi
# firebase use "${PROJECT_ID}" >/dev/null
# firebase deploy --only hosting

# echo "\nAll set. Test endpoints via your Firebase Hosting URL (or Cloud Run URL above)."
echo "- Health: /health"
echo "- Orders: /api/v1/orders"
# echo "Remember: in staging, supply Firebase ID tokens in Authorization: Bearer <token>."
