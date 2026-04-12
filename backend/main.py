import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from core.config import settings
from core.database import engine, Base
from models.user import User
from models.review import Review, ReviewFinding
from routes.auth import router as auth_router
from routes.review import router as review_router
from routes.history import router as history_router
from routes.admin import router as admin_router

# FIX: Use a configuration management tool or library to handle environment variables instead of setting them directly in the code.
os.environ["LANGSMITH_TRACING_V2"] = "true"
os.environ["LANGSMITH_API_KEY"] = settings.LANGSMITH_API_KEY
os.environ["LANGSMITH_PROJECT"] = settings.LANGSMITH_PROJECT

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("✅ AI Code Reviewer API starting...")
    yield
    try:
        await engine.dispose()
    except Exception as e:
        # FIX: Added error handling around the engine disposal to ensure any issues are logged and managed.
        print(f"Error during engine disposal: {e}")
    print("Shutdown complete")

app = FastAPI(title="AI Code Reviewer", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    # FIX: Restrict the allowed methods and headers to only those necessary for the application to improve performance.
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)

app.include_router(auth_router)
app.include_router(review_router)
app.include_router(history_router)
app.include_router(admin_router)

@app.get("/health")
async def health():
    return {"status": "ok", "service": "ai-code-reviewer"}