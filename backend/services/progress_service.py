"""
Service for managing podcast generation progress via Server-Sent Events
"""
import json
import asyncio
from typing import AsyncGenerator, Dict, Any


class ProgressService:
    """Manages progress updates for podcast generation"""
    
    @staticmethod
    def format_sse(data: Dict[str, Any]) -> str:
        """Format data as Server-Sent Event"""
        return f"data: {json.dumps(data)}\n\n"
    
    @staticmethod
    async def send_event(event_type: str, data: Dict[str, Any]) -> str:
        """Create SSE event"""
        event_data = {
            "type": event_type,
            "timestamp": asyncio.get_event_loop().time(),
            **data
        }
        return ProgressService.format_sse(event_data)
    
    @staticmethod
    async def start_step(step: str, message: str, details: Dict[str, Any] = None) -> str:
        """Signal start of a step"""
        return await ProgressService.send_event("step_start", {
            "step": step,
            "message": message,
            "details": details or {}
        })
    
    @staticmethod
    async def update_step(step: str, message: str, progress: int = None, details: Dict[str, Any] = None) -> str:
        """Update progress of current step"""
        return await ProgressService.send_event("step_update", {
            "step": step,
            "message": message,
            "progress": progress,
            "details": details or {}
        })
    
    @staticmethod
    async def complete_step(step: str, message: str, details: Dict[str, Any] = None) -> str:
        """Signal completion of a step"""
        return await ProgressService.send_event("step_complete", {
            "step": step,
            "message": message,
            "details": details or {}
        })
    
    @staticmethod
    async def error_step(step: str, error: str) -> str:
        """Signal error in a step"""
        return await ProgressService.send_event("step_error", {
            "step": step,
            "error": error
        })
    
    @staticmethod
    async def final_result(podcast_id: str, result: Dict[str, Any]) -> str:
        """Send final result"""
        return await ProgressService.send_event("complete", {
            "podcast_id": podcast_id,
            "result": result
        })
