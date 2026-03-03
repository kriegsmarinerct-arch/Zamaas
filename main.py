"""
ZAMAS ARTISTIC CORPORATION - Backend API
FastAPI + JSON Database
"""
import os
import sys
import asyncio
from contextlib import asynccontextmanager

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.db.json_db import db
from app.services.automation_service import automation_service

from app.api import auth, artworks, orders, invoices, coupons, notifications, favorites, admin

async def run_automation_loop():
    while True:
        try:
            await automation_service.run_automation_cycle()
        except Exception as e:
            print(f"Error en automatizacion: {e}")
        await asyncio.sleep(300)

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Iniciando Zamas Artistic Corporation API...")
    os.makedirs(settings.DATA_DIR, exist_ok=True)
    os.makedirs("./uploads/artworks", exist_ok=True)
    os.makedirs("./uploads/comprobantes", exist_ok=True)
    os.makedirs("./uploads/profiles", exist_ok=True)
    
    automation_task = asyncio.create_task(run_automation_loop())
    yield
    automation_task.cancel()

app = FastAPI(
    title="Zamas Artistic Corporation API",
    description="Sistema profesional de ventas + Facturacion electronica",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

app.include_router(auth.router)
app.include_router(artworks.router)
app.include_router(orders.router)
app.include_router(invoices.router)
app.include_router(coupons.router)
app.include_router(notifications.router)
app.include_router(favorites.router)
app.include_router(admin.router)

@app.get("/")
async def root():
    return {
        "name": "Zamas Artistic Corporation API",
        "version": "1.0.0",
        "status": "running",
        "environment": settings.ENVIRONMENT
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=settings.DEBUG)
