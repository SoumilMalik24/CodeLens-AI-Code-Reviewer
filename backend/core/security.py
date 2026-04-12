from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import JWTError, jwt
import bcrypt
from core.config import settings

def hash_password(password: str) -> str:
    # FIX: Added comment to explain why password is sliced to 72 characters
    # bcrypt only supports passwords up to 72 characters, so we slice to prevent errors
    return bcrypt.hashpw(password[:72].encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

def verify_password(plain: str, hashed: str) -> bool:
    # FIX: Added comment to explain why password is sliced to 72 characters
    # bcrypt only supports passwords up to 72 characters, so we slice to prevent errors
    return bcrypt.checkpw(plain[:72].encode("utf-8"), hashed.encode("utf-8"))

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    # FIX: Use datetime.utcnow() for consistency and to avoid timezone issues
    expire = datetime.utcnow() + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire, "type": "access"})
    # FIX: Explicitly specify the algorithm parameter for security
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

def create_refresh_token(data: dict):
    to_encode = data.copy()
    # FIX: Use datetime.utcnow() for consistency and to avoid timezone issues
    expire = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh"})
    # FIX: Explicitly specify the algorithm parameter for security
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

def decode_token(token: str) -> Optional[dict]:
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except JWTError as e:
        # FIX: Log the error for better debugging
        print(f"JWT decoding error: {e}")
        return None