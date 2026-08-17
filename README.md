# AI Cloud Cost Detective

Built by Yaamini.

An AI-powered tool that investigates Azure cloud costs. It scans resources in an
Azure Resource Group via the Azure CLI, sends them to OpenAI for cost analysis
(over-provisioning, unused resources, misconfigurations), and shows results with
live progress, history, and copyable fix commands.

Full tech stack and architecture are in `Architecture.MD` and `RequestFlow.MD`
(carried over from the original project spec). This build implements all 5
prompts in `prompts/`.

## Stack

- Frontend: React + Vite + TypeScript + Tailwind (dark theme)
- Backend: Python FastAPI
- Auth: custom JWT (bcrypt + PyJWT)
- Cloud data: Azure CLI (`az`)
- AI analysis: OpenAI API (gpt-4o)
- Database: PostgreSQL (Azure Managed Postgres in prod, any Postgres works for local dev)
- Live progress: FastAPI WebSocket

## Prerequisites

- Azure CLI installed and logged in (`az login`)
- A PostgreSQL database (Azure Managed PostgreSQL, or local Postgres for dev)
- An OpenAI API key
- Python 3.10+
- Node.js 18+

## Setup

### Backend

```bash
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in OPENAI_API_KEY, DATABASE_URL, JWT_SECRET
uvicorn main:app --reload
```

Backend runs at `http://localhost:8000`. Tables (`users`, `analyses`) are created
automatically on startup.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at `http://localhost:5173`.

## Using it

1. Sign up / log in (JWT stored in localStorage).
2. On the Dashboard, pick an Azure resource group and click "Run Analysis."
3. A WebSocket connection streams live progress (fetching → scanning → analyzing → storing → complete).
4. The Report page shows a summary, severity-tagged issues, estimated savings, and copyable `az` fix commands.
5. Past runs are listed on the History page.

## Project structure

```
backend/
├── main.py            # FastAPI app, routes, WebSocket
├── azure_scanner.py   # az CLI wrapper (resource groups + resources)
├── ai_analyzer.py      # OpenAI cost analysis
├── db.py               # Postgres pool, tables, queries
├── auth.py              # JWT + bcrypt
├── progress.py          # WebSocket pub/sub for progress
├── requirements.txt
└── .env.example

frontend/
├── src/
│   ├── App.tsx, main.tsx
│   ├── pages/ (Login, Signup, Dashboard, Report, History)
│   ├── components/ (Navbar, ProgressTracker)
│   ├── context/AuthContext.tsx
│   └── api/client.ts
├── package.json
└── tailwind.config.js
```

## Publishing to GitHub

From inside the `ai-cloud-cost-detective` folder:

```bash
git init
git add .
git commit -m "Initial commit"
```

Create an empty repo on GitHub (github.com → New repository — don't add a README,
.gitignore, or license, since this project already has them), then:

```bash
git remote add origin https://github.com/<your-username>/ai-cloud-cost-detective.git
git branch -M main
git push -u origin main
```

If you have the `gh` CLI installed, you can skip the manual repo creation:

```bash
gh repo create ai-cloud-cost-detective --public --source=. --remote=origin --push
```

`.env` files are gitignored, so secrets won't be pushed — only `.env.example` is tracked.

## Downloading and running from GitHub

```bash
git clone https://github.com/<your-username>/ai-cloud-cost-detective.git
cd ai-cloud-cost-detective
```

Then follow the **Setup** steps above:

```bash
# Backend
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in OPENAI_API_KEY, DATABASE_URL, JWT_SECRET
uvicorn main:app --reload

# Frontend (in a second terminal)
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` — the frontend talks to the backend at `http://localhost:8000`.

## Notes / things to check before using with a real Azure subscription

- `azure_scanner.py` shells out to `az`; make sure the CLI is on `PATH` and you've
  run `az login` in the same environment as the backend process.
- OpenAI cost estimates and fix commands are AI-generated — review before running
  any suggested `az` command against production resources.
- `JWT_SECRET` in `.env.example` is a placeholder; set a strong random value.
