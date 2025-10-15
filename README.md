# GenHealth API 🚀

An API for healthcare workflows built with FastAPI. It provides versioned REST endpoints for Orders, PDF upload + patient extraction, Firestore persistence, Firebase Auth, activity logging, caching, rate limiting, and OpenAI LLM extraction (text + vision). Includes Postman collections and one‑command deploy to Cloud Run + Firebase Hosting.

## 🌐 Deployed (staging)
- Cloud Run: https://genhealth-api-dz6it5deua-uc.a.run.app/health
- Firebase Hosting (routes to Cloud Run): configure via `firebase deploy --only hosting`

## ✨ Features
- Orders CRUD: create, read, list, update, delete (`/api/v1/orders/*`).
- PDF Extraction: upload PDFs and extract first name, last name, date of birth.
  - Heuristic regex parsing for text PDFs
  - LLM extraction using OpenAI (fallback to heuristics)
  - Vision path for image-only PDFs (first pages rendered via pypdfium2 + Pillow)
- Firestore Persistence: Orders + activity/extraction logs with env-driven config.
- Auth: Firebase ID token verification (local allows anonymous; staging/prod require token).
- Activity Logging: request metadata (no user agent) stored to Firestore or in-memory.
- Caching: in-process TTL cache for reads and extraction results (by content hash).
- Rate Limiting: per user/IP per minute with stricter limits for extraction routes.
- Deploy: Dockerfile, Cloud Run deploy script, Firebase Hosting rewrite.
- Tooling: Postman collections/environments, smoke tests, unit/integration tests.
- Versioned API layout: routing grouped under `app/api/<version>` so new versions can ship without touching the core app wiring.
- Layered architecture: DTOs live in `app/dto`, domain services + integrations in `app/services`, and auth dependencies in `app/auth`.

Getting Started (Preferred)
- Run the guided setup (recommended):
  - `chmod +x project_setup.sh && ./project_setup.sh`
  - Creates a venv, validates/creates `.env` (without overwriting existing), can start the server, and optionally deploys to Cloud Run.
- Manual path (optional):
  - Python env:
    - `python3 -m venv .venv && source .venv/bin/activate`
    - `pip install -U pip && pip install -r requirements.txt`
  - Configure `.env` (see `.env.example`), then run:
    - `uvicorn app.main:app --reload`
    - Health: `curl -s http://localhost:8000/health`

## 🏁 Getting Started (Preferred)
Run the guided setup (recommended):
- `chmod +x project_setup.sh && ./project_setup.sh`
- Creates a venv, validates/creates `.env` (without overwriting existing), can start the server, and optionally deploys to Cloud Run.

### ⚙️ Manual Path (Optional)
If you prefer a manual setup:
- Python env:
  - `python3 -m venv .venv && source .venv/bin/activate`
  - `pip install -U pip && pip install -r requirements.txt`
- Configure env:
  - Copy and edit: `.env.example` → `.env`
  - Minimum for memory backend:
    - `ENVIRONMENT=local`
    - `DATA_BACKEND=memory`
  - For Firestore locally:
    - `ENVIRONMENT=local`, `DATA_BACKEND=firestore`
    - `GOOGLE_CREDENTIALS_FILE=/absolute/path/to/service-account.json`
    - `GOOGLE_PROJECT_ID=<project>` (optional for local)
  - For LLM extraction (optional): set `OPENAI_API_KEY=sk-...`
- Run:
  - `uvicorn app.main:app --reload`
  - Health: `curl -s http://localhost:8000/health`

Tip: The guided setup is the preferred start path: `chmod +x project_setup.sh && ./project_setup.sh`.

### Already Setup?
- `chmod +x run_local.sh && ./run_local.sh`
- Choose backend only, frontend only, or both; the helper installs missing deps, syncs env files, and launches the selected dev servers.

## API Versioning
- Core app wiring lives in `app/main.py`; it builds shared dependencies (stores, loggers) and mounts routers.
- Versioned routes reside in `app/api/<version>/routes.py`. For example, all current endpoints are in `app/api/v1/routes.py`.
- To introduce v2 (or another version), create a new router module under `app/api`, wire it in via `app/main.py`, and keep shared logic in dedicated services/helpers.

## API Endpoints (with examples)

| API Endpoint | Body | Description |
| --- | --- | --- |
| GET `https://genhealth-api-dz6it5deua-uc.a.run.app/health` | – | Health, backend and env |
| POST `https://genhealth-api-dz6it5deua-uc.a.run.app/api/v1/orders` | JSON: `{ "patient_first_name":"Jane","patient_last_name":"Doe","patient_dob":"1990-05-12","description":"CBC" }` | Create order (requires Bearer token in staging/prod) |
| GET `https://genhealth-api-dz6it5deua-uc.a.run.app/api/v1/orders/{id}` | – | Get order by id |
| GET `https://genhealth-api-dz6it5deua-uc.a.run.app/api/v1/orders?limit=10` | – | List orders (paged via `limit`, `cursor`) |
| PUT `https://genhealth-api-dz6it5deua-uc.a.run.app/api/v1/orders/{id}` | JSON: `{ "status":"processing", "description":"Updated" }` | Update status/description |
| DELETE `https://genhealth-api-dz6it5deua-uc.a.run.app/api/v1/orders/{id}` | – | Delete order |
| POST `https://genhealth-api-dz6it5deua-uc.a.run.app/api/v1/extract/patient?strategy=llm` | multipart/form-data: `file=@sample.pdf` | Extract using OpenAI LLM (needs OPENAI_API_KEY configured) |

## Postman

Note: To quickly get started testing the real endpoints, import the main collection `genheatlthapi_postman.json` and the environment files (`postman_environment_local.json`, `postman_environment_staging.json`) into Postman, select the appropriate environment, and run the requests.

### 🔑 Obtaining Tokens
- Using Postman (recommended):
  - Open the Auth folder in the collection.
  - Set environment variables `web_api_key`, `email`, `password`.
  - Run “Sign Up” once to create the user, then “Sign In” to obtain an ID token. The test script stores it in `{{auth_token}}` for all other requests.
- Using the helper script:
  - `WEB_API_KEY=AIza... scripts/get_id_token.sh -e tester@example.com -p 'Passw0rd!' --signup -q`
  - Copy the printed token and set the Postman environment variable `auth_token` to this value.
- Using curl directly:
  - `TOKEN=$(curl -s "https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={{web_api_key}}" -H 'Content-Type: application/json' -d '{"email":"<EMAIL>","password":"<PASSWORD>","returnSecureToken":true}' | jq -r .idToken)`
  - Paste `$TOKEN` into Postman’s `auth_token` environment variable.
- Collection: `genheatlthapi_postman.json`
- Environments:
  - `postman_environment_local.json` → base_url `http://localhost:8000`
  - `postman_environment_staging.json` → base_url Cloud Run URL
- Auth folder in collection:
  - “Sign Up (email/password)” → creates user via Identity Toolkit
  - “Sign In (get ID token)” → saves `{{auth_token}}` into collection; other requests inherit Bearer auth
- Variables to fill:
  - `web_api_key`: your Firebase Web API Key
  - `email`, `password`: test user credentials
  - `auth_token`: populated by “Sign In” (or paste manually)
  - `pdf_path`: defaults to `./sample.pdf`

Deploy to Cloud Run (with Hosting)
- Use the included script. It builds from the `Dockerfile`, deploys to Cloud Run, and sets a Hosting rewrite.
- Prereqs: gcloud CLI, Firebase CLI (optional for Hosting)
- Optional: set `OPENAI_API_KEY` in your shell so it’s created in Secret Manager
- Run: `chmod +x deploy.sh && ./deploy.sh <PROJECT_ID> us-central1`
- The script:
  - Enables required APIs
  - Creates service account `genhealth-api-sa` with Firestore + Secret access
  - Creates/updates Secret Manager `OPENAI_API_KEY` (if provided or existing)
  - Deploys service `genhealth-api` with env vars and secret wiring
  - Deploys Firebase Hosting rewrites to the service

Production env vars (set by the script)
- `ENVIRONMENT=staging`
- `DATA_BACKEND=firestore`
- `GOOGLE_PROJECT_ID=<project>`
- `FIRESTORE_PREFIX=stg_`
- `OPENAI_API_KEY` via Secret Manager (if provided)

Auth in staging/prod
- Requires `Authorization: Bearer <Firebase ID Token>` on API requests.
- Use the script `scripts/get_id_token.sh` to obtain a token:
  - `WEB_API_KEY=AIza... scripts/get_id_token.sh -e tester@example.com -p 'Passw0rd!' --signup -q` (prints token)

Caching & Rate Limiting
- Store Cache: wraps the data store with a TTL cache for `get(id)` and `list`.
  - Invalidation on create/update/delete
  - Controlled by env: `CACHE_ENABLED=true`, `CACHE_TTL_SECONDS=30`, `CACHE_MAXSIZE=1024`
- Extraction Cache: caches extraction results per `strategy` and file `content_hash` (SHA‑256) for fast repeats.
  - Env: `EXTRACT_CACHE_TTL_SECONDS=600`
  - Response includes `content_hash` for observability
- Rate Limiting: simple per user/IP per 60s window, with stricter limits on extraction routes.
  - Env: `RATE_LIMIT_ENABLED=true`, `RATE_LIMIT_RPM=120`, `RATE_LIMIT_BURST=60`, `RATE_LIMIT_EXTRACT_RPM=10`
  - Applies per instance (Cloud Run); for cross‑instance coordination consider Redis later

API Summary (v1)
- Orders
  - GET `/api/v1/orders`: list orders (`limit`, `cursor`) — requires auth in staging/prod
  - POST `/api/v1/orders`: create order — body includes `patient_first_name`, `patient_last_name`, `patient_dob (YYYY-MM-DD)`, optional `description`
  - GET `/api/v1/orders/{id}`: fetch order
  - PUT `/api/v1/orders/{id}`: update `status` (`pending|processing|completed|cancelled`) and/or `description`
  - DELETE `/api/v1/orders/{id}`: delete order
- Extract
  - POST `/api/v1/extract/patient`: multipart form with `file` (PDF)
    - `strategy` query: `heuristic` (default) | `llm`
    - Response: `{ id, extracted: { patient_first_name, patient_last_name, patient_dob, patient_dob_raw? }, pages, strategy, content_hash }`
- Health
  - GET `/health`: `{ status, backend, env }`

Example cURL (staging/prod)
- `TOKEN=$(WEB_API_KEY=AIza... scripts/get_id_token.sh -e tester@example.com -p 'Passw0rd!' -q)`
- `curl -s -H "Authorization: Bearer $TOKEN" "https://genhealth-api-dz6it5deua-uc.a.run.app/api/v1/orders?limit=10" | jq .`
- `curl -s -X POST "https://genhealth-api-dz6it5deua-uc.a.run.app/api/v1/extract/patient?strategy=llm" -H "Authorization: Bearer $TOKEN" -F "file=@./sample.pdf;type=application/pdf" | jq .`

Testing
- Unit/integration tests (pytest):
  - `pytest` (uses in-memory backend, no external services required)
- Local smoke test (running server required):
  - `python scripts/smoke_local.py`
  - Options: `--expected-backend memory|firestore`, `--no-backend-check`

Notes & Troubleshooting
- Firestore in local dev:
  - If `DATA_BACKEND=firestore` and `GOOGLE_CREDENTIALS_FILE` is missing, the app tries ADC; if unavailable, it logs a warning and falls back to memory (visible in `/health`).
- OpenAI (LLM):
  - If `OPENAI_API_KEY` is unset, LLM extraction is disabled; heuristic still works.
- IPv6/verbose curl output:
  - Use `curl -sS` and optionally `--ipv4` to suppress IPv6 connection attempts.
- Cold starts (Cloud Run):
  - Consider `--min-instances=1` for lower latency.

Security
- Do not commit service account JSON or `.env` to version control.
- Prefer Secret Manager for sensitive production values.
- Local default CORS is permissive (`*`); restrict via env at deploy time if needed.

Happy shipping! If you want extra docs (OpenAPI examples, E2E flows, or CI templates), say the word and I’ll add them.

## 📁 Repo Layout
- `app/main.py`: FastAPI app factory, middleware, dependency wiring
- `app/api/v1/routes.py`: API v1 router (orders + patient extraction endpoints)
- `app/dto/orders.py`: Pydantic DTOs for order operations
- `app/services/store.py`: In-memory, Firestore, and cached store implementations
- `app/services/extract.py`: Heuristic extraction utilities
- `app/services/llm.py`: OpenAI text + vision extraction helpers
- `app/services/extractions.py`: Extraction log persistence backends
- `app/services/activity.py`: Request activity logging backends
- `app/auth/`: Firebase Auth dependencies (`User`, `get_current_user`)
- `app/config.py`: Environment-based settings loader
- `requirements.txt`: Python dependencies
- `Dockerfile`, `.dockerignore`: Container build for Cloud Run
- `firebase.json`: Hosting rewrite to Cloud Run service
- `deploy.sh`: One-command Cloud Run deploy (+ Secret Manager wiring)
- `project_setup.sh`: Guided local setup and optional deploy (preferred start)
- `scripts/get_id_token.sh`: Get Firebase ID token via REST
- `scripts/smoke_local.py`: Local smoke test against a running server
- `tests/*`: pytest suite (CRUD, caching, rate limiting, extraction cache)
- `genheatlthapi_postman.json`: Postman collection (Auth, Orders, Extract)
- `postman_environment_*.json`: Postman environments (Local, Staging)
