from fastapi import APIRouter, HTTPException
import sys
sys.path.append('/app/backend')
from services.openrouter_service import OpenRouterService
from routes.settings import get_api_key

router = APIRouter()


@router.get("/models")
async def get_available_models():
    """Get all available models from OpenRouter"""
    try:
        api_key = await get_api_key("openrouter_api_key")
        if not api_key:
            raise HTTPException(status_code=400, detail="OpenRouter API key not configured")
        
        service = OpenRouterService(api_key)
        models = await service.get_models()
        
        # Filter and format models
        formatted_models = []
        for model in models:
            formatted_models.append({
                "id": model.get("id"),
                "name": model.get("name", model.get("id")),
                "provider": model.get("id", "").split("/")[0] if "/" in model.get("id", "") else "unknown",
                "context_length": model.get("context_length"),
                "pricing": model.get("pricing")
            })
        
        return {"models": formatted_models, "total": len(formatted_models)}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching models: {str(e)}")
