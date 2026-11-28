import os
from zoneinfo import ZoneInfo

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./data/dukana.db")

# Indian Standard Time — used for all shopkeeper-facing dates and summaries.
IST = ZoneInfo("Asia/Kolkata")

# SQLite needs check_same_thread=False so FastAPI/uvicorn can use the same
# connection across request threads.
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """FastAPI dependency that yields a SQLAlchemy session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def now_ist():
    """Current date/time in Asia/Kolkata."""
    from datetime import datetime

    return datetime.now(IST)