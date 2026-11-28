import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, transactions
from app.database import Base, engine
from app.migrate import run_migration


# Ensure the directory holding the SQLite file exists (created as a Docker
# volume mount at /app/data, or ./data when running locally). Derive it from
# DATABASE_URL so it matches where SQLAlchemy will actually create the file.
_db_url = os.getenv("DATABASE_URL", "sqlite:///./data/dukana.db")
if _db_url.startswith("sqlite:///"):
    _db_rel_path = _db_url[len("sqlite:///") :]
    _db_dir = os.path.dirname(os.path.abspath(_db_rel_path))
    if _db_dir:
        os.makedirs(_db_dir, exist_ok=True)

# Create tables that don't exist yet. NOTE: create_all() does NOT add columns
# to existing tables, so we also run the migration below to safely add the
# owner_id column to pre-authentication databases.
Base.metadata.create_all(bind=engine)

# Run idempotent migration: adds owner_id column to existing transactions
# table and creates users table if missing. Existing data is preserved.
run_migration()

app = FastAPI(
    title="DukaanAI",
    description="Voice-first business assistant for small Indian kirana shopkeepers.",
    version="1.0.0",
)

# CORS configuration.
# Origins are read from the DUKANAI_CORS_ORIGINS environment variable as a
# comma-separated list. In production (DUKANAI_ENV=production) the wildcard is
# not allowed — specific origins must be configured. In development, localhost
# origins are permitted by default.
_env = os.getenv("DUKANAI_ENV", "development").lower()
_default_origins = "http://localhost:5173,http://127.0.0.1:5173"
_cors_origins_raw = os.getenv("DUKANAI_CORS_ORIGINS", _default_origins if _env != "production" else "")
_cors_origins = [o.strip() for o in _cors_origins_raw.split(",") if o.strip()]

if _env == "production" and not _cors_origins:
    raise RuntimeError(
        "DUKANAI_CORS_ORIGINS is required in production. "
        "Set it to a comma-separated list of allowed frontend origins."
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(transactions.router, prefix="/api")


@app.get("/", tags=["health"])
def root():
    return {"name": "DukaanAI", "version": "1.0.0"}


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok"}