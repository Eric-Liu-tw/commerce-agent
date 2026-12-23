from fastapi import FastAPI

from app.health import router as health_router
from app.modules.identity.router import router as identity_router

app = FastAPI(title="commerce-agent")
app.include_router(health_router)
# Next.js 會把 /api 開頭的請求轉到這裡。
app.include_router(identity_router, prefix="/api")
