from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional
from core.security import decode_token
from core.database import get_db
from models.user import User, UserRole

# auto_error=False means FastAPI won't automatically 401 when header is missing —
# we handle the fallback to cookie ourselves below.
bearer_scheme = HTTPBearer(auto_error=False)

async def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db)
) -> User:
    """
    Resolves the authenticated user from either:
      1. Authorization: Bearer <token>  header  (email/password login — token stored in localStorage)
      2. access_token HTTP-only cookie           (OAuth login — no localStorage token)
    This dual-source approach means both login methods work seamlessly.
    """
    # Priority 1: Bearer header (email/password users)
    token = credentials.credentials if credentials else None

    # Priority 2: HTTP-only cookie (OAuth users who have no localStorage token)
    if not token:
        token = request.cookies.get("access_token")

    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")

    payload = decode_token(token)
    if not payload or payload.get("type") != "access":
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    result = await db.execute(select(User).where(User.id == payload.get("sub")))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found")
    return user


def require_role(*roles: UserRole):
    async def checker(current_user: User = Depends(get_current_user)):
        if current_user.role not in roles:
            raise HTTPException(
                status_code=403,
                detail=f"Required roles: {[r.value for r in roles]}"
            )
        return current_user
    return checker