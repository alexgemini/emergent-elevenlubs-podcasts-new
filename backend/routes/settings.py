from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
import sys
sys.path.append('/app/backend')
from server import db

router = APIRouter()


class APIKeysRequest(BaseModel):
    openrouter_api_key: Optional[str] = None
    elevenlabs_api_key: Optional[str] = None
    kie_api_key: Optional[str] = None
    openrouter_model: Optional[str] = None
    kie_cover_model: Optional[str] = None


@router.post("/settings/api-keys")
async def save_api_keys(keys: APIKeysRequest):
    """Save API keys and model selections to database"""
    try:
        # Update or insert settings
        settings_data = {
            "updated_at": datetime.utcnow()
        }
        
        if keys.openrouter_api_key:
            settings_data["openrouter_api_key"] = keys.openrouter_api_key
        if keys.elevenlabs_api_key:
            settings_data["elevenlabs_api_key"] = keys.elevenlabs_api_key
        if keys.kie_api_key:
            settings_data["kie_api_key"] = keys.kie_api_key
        if keys.openrouter_model:
            settings_data["openrouter_model"] = keys.openrouter_model
        if keys.kie_cover_model:
            settings_data["kie_cover_model"] = keys.kie_cover_model
        
        await db.settings.update_one(
            {"_id": "api_keys"},
            {"$set": settings_data},
            upsert=True
        )
        
        return {"message": "Settings saved successfully", "success": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/settings/api-keys")
async def get_api_keys():
    """Get API keys status and model selections"""
    try:
        settings = await db.settings.find_one({"_id": "api_keys"})
        
        if not settings:
            return {
                "openrouter_configured": False,
                "elevenlabs_configured": False,
                "kie_configured": False,
                "openrouter_model": "anthropic/claude-3.5-sonnet",
                "kie_cover_model": "nano-banana-2"
            }
        
        return {
            "openrouter_configured": bool(settings.get("openrouter_api_key")),
            "elevenlabs_configured": bool(settings.get("elevenlabs_api_key")),
            "kie_configured": bool(settings.get("kie_api_key")),
            "openrouter_model": settings.get("openrouter_model", "anthropic/claude-3.5-sonnet"),
            "kie_cover_model": settings.get("kie_cover_model", "nano-banana-2"),
            "updated_at": settings.get("updated_at")
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


async def get_model_setting(setting_name: str, default_value: str) -> str:
    """Helper function to get model setting"""
    settings = await db.settings.find_one({"_id": "api_keys"})
    if not settings:
        return default_value
    return settings.get(setting_name, default_value)


async def get_api_key(key_name: str) -> Optional[str]:
    """Helper function to get specific API key"""
    settings = await db.settings.find_one({"_id": "api_keys"})
    if not settings:
        return None
    return settings.get(key_name)
