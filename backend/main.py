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

os.environ["LANGSMITH_TRACING_V2"] = "true"
os.environ["LANGSMITH_API_KEY"] = settings.LANGSMITH_API_KEY
os.environ["LANGSMITH_PROJECT"] = settings.LANGSMITH_PROJECT

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("✅ AI Code Reviewer API starting...")
    yield
    await engine.dispose()
    print("Shutdown complete")

app = FastAPI(title="AI Code Reviewer", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(review_router)
app.include_router(history_router)
app.include_router(admin_router)

@app.get("/health")
async def health():
    return {"status": "ok", "service": "ai-code-reviewer"}