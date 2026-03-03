from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class APISettings(BaseModel):
    openrouter_api_key: Optional[str] = None
    elevenlabs_api_key: Optional[str] = None
    kie_api_key: Optional[str] = None
    # Model selections
    openrouter_model: Optional[str] = "anthropic/claude-3.5-sonnet"
    kie_cover_model: Optional[str] = "nano-banana-2"
    updated_at: Optional[datetime] = None


class VoiceCharacter(BaseModel):
    name: str
    role: str  # host, guest
    voice_id: str
    voice_name: Optional[str] = None


class PodcastRequest(BaseModel):
    content: str
    style: str  # neyrocommunity (специальный стиль как в N8N)
    duration_minutes: int  # 3, 5, 7, 10
    characters: List[VoiceCharacter]
    promo_code: Optional[str] = None
    gift_description: Optional[str] = None
    openrouter_model: Optional[str] = "anthropic/claude-3.5-sonnet"  # Выбор модели
    include_song: bool = True
    suno_model: Optional[str] = "V5"  # V4, V4_5, V4_5PLUS, V4_5ALL, V5
    generate_cover: bool = True
    cover_model: Optional[str] = "nano-banana-2"  # nano-banana-2, nano-banana-pro
    cover_prompt: Optional[str] = None


class PodcastResponse(BaseModel):
    podcast_id: str
    audio_url: Optional[str] = None
    cover_url: Optional[str] = None
    status: str  # generating, completed, failed
    created_at: datetime
