# 🤖 AI Code Reviewer

> Four specialized AI agents review your code, detect bugs, security vulnerabilities, performance issues, and best practices — then automatically open a pull request with the fixes.

![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688?style=flat&logo=fastapi)
![CrewAI](https://img.shields.io/badge/CrewAI-Multi--Agent-FF6B6B?style=flat)
![LangSmith](https://img.shields.io/badge/LangSmith-LLMOps-1C1C1C?style=flat)
![React](https://img.shields.io/badge/React-18-61DAFB?style=flat&logo=react)
![Docker](https://img.shields.io/badge/Docker-Containerized-2496ED?style=flat&logo=docker)

---

## What it does

Paste a code snippet or link a GitHub repository. Four CrewAI agents analyze your code — then push fixes to a new branch and open a real pull request on your repo. Every agent run is automatically traced in LangSmith for full observability.

**Two review modes:**

- **Code snippet** — paste any code directly into the Monaco editor. Get a scored report with findings and fix suggestions in under 60 seconds.
- **Repo review** — provide a GitHub repo URL and an optional problem description. Agents review the most important files, generate fixes, and open a PR on your repo. Takes 3–10 minutes depending on repo size.

---

## The 4 agents

| Agent | What it checks |
|---|---|
| 🐛 **Bug Agent** | Logic errors, null refs, unhandled exceptions, race conditions, off-by-one errors |
| 🔒 **Security Agent** | SQL injection, XSS, hardcoded secrets, OWASP Top 10 violations |
| ⚡ **Performance Agent** | N+1 queries, memory leaks, blocking I/O, Big-O complexity issues |
| 📐 **Best Practices Agent** | SOLID principles, naming conventions, DRY violations, test coverage gaps |

Plus two orchestration agents:

- **Fix Engineer** — rewrites each file with all issues corrected, explaining every change
- **Architect Agent** — identifies cross-file issues, circular dependencies, and systemic patterns

---

## Tech stack

**Backend** — FastAPI · CrewAI · LangSmith · Celery · Redis · SQLAlchemy · Alembic · Supabase (Postgres)

**Frontend** — React 18 · Vite · Monaco Editor · React Router · Nginx

**Infrastructure** — Docker · Docker Compose · GitHub OAuth · Google OAuth

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    React Frontend                        │
│         Monaco Editor · GitHub OAuth · Polling          │
└────────────────────────┬────────────────────────────────┘
                         │ HTTP (Nginx proxy /api → backend)
┌────────────────────────▼────────────────────────────────┐
│                    FastAPI Backend                       │
│         Auth · Review routes · Admin · History          │
└────────┬───────────────┬────────────────────────────────┘
         │               │
         ▼               ▼
┌──────────────┐  ┌──────────────────────────────────────┐
│    Redis     │  │         Celery Worker                │
│  Job queue   │  │                                      │
└──────────────┘  │  ┌──────────┐  ┌──────────────────┐ │
                  │  │  CrewAI  │  │    GitHub API    │ │
                  │  │  Agents  │  │  Fork·Push·PR    │ │
                  │  └────┬─────┘  └──────────────────┘ │
                  │       │ traced automatically          │
                  │  ┌────▼─────┐                        │
                  │  │LangSmith │                        │
                  │  └──────────┘                        │
                  └──────────────────────────────────────┘
                         │
                  ┌──────▼──────┐
                  │  Supabase   │
                  │  Postgres   │
                  └─────────────┘
```

---

## Project structure

```
ai-code-reviewer/
├── backend/
│   ├── agents/
│   │   ├── crew.py           # CrewAI agents, tasks, and crew runners
│   │   └── tools.py          # detect_language and fetch_github_pr tools
│   ├── core/
│   │   ├── celery_app.py     # Celery + Redis configuration
│   │   ├── config.py         # Settings from .env (auto-derives OAuth callback URLs)
│   │   ├── database.py       # Async SQLAlchemy engine + Base
│   │   ├── dependencies.py   # JWT auth + RBAC guards
│   │   └── security.py       # bcrypt hashing + JWT creation
│   ├── models/
│   │   ├── user.py           # User table with GitHub OAuth fields
│   │   └── review.py         # Review, ReviewFinding tables
│   ├── routes/
│   │   ├── auth.py           # Signup, login, Google OAuth, GitHub OAuth
│   │   ├── review.py         # Code review, repo review, status polling
│   │   ├── history.py        # User review history
│   │   └── admin.py          # Admin-only routes
│   ├── services/
│   │   ├── github_service.py # Fork, push, create PR via GitHub API
│   │   └── tasks.py          # Celery background task for repo review
│   ├── alembic/              # Database migration files
│   ├── main.py               # FastAPI app entry point
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── Dockerfile.worker
│   └── .env                  ← YOU create this (see below)
├── frontend/
│   ├── src/
│   │   ├── api/client.js     # Axios instance + all API calls
│   │   ├── context/AuthContext.jsx
│   │   ├── pages/            # Landing, Login, Home, Results, RepoResults, History, Admin
│   │   └── App.jsx
│   ├── nginx.conf            # Serves React static files + proxies /api to backend
│   ├── Dockerfile
│   └── .env                  ← YOU create this (see below)
├── docker-compose.yml
└── README.md
```

---

## Prerequisites

Before you start you need accounts / credentials for:

| Service | What you need | Where to get it |
|---|---|---|
| **Supabase** | PostgreSQL connection string | [supabase.com](https://supabase.com) → project → Settings → Database |
| **OpenAI** | API key (`sk-...`) | [platform.openai.com](https://platform.openai.com) |
| **LangSmith** | API key (`lsv2_...`) | [smith.langchain.com](https://smith.langchain.com) |
| **Google Cloud** | OAuth Client ID + Secret | Google Cloud Console → APIs & Services → Credentials |
| **GitHub OAuth App** | Client ID + Secret | GitHub → Settings → Developer settings → OAuth Apps |
| **Docker Desktop** | Running Docker engine | [docker.com/products/docker-desktop](https://www.docker.com/products/docker-desktop) |

---

## Local setup (Docker — recommended)

### Step 1 — Clone

```bash
git clone https://github.com/SoumilMalik24/CodeLens-AI-Code-Reviewer.git
cd CodeLens-AI-Code-Reviewer
```

### Step 2 — Create `backend/.env`

Create this file manually at `backend/.env`:

```env
# ── Database ─────────────────────────────────────────────
DATABASE_URL=postgresql://postgres.yourproject:password@aws-0-region.pooler.supabase.com:5432/postgres

# ── JWT ──────────────────────────────────────────────────
SECRET_KEY=your-secret-key-at-least-32-characters-long
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
REFRESH_TOKEN_EXPIRE_DAYS=7

# ── Google OAuth ─────────────────────────────────────────
GOOGLE_CLIENT_ID=your-google-client-id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=GOCSPX-your-google-client-secret

# ── GitHub OAuth ─────────────────────────────────────────
GITHUB_CLIENT_ID=your-github-client-id
GITHUB_CLIENT_SECRET=your-github-client-secret
GITHUB_TOKEN=ghp_optional-personal-access-token

# ── URLs (critical for OAuth to work) ───────────────────
# The URL where users access the frontend in their browser
FRONTEND_URL=http://localhost

# The URL where the backend is reachable by the browser
# (used to build OAuth callback URLs)
BACKEND_PUBLIC_URL=http://localhost:8000

# ── AI / Tracing ─────────────────────────────────────────
OPENAI_API_KEY=sk-proj-your-openai-key
LANGSMITH_TRACING_V2=true
LANGSMITH_API_KEY=lsv2_pt_your-langsmith-key
LANGSMITH_PROJECT=ai-code-reviewer

# ── Redis (Docker Compose overrides this automatically) ──
REDIS_URL=redis://localhost:6379
```

> **Important:** `FRONTEND_URL` must match the URL in the browser. For Docker it's `http://localhost` (port 80). For local dev without Docker it's `http://localhost:5173`.

### Step 3 — Create `frontend/.env`

```env
# In Docker, the frontend nginx proxies /api to the backend container.
# Use the relative path /api — nginx handles routing internally.
VITE_API_URL=http://localhost:8000
```

> **Note:** `VITE_API_URL` is only used during local development (`npm run dev`). The Docker build bakes it in — but since nginx proxies `/api` internally, the value in Docker doesn't matter for the proxy to work.

### Step 4 — Run database migrations

Run this once to create the tables (requires Python locally):

```bash
cd backend
pip install -r requirements.txt
# Update DATABASE_URL in .env if not done already
alembic upgrade head
```

After running, check your Supabase dashboard — you should see `users`, `reviews`, and `review_findings` tables.

### Step 5 — Configure OAuth callbacks

**Google Cloud Console:**
1. Go to [console.cloud.google.com](https://console.cloud.google.com) → APIs & Services → Credentials
2. Edit your OAuth 2.0 Client
3. Add to **Authorized redirect URIs**: `http://localhost:8000/auth/google/callback`

**GitHub OAuth App:**
1. Go to GitHub → Settings → Developer settings → OAuth Apps
2. Edit your app
3. Set **Authorization callback URL**: `http://localhost:8000/auth/github/callback`

### Step 6 — Start the application

```bash
docker-compose up --build
```

This starts 4 containers:
- `redis` — message queue
- `backend` — FastAPI on port 8000
- `celery_worker` — background job processor
- `frontend` — React + Nginx on port 80

Open **http://localhost** in your browser.

---

## Local dev without Docker

Run each in a separate terminal:

**Terminal 1 — Backend:**
```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

**Terminal 2 — Celery worker:**
```bash
cd backend
venv\Scripts\activate
celery -A core.celery_app worker --loglevel=info --pool=solo
```

**Terminal 3 — Redis:**
```bash
docker run -p 6379:6379 redis:7-alpine
```

**Terminal 4 — Frontend:**
```bash
cd frontend
npm install
npm run dev
```

Update `backend/.env`:
```env
FRONTEND_URL=http://localhost:5173
BACKEND_PUBLIC_URL=http://localhost:8000
REDIS_URL=redis://localhost:6379
```

Open **http://localhost:5173**

---

## Production deployment

### Option A — Single server (Docker Compose on a VPS)

Use the same `docker-compose.yml`. Just update your `.env` files:

**`backend/.env`:**
```env
FRONTEND_URL=https://yourdomain.com
BACKEND_PUBLIC_URL=https://yourdomain.com   # if backend is behind same nginx
# or
BACKEND_PUBLIC_URL=https://api.yourdomain.com  # if backend on a subdomain
```

**`frontend/.env`:**
```env
VITE_API_URL=http://localhost:8000   # nginx proxy handles /api internally
```

Update OAuth callbacks in Google & GitHub to your production domain.

---

### Option B — Separate services (Render + Vercel)

#### 1. Deploy Redis → Render

1. Go to [render.com](https://render.com) → New → Redis
2. Create a free Redis instance
3. Copy the **Internal URL** (for services on Render) and **External URL**

#### 2. Deploy Backend → Render

1. New → Web Service → Connect GitHub repo
2. **Root Directory:** `backend`
3. **Runtime:** Python 3
4. **Build Command:** `pip install -r requirements.txt`
5. **Start Command:** `uvicorn main:app --host 0.0.0.0 --port 8000`
6. Add all environment variables from `backend/.env`, plus:
   - `REDIS_URL` = Internal Redis URL from step 1
   - `FRONTEND_URL` = `https://your-app.vercel.app`
   - `BACKEND_PUBLIC_URL` = `https://your-backend.onrender.com`
7. Copy your backend URL (e.g. `https://ai-reviewer-api.onrender.com`)

#### 3. Deploy Celery Worker → Render

1. New → Background Worker → Same GitHub repo
2. **Root Directory:** `backend`
3. **Build Command:** `pip install -r requirements.txt`
4. **Start Command:** `celery -A core.celery_app worker --loglevel=info --pool=solo`
5. Same environment variables as the backend (especially `REDIS_URL` and `DATABASE_URL`)

#### 4. Deploy Frontend → Vercel

1. Go to [vercel.com](https://vercel.com) → New Project → Import GitHub repo
2. **Root Directory:** `frontend`
3. **Framework Preset:** Vite
4. **Build Command:** `npm run build`
5. **Output Directory:** `dist`
6. Add environment variable:
   - `VITE_API_URL` = `https://your-backend.onrender.com`
7. Deploy

> **Important:** When `VITE_API_URL` is set to a full URL (not `/api`), the frontend sends requests directly to that domain. You **do not** use the nginx proxy — the frontend JS calls the backend directly from the browser.

#### 5. Update OAuth callbacks

After deploying, update both OAuth providers:

**Google Cloud Console:**
- Add redirect URI: `https://your-backend.onrender.com/auth/google/callback`

**GitHub OAuth App:**
- Update callback URL: `https://your-backend.onrender.com/auth/github/callback`

#### 6. Run database migrations on production

```bash
# From your local machine with the production DATABASE_URL
DATABASE_URL=postgresql://... alembic upgrade head
```

Or run it once manually via a Render shell.

---

## How `VITE_API_URL` works

| Environment | `VITE_API_URL` | How it reaches the backend |
|---|---|---|
| Local dev (`npm run dev`) | `http://localhost:8000` | Vite dev server proxies `/api` → port 8000 |
| Docker Compose | `/api` or `http://localhost:8000` | Nginx container proxies `/api` → `backend:8000` |
| Vercel + Render | `https://api.yourdomain.com` | Browser calls backend directly (CORS required) |

---

## Environment variable reference

### `backend/.env`

| Variable | Required | Example | Description |
|---|---|---|---|
| `DATABASE_URL` | ✅ | `postgresql://...` | Supabase Postgres connection string |
| `SECRET_KEY` | ✅ | `abc123...` (32+ chars) | JWT signing secret |
| `ALGORITHM` | — | `HS256` | JWT algorithm (default: HS256) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | — | `60` | Access token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | — | `7` | Refresh token lifetime |
| `FRONTEND_URL` | ✅ | `http://localhost` | Browser-facing frontend URL (used for CORS + OAuth redirects) |
| `BACKEND_PUBLIC_URL` | ✅ | `http://localhost:8000` | Backend's public URL (auto-builds OAuth callback URIs) |
| `GOOGLE_CLIENT_ID` | ✅ | `526474...apps.googleusercontent.com` | Google OAuth |
| `GOOGLE_CLIENT_SECRET` | ✅ | `GOCSPX-...` | Google OAuth |
| `GITHUB_CLIENT_ID` | ✅ | `Ov23li...` | GitHub OAuth |
| `GITHUB_CLIENT_SECRET` | ✅ | `81acbd...` | GitHub OAuth |
| `GITHUB_TOKEN` | — | `ghp_...` | Personal access token (optional, used for GitHub API rate limits) |
| `OPENAI_API_KEY` | ✅ | `sk-proj-...` | GPT-4o access |
| `LANGSMITH_TRACING_V2` | — | `true` | Enable LangSmith tracing |
| `LANGSMITH_API_KEY` | ✅ | `lsv2_pt_...` | LangSmith API key |
| `LANGSMITH_PROJECT` | — | `ai-code-reviewer` | LangSmith project name |
| `REDIS_URL` | ✅ | `redis://localhost:6379` | Redis broker URL (Docker Compose auto-overrides this) |

### `frontend/.env`

| Variable | Required | Example | Description |
|---|---|---|---|
| `VITE_API_URL` | ✅ | `http://localhost:8000` | Backend API base URL |

---

## API reference

### Auth

| Method | Endpoint | Description |
|---|---|---|
| POST | `/auth/signup` | Email + password signup |
| POST | `/auth/login` | Email + password login |
| POST | `/auth/refresh` | Refresh access token |
| GET | `/auth/me` | Get current user |
| GET | `/auth/google` | Get Google OAuth URL |
| GET | `/auth/google/callback` | Google OAuth callback |
| GET | `/auth/github` | Get GitHub OAuth URL |
| GET | `/auth/github/callback` | GitHub OAuth callback |

### Review

| Method | Endpoint | Description |
|---|---|---|
| POST | `/review/code` | Review a code snippet |
| POST | `/review/repo` | Start a full repo review (returns `job_id`) |
| GET | `/review/status/{job_id}` | Poll repo review status + results |
| POST | `/review/feedback` | Submit thumbs up/down on a finding |

### History

| Method | Endpoint | Description |
|---|---|---|
| GET | `/history/` | All reviews for current user |
| GET | `/history/{review_id}` | Full review with findings |

### Admin (requires admin role)

| Method | Endpoint | Description |
|---|---|---|
| GET | `/admin/stats` | Platform-wide statistics |
| GET | `/admin/users` | All users |
| GET | `/admin/reviews` | All reviews |
| PATCH | `/admin/users/{id}/role` | Change a user's role |

Interactive docs: `http://localhost:8000/docs`

---

## LLMOps with LangSmith

Every agent run is automatically traced. No manual instrumentation needed — CrewAI is built on LangChain, so setting `LANGSMITH_TRACING_V2=true` captures everything.

**What LangSmith records per review:**
- Full agent reasoning chain
- Exact prompts sent to the LLM
- Tool calls (`detect_language`, `fetch_github_pr`)
- Token count and cost per agent
- End-to-end latency

View traces at [smith.langchain.com](https://smith.langchain.com) → your project.

---

## Common issues

| Problem | Fix |
|---|---|
| Login redirects to port 5173 | Set `FRONTEND_URL=http://localhost` in `backend/.env` and restart |
| `ModuleNotFoundError: No module named 'models'` | Rebuild the celery_worker container: `docker-compose up --build -d celery_worker` |
| Review stuck on "Processing" | Check celery_worker logs: `docker-compose logs celery_worker` |
| 500 on `/api/review/status` | Likely a Celery task error — check `docker-compose logs celery_worker --tail 50` |
| OAuth callback "redirect_uri_mismatch" | The callback URL registered in Google/GitHub doesn't match `BACKEND_PUBLIC_URL` |
| CORS error | `FRONTEND_URL` in `backend/.env` doesn't match the origin the browser is using |

---

*Built with FastAPI · CrewAI · LangSmith · React · Docker*