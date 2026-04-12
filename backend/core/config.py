from pydantic_settings import BaseSettings

# FIX: Added type hints for all class variables to ensure type safety and clarity.
class Settings(BaseSettings):
    DATABASE_URL: str
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/auth/google/callback"
    FRONTEND_URL: str = "http://localhost:5173"

    OPENAI_API_KEY: str = ""

    # FIX: Changed LANGSMITH_TRACING_V2 to a boolean type for clarity and correctness.
    LANGSMITH_TRACING_V2: bool = True
    LANGSMITH_API_KEY: str = ""
    LANGSMITH_PROJECT: str = "ai-code-reviewer"

    GITHUB_TOKEN: str = ""
    REDIS_URL: str = "redis://localhost:6379"

    GITHUB_CLIENT_ID: str = ""
    GITHUB_CLIENT_SECRET: str = ""

    class Config:
        # FIX: Added a comment to clarify the purpose of env_file.
        # Specifies the file from which to load environment variables.
        env_file = ".env"

# FIX: Added a comment to explain the instantiation of the Settings class.
# Instantiate the Settings class to load configuration from environment variables.
settings = Settings()