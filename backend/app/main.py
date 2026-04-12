from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import create_tables
from app.api.routes import auth, telegram, chats, analytics, ws


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create DB tables on startup
    await create_tables()
    yield


app = FastAPI(
    title="The Seer",
    description="Telegram crypto call tracker – hit rates, multipliers & live prices",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL, "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(auth.router, prefix="/api")
app.include_router(telegram.router, prefix="/api")
app.include_router(chats.router, prefix="/api")
app.include_router(analytics.router, prefix="/api")
app.include_router(ws.router)   # WebSocket – no /api prefix


@app.get("/health")
async def health():
    return {"status": "ok"}
