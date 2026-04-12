import os
import httpx
from fastapi import APIRouter, Depends, HTTPException, status, Response, Cookie
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, EmailStr
from typing import Optional
from core.database import get_db
from core.security import hash_password, verify_password, create_access_token, create_refresh_token, decode_token
from core.config import settings
from models.user import User, UserRole

router = APIRouter(prefix="/auth", tags=["auth"])

@router.get("/me")
async def get_me(
    db: AsyncSession = Depends(get_db),
    access_token: Optional[str] = Cookie(default=None),
):
    """
    Returns the currently authenticated user by reading the HTTP-only cookie.
    Used by the frontend after OAuth redirects to verify the session.
    """
    if not access_token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    payload = decode_token(access_token)
    if not payload or payload.get("type") != "access":
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    result = await db.execute(select(User).where(User.id == payload.get("sub")))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found")
    return {
        "id": str(user.id),
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role.value,
        "github_connected": user.github_access_token is not None,
    }


class SignupRequest(BaseModel):
    email: EmailStr
    password: str
    full_name: str

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    role: str

class RefreshRequest(BaseModel):
    refresh_token: str

@router.post("/signup", response_model=TokenResponse)
async def signup(body: SignupRequest, response: Response, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == body.email))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        email=body.email,
        full_name=body.full_name,
        hashed_password=hash_password(body.password),
        role=UserRole.DEVELOPER
    )
    db.add(user)
    await db.flush()

    token_data = {"sub": str(user.id), "role": user.role.value}
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)

    _set_auth_cookies(response, access_token, refresh_token)
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        role=user.role.value
    )

@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, response: Response, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == body.email))
    user = result.scalar_one_or_none()

    if not user or not user.hashed_password or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token_data = {"sub": str(user.id), "role": user.role.value}
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)

    _set_auth_cookies(response, access_token, refresh_token)
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        role=user.role.value
    )

@router.post("/refresh", response_model=TokenResponse)
async def refresh(body: RefreshRequest, response: Response, db: AsyncSession = Depends(get_db)):
    payload = decode_token(body.refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    result = await db.execute(select(User).where(User.id == payload["sub"]))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    token_data = {"sub": str(user.id), "role": user.role.value}
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)

    _set_auth_cookies(response, access_token, refresh_token)
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        role=user.role.value
    )

@router.get("/google")
async def google_login():
    url = (
        "https://accounts.google.com/o/oauth2/v2/auth"
        f"?client_id={settings.GOOGLE_CLIENT_ID}"
        f"&redirect_uri={settings.google_callback_uri}"
        "&response_type=code"
        "&scope=openid email profile"
    )
    return {"url": url}

@router.get("/google/callback")
async def google_callback(code: str, db: AsyncSession = Depends(get_db)):
    async with httpx.AsyncClient() as client:
        token_res = await client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "redirect_uri": settings.google_callback_uri,
                "grant_type": "authorization_code",
            }
        )
        token_data = token_res.json()

        user_res = await client.get(
            "https://www.googleapis.com/oauth2/v2/userinfo",
            headers={"Authorization": f"Bearer {token_data['access_token']}"}
        )
        user_info = user_res.json()

    result = await db.execute(select(User).where(User.email == user_info["email"]))
    user = result.scalar_one_or_none()

    if not user:
        user = User(
            email=user_info["email"],
            full_name=user_info.get("name"),
            google_id=user_info["id"],
            role=UserRole.DEVELOPER
        )
        db.add(user)
        await db.flush()

    token_data = {"sub": str(user.id), "role": user.role.value}
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)

    # Build redirect URL — tokens are passed to frontend only via HTTP-only cookies.
    # The role is safe to expose as a query param (it is not a secret).
    frontend_redirect = RedirectResponse(
        url=f"{settings.FRONTEND_URL}/auth/callback?role={user.role.value}"
    )
    _set_auth_cookies(frontend_redirect, access_token, refresh_token)
    return frontend_redirect

@router.get("/github")
async def github_login():
    """
    Returns the GitHub OAuth consent URL.
    We request the 'repo' scope which gives us permission to:
    - Fork repositories
    - Read repository contents
    - Create branches and push code
    - Open pull requests
    Without this scope we can only read public repos.
    """
    url = (
        "https://github.com/login/oauth/authorize"
        f"?client_id={settings.GITHUB_CLIENT_ID}"
        f"&redirect_uri={settings.github_callback_uri}"
        "&scope=repo user:email"
    )
    return {"url": url}


# ── Helper: set tokens as HTTP-only, Secure cookies ──
def _set_auth_cookies(response: Response, access_token: str, refresh_token: str):
    """Attaches tokens as HTTP-only cookies so they are never exposed
    in URL query strings, browser history, or server referrer logs."""
    is_secure = not settings.FRONTEND_URL.startswith("http://localhost")
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=is_secure,
        samesite="none",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=is_secure,
        samesite="none",
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
    )

@router.get("/github/callback")
async def github_callback(code: str, db: AsyncSession = Depends(get_db)):
    """
    GitHub redirects here after user authorizes.
    We exchange the code for an access token, fetch the user's GitHub
    profile, then either create a new user or update the existing one
    with their GitHub token. This token is what lets us create PRs later.
    """
    async with httpx.AsyncClient() as client:
        # Step 1 — exchange code for access token
        token_res = await client.post(
            "https://github.com/login/oauth/access_token",
            headers={"Accept": "application/json"},
            data={
                "client_id": settings.GITHUB_CLIENT_ID,
                "client_secret": settings.GITHUB_CLIENT_SECRET,
                "code": code,
            }
        )
        token_data = token_res.json()
        github_token = token_data.get("access_token")

        if not github_token:
            raise HTTPException(status_code=400, detail="GitHub auth failed")

        # Step 2 — use token to get user's GitHub profile
        user_res = await client.get(
            "https://api.github.com/user",
            headers={"Authorization": f"Bearer {github_token}"}
        )
        github_user = user_res.json()

        # Step 3 — get user's primary email
        email_res = await client.get(
            "https://api.github.com/user/emails",
            headers={"Authorization": f"Bearer {github_token}"}
        )
        emails = email_res.json()
        primary_email = next(
            (e["email"] for e in emails if e.get("primary")),
            github_user.get("email")
        )

    if not primary_email:
        raise HTTPException(status_code=400, detail="Could not get email from GitHub")

    # Step 4 — find or create user in our database
    result = await db.execute(select(User).where(User.email == primary_email))
    user = result.scalar_one_or_none()

    if not user:
        user = User(
            email=primary_email,
            full_name=github_user.get("name") or github_user.get("login"),
            role=UserRole.DEVELOPER,
            github_access_token=github_token,
            github_username=github_user.get("login")
        )
        db.add(user)
        await db.flush()
    else:
        # Update GitHub token — it can change on re-auth
        user.github_access_token = github_token
        user.github_username = github_user.get("login")

    await db.commit()

    token_data = {"sub": str(user.id), "role": user.role.value}
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)

    # Deliver tokens as HTTP-only cookies; only non-secret role goes in URL.
    github_redirect = RedirectResponse(
        url=f"{settings.FRONTEND_URL}/auth/callback"
            f"?role={user.role.value}"
            f"&github_connected=true"
    )
    _set_auth_cookies(github_redirect, access_token, refresh_token)
    return github_redirect