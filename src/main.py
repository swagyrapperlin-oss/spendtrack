from fastapi import FastAPI
from contextlib import asynccontextmanager
from src.interfaces.telegram_webhook import router as webhook_router
from src.config.settings import settings
from src.infrastructure.database import engine
from src.infrastructure.models import Base

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Auto create tabel pas startup
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield

app = FastAPI(
    title="SpendTrack AI Chatbot Core",
    version="1.0.0",
    docs_url="/api/v1/docs" if settings.APP_ENV != "production" else None,
    lifespan=lifespan
)

# Register router webhook
app.include_router(webhook_router, prefix="/api/v1")

@app.get("/health", status_code=200)
async def health_check_probe():
    # Buat health check
    return {"status": "healthy", "service": "spendtrack-core"}