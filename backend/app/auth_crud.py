"""Authentication CRUD operations."""

from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app import models
from app.auth_schemas import UserCreate
from app.database import now_ist
from app.security import hash_password


def get_user_by_username(db: Session, username: str) -> Optional[models.User]:
    return db.query(models.User).filter(models.User.username == username).first()


def create_user(db: Session, user_in: UserCreate) -> models.User:
    db_user = models.User(
        username=user_in.username,
        password_hash=hash_password(user_in.password),
        created_at=now_ist(),
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user