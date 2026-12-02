import logging
from collections import OrderedDict
from datetime import datetime, timezone
from threading import Lock
from time import monotonic

from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Request, status
from fastapi.security import OAuth2PasswordRequestForm

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models.user import User
from app.schemas.auth import RegisterRequest
from app.schemas.auth import TokenResponse
from app.schemas.auth import UserResponse
from app.security.security import (
    create_access_token,
    get_current_user,
    hash_password,
    pwd_context,
    require_role,
    verify_password,
)

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


logger = logging.getLogger(__name__)
_login_attempts: OrderedDict[str, tuple[float, int]] = OrderedDict()
_login_lock = Lock()
LOGIN_LIMIT = 30
LOGIN_WINDOW_SECONDS = 60


def _limit_login(request: Request) -> None:
    address = request.client.host if request.client else "unknown"
    with _login_lock:
        now = monotonic()
        window, count = _login_attempts.get(address, (now, 0))
        if now - window >= LOGIN_WINDOW_SECONDS:
            window, count = now, 0
        if count >= LOGIN_LIMIT:
            raise HTTPException(
                status_code=429,
                detail="Too many sign-in attempts. Try again shortly.",
                headers={"Retry-After": str(LOGIN_WINDOW_SECONDS)},
            )
        _login_attempts[address] = (window, count + 1)
        _login_attempts.move_to_end(address)
        if len(_login_attempts) > 4096:
            _login_attempts.popitem(last=False)


def _invalid_login():
    logger.warning("SOC sign-in rejected")
    return HTTPException(
        status_code=401,
        detail="Invalid username or password.",
        headers={"WWW-Authenticate": "Bearer"},
    )


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_role("Administrator"))],
)
def register(
    request: RegisterRequest,
    db: Session = Depends(get_db),
):
    existing = (
        db.query(User)
        .filter(
            (User.username == request.username)
            | (User.email == request.email)
        )
        .first()
    )

    if existing:
        raise HTTPException(
            status_code=400,
            detail="Username or email already exists.",
        )

    user = User(
        username=request.username,
        email=request.email,
        password_hash=hash_password(request.password),
        full_name=request.full_name,
        role="SOC Analyst",
        department="SOC",
        is_active=True,
        is_superuser=False,
    )

    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Username or email already exists.")
    db.refresh(user)

    return user


@router.post(
    "/login",
    response_model=TokenResponse,
    dependencies=[Depends(_limit_login)],
)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    user = (
        db.query(User)
        .filter(User.username == form_data.username)
        .first()
    )

    if len(form_data.password.encode()) > 72:
        raise _invalid_login()
    if user is None:
        pwd_context.dummy_verify()
        raise _invalid_login()
    if not verify_password(form_data.password, user.password_hash) or not user.is_active:
        raise _invalid_login()

    user.last_login = datetime.now(timezone.utc).replace(tzinfo=None)
    user.failed_login_attempts = 0
    db.commit()

    access_token = create_access_token(
        {
            "sub": user.username,
            "role": user.role,
        }
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }


@router.get(
    "/me",
    response_model=UserResponse,
)
def me(
    current_user: User = Depends(get_current_user),
):
    return current_user


@router.get("/ping")
def ping():
    return {
        "status": "Authentication Service Online"
    }