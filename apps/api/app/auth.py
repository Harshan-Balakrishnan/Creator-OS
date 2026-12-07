import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.config import get_settings
from app.db import engine
from app.rate_limit import enforce_rate_limit
from app.security import csrf_matches, hash_password, new_secret, sha256_hex, verify_password

router = APIRouter(prefix="/api/v1/auth", tags=["authentication"])
settings = get_settings()
SESSION_COOKIE = "creator_os_session"
CSRF_COOKIE = "creator_os_csrf"


class RegisterRequest(BaseModel):
    email: EmailStr
    display_name: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=12, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class AuthenticatedUser(BaseModel):
    id: str
    email: str
    display_name: str | None
    status: str
    csrf_token_hash: str


def _set_auth_cookies(response: Response, session_token: str, csrf_token: str) -> None:
    max_age = settings.session_ttl_hours * 60 * 60
    common = {
        "max_age": max_age,
        "secure": settings.cookie_secure,
        "samesite": "lax",
    }
    response.set_cookie(
        SESSION_COOKIE,
        session_token,
        httponly=True,
        path="/api/v1",
        **common,
    )
    response.set_cookie(
        CSRF_COOKIE,
        csrf_token,
        httponly=False,
        path="/",
        **common,
    )


def _clear_auth_cookies(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE, path="/api/v1", secure=settings.cookie_secure, httponly=True, samesite="lax")
    response.delete_cookie(CSRF_COOKIE, path="/", secure=settings.cookie_secure, httponly=False, samesite="lax")


def require_pre_auth_csrf(request: Request) -> None:
    cookie_value = request.cookies.get(CSRF_COOKIE)
    header_value = request.headers.get("x-csrf-token")
    if not cookie_value or not header_value or not secrets.compare_digest(cookie_value, header_value):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF validation failed.")


async def get_current_user(request: Request) -> AuthenticatedUser:
    session_token = request.cookies.get(SESSION_COOKIE)
    if not session_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Please sign in.")

    async with engine.begin() as connection:
        result = await connection.execute(
            text("SELECT * FROM app.auth_resolve_session(CAST(:token_hash AS CHAR(64)))"),
            {"token_hash": sha256_hex(session_token)},
        )
        row: Any = result.mappings().first()

    if row is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Your session has expired. Please sign in again.")

    return AuthenticatedUser(
        id=str(row["user_id"]),
        email=row["email"],
        display_name=row["display_name"],
        status=row["user_status"],
        csrf_token_hash=row["csrf_token_hash"].strip(),
    )


async def require_authenticated_csrf(
    request: Request,
    user: AuthenticatedUser = Depends(get_current_user),
) -> AuthenticatedUser:
    if not csrf_matches(
        request.cookies.get(CSRF_COOKIE),
        request.headers.get("x-csrf-token"),
        user.csrf_token_hash,
    ):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF validation failed.")
    return user


@router.get("/csrf")
async def csrf_bootstrap(request: Request, response: Response) -> dict[str, str]:
    existing_token = request.cookies.get(CSRF_COOKIE)
    if existing_token:
        return {"csrf_token": existing_token}

    token = new_secret()
    response.set_cookie(
        CSRF_COOKIE,
        token,
        max_age=settings.session_ttl_hours * 60 * 60,
        secure=settings.cookie_secure,
        httponly=False,
        samesite="lax",
        path="/",
    )
    return {"csrf_token": token}


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    _: None = Depends(require_pre_auth_csrf),
) -> dict[str, Any]:
    await enforce_rate_limit(request, "register", limit=5, window_seconds=3600)

    try:
        password_hash = hash_password(payload.password)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    session_token = new_secret()
    csrf_token = new_secret()
    expires_at = datetime.now(UTC) + timedelta(hours=settings.session_ttl_hours)

    try:
        async with engine.begin() as connection:
            result = await connection.execute(
                text("SELECT * FROM app.auth_register_user(:email, :display_name, :password_hash)"),
                {
                    "email": str(payload.email),
                    "display_name": payload.display_name,
                    "password_hash": password_hash,
                },
            )
            user = result.mappings().one()
            await connection.execute(
                text(
                    "SELECT app.auth_create_session("
                    ":user_id, CAST(:token_hash AS CHAR(64)), "
                    "CAST(:csrf_hash AS CHAR(64)), :expires_at)"
                ),
                {
                    "user_id": user["user_id"],
                    "token_hash": sha256_hex(session_token),
                    "csrf_hash": sha256_hex(csrf_token),
                    "expires_at": expires_at,
                },
            )
    except IntegrityError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.") from exc

    _set_auth_cookies(response, session_token, csrf_token)
    return {
        "user": {
            "id": str(user["user_id"]),
            "email": user["email"],
            "display_name": user["display_name"],
            "status": user["status"],
        },
        "csrf_token": csrf_token,
    }


@router.post("/login")
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    _: None = Depends(require_pre_auth_csrf),
) -> dict[str, Any]:
    await enforce_rate_limit(request, "login", limit=10, window_seconds=900)

    async with engine.begin() as connection:
        result = await connection.execute(
            text("SELECT * FROM app.auth_get_user_by_email(:email)"),
            {"email": str(payload.email)},
        )
        user = result.mappings().first()

    if (
        user is None
        or user["status"] != "active"
        or not verify_password(user["password_hash"] or "", payload.password)
    ):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Email or password is incorrect.")

    session_token = new_secret()
    csrf_token = new_secret()
    expires_at = datetime.now(UTC) + timedelta(hours=settings.session_ttl_hours)

    async with engine.begin() as connection:
        await connection.execute(
            text(
                "SELECT app.auth_create_session("
                ":user_id, CAST(:token_hash AS CHAR(64)), "
                "CAST(:csrf_hash AS CHAR(64)), :expires_at)"
            ),
            {
                "user_id": user["user_id"],
                "token_hash": sha256_hex(session_token),
                "csrf_hash": sha256_hex(csrf_token),
                "expires_at": expires_at,
            },
        )

    _set_auth_cookies(response, session_token, csrf_token)
    return {
        "user": {
            "id": str(user["user_id"]),
            "email": user["email"],
            "display_name": user["display_name"],
            "status": user["status"],
        },
        "csrf_token": csrf_token,
    }


@router.get("/me")
async def me(user: AuthenticatedUser = Depends(get_current_user)) -> dict[str, Any]:
    return {
        "user": {
            "id": user.id,
            "email": user.email,
            "display_name": user.display_name,
            "status": user.status,
        }
    }


@router.post("/logout")
async def logout(
    request: Request,
    response: Response,
    user: AuthenticatedUser = Depends(require_authenticated_csrf),
) -> dict[str, bool]:
    session_token = request.cookies.get(SESSION_COOKIE)
    if session_token:
        async with engine.begin() as connection:
            await connection.execute(
                text("SELECT app.auth_revoke_session(CAST(:token_hash AS CHAR(64)))"),
                {"token_hash": sha256_hex(session_token)},
            )
    _clear_auth_cookies(response)
    return {"success": True}
