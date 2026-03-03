from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from motor.motor_asyncio import AsyncIOMotorClient
import os
from pathlib import Path

app = FastAPI(title="PodCraft AI", version="1.0.0")

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# MongoDB connection
MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017/podcraft")
client = AsyncIOMotorClient(MONGO_URL)
db = client.get_database()

# Create static directories
STATIC_DIR = Path("/app/backend/static")
STATIC_DIR.mkdir(exist_ok=True)
(STATIC_DIR / "podcasts").mkdir(exist_ok=True)
(STATIC_DIR / "covers").mkdir(exist_ok=True)
(STATIC_DIR / "temp").mkdir(exist_ok=True)

# Mount static files
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.on_event("startup")
async def startup_event():
    """Initialize database collections"""
    collections = await db.list_collection_names()
    if "settings" not in collections:
        await db.create_collection("settings")
    if "podcasts" not in collections:
        await db.create_collection("podcasts")
    print("✅ Database initialized")


@app.on_event("shutdown")
async def shutdown_event():
    """Close database connection"""
    client.close()
    print("✅ Database connection closed")


@app.get("/")
async def root():
    return {"message": "PodCraft AI API", "version": "1.0.0"}


@app.get("/api/health")
async def health_check():
    return {"status": "healthy"}


# Import routes
from routes import settings, models, voices, podcast

app.include_router(settings.router, prefix="/api", tags=["Settings"])
app.include_router(models.router, prefix="/api", tags=["Models"])
app.include_router(voices.router, prefix="/api", tags=["Voices"])
app.include_router(podcast.router, prefix="/api", tags=["Podcast"])
