import asyncio
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Depends
from fastapi import HTTPException
from fastapi import status, WebSocket, WebSocketDisconnect
from fastapi.security import OAuth2PasswordBearer

import jwt
from jwt import InvalidTokenError

from passlib.context import CryptContext

from sqlalchemy.orm import Session

from app.database.db import SessionLocal, get_db
from app.models.user import User


SECRET_KEY = os.environ.get("SOC_JWT_SECRET") or secrets.token_urlsafe(48)
if len(SECRET_KEY.encode()) < 32 or SECRET_KEY.startswith("CHANGE-THIS"):
    raise RuntimeError("SOC_JWT_SECRET must be a strong secret of at least 32 bytes.")

ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.environ.get(
        "SOC_ALLOWED_ORIGINS", "http://127.0.0.1:5173,http://localhost:5173"
    ).split(",")
    if origin.strip()
]
if "*" in ALLOWED_ORIGINS:
    raise RuntimeError("SOC_ALLOWED_ORIGINS must contain explicit origins.")

ALGORITHM = "HS256"

ACCESS_TOKEN_EXPIRE_MINUTES = 60


pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
)

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/auth/login"
)


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str,
) -> bool:
    return pwd_context.verify(
        plain_password,
        hashed_password,
    )


def create_access_token(
    data: dict,
    expires_delta: Optional[timedelta] = None,
):
    payload = data.copy()

    expire = datetime.now(timezone.utc) + (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )

    payload.update(
        {
            "exp": expire,
        }
    )

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM,
    )


def decode_token(token: str):

    try:

        return jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"require": ["exp", "sub"]},
        )

    except InvalidTokenError:

        return None


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
):

    payload = decode_token(token)

    if payload is None:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        )

    username = payload.get("sub")

    if username is None:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        )

    user = (
        db.query(User)
        .filter(User.username == username)
        .first()
    )

    if user is None or not user.is_active:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        )

    return user


def require_role(*roles):

    def dependency(
        current_user: User = Depends(get_current_user),
    ):

        if current_user.role not in roles:

            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions.",
            )

        return current_user

    return dependency

def _websocket_token_lifetime(token: str) -> float:
    with SessionLocal() as db:
        get_current_user(token=token, db=db)
    return max(0, decode_token(token)["exp"] - datetime.now(timezone.utc).timestamp())


async def authenticate_websocket(websocket: WebSocket) -> float | None:
    origin = websocket.headers.get("origin")
    if origin is not None and origin not in ALLOWED_ORIGINS:
        await websocket.close(code=1008)
        return None
    await websocket.accept()
    try:
        token = await asyncio.wait_for(websocket.receive_text(), timeout=5)
        if not 0 < len(token) <= 2048:
            raise ValueError("Invalid token length")
        lifetime = await asyncio.to_thread(_websocket_token_lifetime, token)
        if lifetime <= 0:
            raise ValueError("Expired token")
    except WebSocketDisconnect:
        return None
    except (TimeoutError, ValueError, KeyError, TypeError, HTTPException):
        await websocket.close(code=1008)
        return None
    await websocket.send_json({"type": "authenticated"})
    return lifetime
