# GenHealth Frontend (Next.js + Tailwind)

A lightweight UI for the GenHealth API with:
- Firebase Auth (email/password)
- Orders CRUD (inline status edit)
- PDF extraction (heuristic or LLM)
- Dark mode, route guards, request timing/X-Cache hints
- Settings (override API base URL, default extraction strategy, attach auth toggle)

## Quick Start
- Prereqs: Node 18+, npm, a Firebase project with Authentication enabled.
- Copy envs:
  - `cp .env.local.example .env.local`
  - Fill values:
    - `NEXT_PUBLIC_API_BASE_URL` (local: `http://localhost:8000`, or leave empty for same-origin `/api` calls on Hosting)
    - `NEXT_PUBLIC_FIREBASE_API_KEY`
    - `NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN` (e.g., `yourproj.firebaseapp.com`)
    - `NEXT_PUBLIC_FIREBASE_PROJECT_ID`
- Install & run:
  - `npm install`
  - `npm run dev` → http://localhost:3000

## Pages
- `/login`: Sign up / Sign in / Sign out (Firebase Auth)
- `/orders`: List, create, delete orders; inline status edit; shows timestamps
- `/extract`: Upload PDF; choose `heuristic` or `llm`; shows timing/X-Cache
- `/settings`: Override API base, default extraction strategy, toggle attach auth
- `/`: Landing page with quick links and auth status

## Auth & Route Guards
- Orders and Extract are protected; unauthenticated users are redirected to `/login`.
- Settings has an “Attach auth token to requests” toggle for local testing.

## API Base URL
- Read from `NEXT_PUBLIC_API_BASE_URL`.
- If empty and deployed on Hosting, requests to `/api/...` use same origin and Hosting rewrites proxy to Cloud Run.
- You can override per-browser via `/settings` (stored in `localStorage`).

## Run Against Local API
- Backend: `uvicorn app.main:app --reload` in the repo root
- Frontend: set `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000` in `.env.local`
- Login is optional locally if your backend `ENVIRONMENT=local` and you disable attaching auth in `/settings`.

## Build & Deploy (Firebase Hosting)
- Static export build (Next.js `output: 'export'`):
  - `npm run build` → outputs to `front_end/out`
- Deploy (from repo root):
  - One-off frontend only: `./deploy_frontend.sh <PROJECT_ID>`
  - Full stack (backend + hosting): `./deploy.sh <PROJECT_ID> us-central1`
- Hosting config (repo root `firebase.json`):
  - `public: front_end/out`
  - Rewrite `/api/**` → Cloud Run service (genhealth-api)

## Tips
- For staging/prod, set `NEXT_PUBLIC_API_BASE_URL` empty and rely on `/api` same-origin calls (best CORS posture).
- For local, set `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000`.
- If you see 401s, ensure the frontend Firebase project matches the backend’s Firebase/ADC project and the ID token is fresh.

## Scripts
- `npm run dev`: Start dev server
- `npm run build`: Static export build to `out`
- `npm start`: Next’s Node server (not used for static Hosting)

