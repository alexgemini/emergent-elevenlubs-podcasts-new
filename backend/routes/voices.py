from fastapi import APIRouter, HTTPException
import sys
sys.path.append('/app/backend')
from services.elevenlabs_service import ElevenLabsService
from routes.settings import get_api_key

router = APIRouter()


@router.get("/voices")
async def get_available_voices():
    """Get all voices from ElevenLabs account"""
    try:
        api_key = await get_api_key("elevenlabs_api_key")
        if not api_key:
            raise HTTPException(status_code=400, detail="ElevenLabs API key not configured")
        
        service = ElevenLabsService(api_key)
        voices = await service.get_voices()
        
        return {"voices": voices, "total": len(voices)}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching voices: {str(e)}")
