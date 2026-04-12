import os
import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, EmailStr
from core.database import get_db
from core.security import hash_password, verify_password, create_access_token, create_refresh_token, decode_token
from core.config import settings
from models.user import User, UserRole

router = APIRouter(prefix="/auth", tags=["auth"])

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
async def signup(body: SignupRequest, db: AsyncSession = Depends(get_db)):
    # FIX: Ensure that user inputs are validated and sanitized before being used in queries.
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
    return TokenResponse(
        access_token=create_access_token(token_data),
        refresh_token=create_refresh_token(token_data),
        role=user.role.value
    )

@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == body.email))
    user = result.scalar_one_or_none()

    if not user or not user.hashed_password or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token_data = {"sub": str(user.id), "role": user.role.value}
    return TokenResponse(
        access_token=create_access_token(token_data),
        refresh_token=create_refresh_token(token_data),
        role=user.role.value
    )

@router.post("/refresh", response_model=TokenResponse)
async def refresh(body: RefreshRequest, db: AsyncSession = Depends(get_db)):
    payload = decode_token(body.refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    result = await db.execute(select(User).where(User.id == payload["sub"]))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    token_data = {"sub": str(user.id), "role": user.role.value}
    return TokenResponse(
        access_token=create_access_token(token_data),
        refresh_token=create_refresh_token(token_data),
        role=user.role.value
    )

@router.get("/google")
async def google_login():
    url = (
        "https://accounts.google.com/o/oauth2/v2/auth"
        f"?client_id={settings.GOOGLE_CLIENT_ID}"
        f"&redirect_uri={settings.GOOGLE_REDIRECT_URI}"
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
                # FIX: Use environment variables or a secure vault to store sensitive information like client secrets.
                "client_secret": os.getenv("GOOGLE_CLIENT_SECRET"),
                "redirect_uri": settings.GOOGLE_REDIRECT_URI,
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

    frontend_url = (
        f"{settings.FRONTEND_URL}/auth/callback"
        f"?access_token={access_token}"
        f"&refresh_token={refresh_token}"
        f"&role={user.role.value}"
    )
    return RedirectResponse(url=frontend_url)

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
        # FIX: Use configuration files or environment variables to manage URLs.
        f"&redirect_uri={os.getenv('GITHUB_REDIRECT_URI')}"
        "&scope=repo user:email"
    )
    return {"url": url}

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
                # FIX: Use environment variables or a secure vault to store sensitive information like client secrets.
                "client_secret": os.getenv("GITHUB_CLIENT_SECRET"),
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

    return RedirectResponse(
        url=f"{settings.FRONTEND_URL}/auth/callback"
            f"?access_token={access_token}"
            f"&refresh_token={refresh_token}"
            f"&role={user.role.value}"
            f"&github_connected=true"
    )