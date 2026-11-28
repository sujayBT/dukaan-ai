# DukaanAI

Voice-first business assistant for small Indian kirana shopkeepers.
Web application (desktop + mobile browsers) — no Android app.

## Tech stack

- Frontend: React + Vite + TypeScript, responsive CSS
- Backend: Python 3.12 + FastAPI + SQLAlchemy + SQLite
- Transaction parsing: simple local rule-based parser (no AI model, no API key)
- Deployment: Docker Compose

## Run with Docker Compose (recommended)

### Development

```bash
docker compose up --build
```

- Frontend: http://localhost (port 80)
- Backend API: http://localhost:8000 (docs at http://localhost:8000/docs)
- SQLite data persists in the `dukana_data` Docker volume.

Stop: `docker compose down`

### Production

1. Copy `.env.example` to `.env` and fill in your values:

```bash
cp .env.example .env
```

2. Set a strong secret key (required in production):

```bash
# Generate a secure secret key
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

3. Edit `.env` with your production values:

```
DUKANAI_ENV=production
DUKANAI_SECRET_KEY=your-strong-secret-key-here
DUKANAI_CORS_ORIGINS=https://your-frontend-domain.com
```

4. Start the stack:

```bash
docker compose up --build
```

Stop: `docker compose down`


## Run locally (for development)

Backend:
```bash
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1   # Windows
# or: source .venv/bin/activate  # Mac/Linux
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Frontend:
```bash
cd frontend
npm install
npm run dev      # http://localhost:5173, proxies /api to http://localhost:8000
npm run build    # production build
```

No paid API key or secret is required for anything.

## Run backend tests

```bash
cd backend
pip install pytest httpx   # fastapi, sqlalchemy, uvicorn already in requirements.txt
pytest -q
```

## Features

1. Dashboard — today's sales, expenses, net balance, total transaction count, recent history (₹)
2. Voice + text transaction entry — microphone button with browser speech recognition (English India), text fallback, parsed preview, confirm before saving
3. Transaction management — create sales/expenses, list with sale/expense filter, SQLite persistence, dashboard updates immediately after save
4. Responsive, mobile-first UI with large buttons/text, loading/success/error states
5. FastAPI REST API with validation and error handling: `POST /api/transactions`, `GET /api/transactions`, `GET /api/transactions/summary`, `GET /api/transactions/parse`
6. Docker Compose with named volume for SQLite persistence

The transaction parser is a simple local rule-based parser, clearly identified as such — no fake AI claims.