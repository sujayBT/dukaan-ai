"""Authentication API routes.

Endpoints:
- POST /api/auth/register  - create a new shop owner account
- POST /api/auth/login     - authenticate and set HttpOnly session cookie
- POST /api/auth/logout    - clear the session cookie
- GET  /api/auth/me        - return the current authenticated user
"""

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app import auth_crud, models, security
from app.auth_schemas import LoginRequest, TokenData, UserCreate, UserOut
from app.database import get_db
from app.security import SECRET_KEY, ALGORITHM, IS_PRODUCTION

router = APIRouter(prefix="/auth")


def get_current_user(
    request: Request, db: Session = Depends(get_db)
) -> models.User:
    """Dependency that returns the current authenticated user from the session cookie.

    The token is read from the `session_token` HttpOnly cookie. If missing or
    invalid, raises HTTP 401.
    """
    session_token = request.cookies.get("session_token")
    if not session_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )
    try:
        payload = jwt.decode(session_token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str | None = payload.get("sub")
        if username is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid session",
            )
        token_data = TokenData(username=username)
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session",
        )

    user = auth_crud.get_user_by_username(db, token_data.username)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    return user


@router.post("/register", response_model=UserOut, status_code=201, tags=["auth"])
def register(user_in: UserCreate, db: Session = Depends(get_db)):
    """Register a new shop owner account."""
    existing = auth_crud.get_user_by_username(db, user_in.username)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already registered",
        )
    return auth_crud.create_user(db, user_in)


@router.post("/login", response_model=dict, tags=["auth"])
def login(
    response: Response,
    login_in: LoginRequest,
    db: Session = Depends(get_db),
):
    """Authenticate and set an HttpOnly session cookie."""
    user = auth_crud.get_user_by_username(db, login_in.username)
    if not user or not security.verify_password(login_in.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
        )

    token = security.create_access_token(data={"sub": user.username})
    response.set_cookie(
        key="session_token",
        value=token,
        httponly=True,
        secure=security.IS_PRODUCTION,  # True in production (HTTPS), False in dev
        samesite="lax",
        max_age=60 * 60 * 24 * 7,  # 7 days
        path="/",
    )
    return {"access_token": token, "token_type": "bearer"}


@router.post("/logout", tags=["auth"])
def logout(response: Response):
    """Clear the session cookie."""
    response.delete_cookie(
        key="session_token",
        path="/",
        secure=security.IS_PRODUCTION,
        samesite="lax",
    )
    return {"message": "Logged out"}


@router.get("/me", response_model=UserOut, tags=["auth"])
def get_me(current_user: models.User = Depends(get_current_user)):
    """Return the currently authenticated user."""
    return current_user