from elevenlabs.client import ElevenLabs
from typing import List, Dict, Any
import os
import aiohttp
import aiofiles
from pathlib import Path


class ElevenLabsService:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.client = ElevenLabs(api_key=api_key)
        self.base_url = "https://api.elevenlabs.io/v1"
    
    async def get_voices(self) -> List[Dict[str, Any]]:
        """Get all voices from ElevenLabs account with pagination"""
        try:
            voices = []
            next_token = None
            
            # Fetch all pages
            while True:
                response = self.client.voices.search(
                    next_page_token=next_token,
                    page_size=100,  # Max allowed per page (default is 10)
                    include_total_count=True
                )
                
                # Add voices from current page
                for voice in response.voices:
                    voices.append({
                        "voice_id": voice.voice_id,
                        "name": voice.name,
                        "category": voice.category if hasattr(voice, 'category') else None,
                        "description": voice.description if hasattr(voice, 'description') else None,
                        "preview_url": voice.preview_url if hasattr(voice, 'preview_url') else None,
                    })
                
                # Check if there are more pages
                if not response.has_more:
                    break
                
                # Get next page token
                next_token = response.next_page_token
            
            return voices
        except Exception as e:
            raise Exception(f"Error fetching voices: {str(e)}")
    
    async def text_to_speech_dialogue(self, script_parts: List[Dict[str, str]], output_path: str) -> str:
        """Generate speech using ElevenLabs text-to-dialogue API"""
        url = f"{self.base_url}/text-to-dialogue"
        headers = {
            "xi-api-key": self.api_key,
            "Content-Type": "application/json"
        }
        
        # Prepare inputs for dialogue API
        inputs = []
        for part in script_parts:
            inputs.append({
                "text": part["text"],
                "voice_id": part["voice_id"]
            })
        
        payload = {
            "output_format": "mp3_44100_128",
            "inputs": inputs
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers=headers, json=payload) as response:
                    if response.status == 200:
                        # Save audio file
                        async with aiofiles.open(output_path, 'wb') as f:
                            await f.write(await response.read())
                        return output_path
                    else:
                        error_text = await response.text()
                        raise Exception(f"Failed to generate speech: {response.status} - {error_text}")
        except Exception as e:
            raise Exception(f"Error in text-to-speech: {str(e)}")
    
    async def text_to_speech_batch(self, script_parts: List[Dict[str, str]], temp_dir: Path) -> List[str]:
        """Generate speech in batches to avoid API limits"""
        # Split into batches of 50 parts each (ElevenLabs limit)
        batch_size = 50
        batches = [script_parts[i:i + batch_size] for i in range(0, len(script_parts), batch_size)]
        
        audio_files = []
        for idx, batch in enumerate(batches):
            output_path = temp_dir / f"batch_{idx}.mp3"
            await self.text_to_speech_dialogue(batch, str(output_path))
            audio_files.append(str(output_path))
        
        return audio_files
