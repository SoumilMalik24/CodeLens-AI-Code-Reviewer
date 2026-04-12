from pydantic_settings import BaseSettings
from typing import List, Optional

class Settings(BaseSettings):
    # ── Core ──────────────────────────────────────────────────────────────────
    DATABASE_URL: str
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # ── URLs  ─────────────────────────────────────────────────────────────────
    # These two drive everything else — set them in .env and nothing else needs changing.

    # Where users reach the frontend (browser URL)
    FRONTEND_URL: str = "http://localhost:5173"

    # The backend's own public URL — used to build OAuth callback URIs.
    # In Docker this is still the host-facing port, e.g. http://localhost:8000
    # because GitHub/Google redirect the *browser* here, not the nginx container.
    BACKEND_PUBLIC_URL: str = "http://localhost:8000"

    # ── Google OAuth ──────────────────────────────────────────────────────────
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    # If not set explicitly, derived from BACKEND_PUBLIC_URL
    GOOGLE_REDIRECT_URI: Optional[str] = None

    # ── GitHub OAuth ──────────────────────────────────────────────────────────
    GITHUB_CLIENT_ID: str = ""
    GITHUB_CLIENT_SECRET: str = ""
    # If not set explicitly, derived from BACKEND_PUBLIC_URL
    GITHUB_REDIRECT_URI: Optional[str] = None
    GITHUB_TOKEN: str = ""

    # ── AI / Tracing ──────────────────────────────────────────────────────────
    OPENAI_API_KEY: str = ""
    LANGSMITH_TRACING_V2: str = "true"
    LANGSMITH_API_KEY: str = ""
    LANGSMITH_PROJECT: str = "ai-code-reviewer"

    # ── Infrastructure ────────────────────────────────────────────────────────
    REDIS_URL: str = "redis://localhost:6379"

    # ── Derived properties (auto-computed, no manual config needed) ────────────

    @property
    def google_callback_uri(self) -> str:
        """OAuth callback URL for Google — auto-derived from BACKEND_PUBLIC_URL."""
        return self.GOOGLE_REDIRECT_URI or f"{self.BACKEND_PUBLIC_URL}/auth/google/callback"

    @property
    def github_callback_uri(self) -> str:
        """OAuth callback URL for GitHub — auto-derived from BACKEND_PUBLIC_URL."""
        return self.GITHUB_REDIRECT_URI or f"{self.BACKEND_PUBLIC_URL}/auth/github/callback"

    @property
    def allowed_origins(self) -> List[str]:
        """CORS origins — always includes FRONTEND_URL.
        In Docker, nginx and the backend are on different internal ports, so we
        include both localhost variants to cover every access pattern."""
        origins = {
            self.FRONTEND_URL,
            "http://localhost",
            "http://localhost:80",
            "http://localhost:5173",  # Vite dev server
        }
        return list(origins)

    class Config:
        env_file = ".env"

settings = Settings()