import aiohttp
import asyncio
from typing import Dict, Any, Optional


class KieService:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.kie.ai/api/v1"
    
    async def generate_cover(self, prompt: str, aspect_ratio: str = "16:9", model: str = "nano-banana-2") -> Dict[str, Any]:
        """Generate podcast cover using Nano Banana 2 or Nano Banana Pro"""
        url = f"{self.base_url}/jobs/createTask"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": model,  # nano-banana-2 or nano-banana-pro
            "input": {
                "prompt": prompt,
                "aspect_ratio": aspect_ratio,
                "resolution": "2K",
                "output_format": "jpg",
                "google_search": False
            }
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                # Create task
                async with session.post(url, headers=headers, json=payload) as response:
                    if response.status == 200:
                        data = await response.json()
                        task_id = data["data"]["taskId"]
                        
                        # Poll for result
                        return await self._wait_for_task(task_id)
                    else:
                        error_text = await response.text()
                        raise Exception(f"Failed to create cover task: {response.status} - {error_text}")
        except Exception as e:
            raise Exception(f"Error generating cover: {str(e)}")
    
    async def generate_music_from_song_data(self, song_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate podcast music/song using SUNO via Kie.ai with full song data"""
        url = f"{self.base_url}/generate"  # base_url already contains /api/v1
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        # Use song_data from OpenRouter response
        payload = {
            "prompt": song_data.get("prompt", ""),
            "style": song_data.get("style", "Synth-pop, Electronic Pop, Upbeat"),
            "title": song_data.get("title", "Podcast Song"),
            "customMode": song_data.get("customMode", True),
            "instrumental": song_data.get("instrumental", False),
            "model": song_data.get("model", "V5"),
            "callBackUrl": song_data.get("callBackUrl", "")  # Required but can be empty string
        }
        
        # Add optional parameters if present
        if "negativeTags" in song_data:
            payload["negativeTags"] = song_data["negativeTags"]
        if "vocalGender" in song_data:
            payload["vocalGender"] = song_data["vocalGender"]
        if "styleWeight" in song_data:
            payload["styleWeight"] = song_data["styleWeight"]
        if "weirdnessConstraint" in song_data:
            payload["weirdnessConstraint"] = song_data["weirdnessConstraint"]
        if "audioWeight" in song_data:
            payload["audioWeight"] = song_data["audioWeight"]
        if "personaId" in song_data:
            payload["personaId"] = song_data["personaId"]
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers=headers, json=payload) as response:
                    if response.status == 200:
                        data = await response.json()
                        task_id = data["data"]["taskId"]
                        
                        # Poll for result using existing task endpoint
                        return await self._wait_for_music_task(task_id)
                    else:
                        error_text = await response.text()
                        raise Exception(f"Failed to create music task: {response.status} - {error_text}")
        except Exception as e:
            raise Exception(f"Error generating music: {str(e)}")
    
    async def _wait_for_music_task(self, task_id: str, max_attempts: int = 120) -> Dict[str, Any]:
        """Poll SUNO music task status until completion (can take longer than images)"""
        url = f"{self.base_url}/generate/record-info"  # base_url already contains /api/v1
        headers = {
            "Authorization": f"Bearer {self.api_key}"
        }
        
        for attempt in range(max_attempts):
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.get(url, params={"taskId": task_id}, headers=headers) as response:
                        if response.status == 200:
                            data = await response.json()
                            status = data["data"]["status"]
                            
                            if status == "SUCCESS":
                                # Parse response
                                import json
                                response_data = data["data"]["response"]
                                suno_data = response_data.get("sunoData", [])
                                if suno_data:
                                    return {
                                        "status": "success",
                                        "audio_urls": [item["audioUrl"] for item in suno_data],
                                        "task_id": task_id,
                                        "suno_data": suno_data
                                    }
                                else:
                                    raise Exception("No audio data in response")
                            elif status in ["CREATE_TASK_FAILED", "GENERATE_AUDIO_FAILED", "SENSITIVE_WORD_ERROR", "CALLBACK_EXCEPTION"]:
                                error_msg = data["data"].get("errorMessage", "Unknown error")
                                error_code = data["data"].get("errorCode")
                                return {
                                    "status": "failed",
                                    "error": f"{error_msg} (code: {error_code})" if error_code else error_msg
                                }
                            elif status in ["PENDING", "TEXT_SUCCESS", "FIRST_SUCCESS"]:
                                # Wait 5 seconds before next check (music takes longer)
                                await asyncio.sleep(5)
                                continue
                        else:
                            raise Exception(f"Failed to check task status: {response.status}")
            except Exception as e:
                if attempt == max_attempts - 1:
                    raise Exception(f"Task polling failed: {str(e)}")
                await asyncio.sleep(5)
        
        raise Exception(f"Music task timeout after {max_attempts} attempts")
    
    async def _wait_for_task(self, task_id: str, max_attempts: int = 60) -> Dict[str, Any]:
        """Poll task status until completion"""
        url = f"{self.base_url}/jobs/recordInfo"
        headers = {
            "Authorization": f"Bearer {self.api_key}"
        }
        
        for attempt in range(max_attempts):
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.get(url, params={"taskId": task_id}, headers=headers) as response:
                        if response.status == 200:
                            data = await response.json()
                            state = data["data"]["state"]
                            
                            if state == "success":
                                import json
                                result_json = json.loads(data["data"]["resultJson"])
                                return {
                                    "status": "success",
                                    "result_urls": result_json.get("resultUrls", []),
                                    "task_id": task_id
                                }
                            elif state == "fail":
                                return {
                                    "status": "failed",
                                    "error": data["data"].get("failMsg", "Unknown error")
                                }
                            elif state in ["waiting", "queuing", "generating"]:
                                # Wait 3 seconds before next check
                                await asyncio.sleep(3)
                                continue
                        else:
                            raise Exception(f"Failed to check task status: {response.status}")
            except Exception as e:
                if attempt == max_attempts - 1:
                    raise Exception(f"Task polling failed: {str(e)}")
                await asyncio.sleep(3)
        
        raise Exception(f"Task timeout after {max_attempts} attempts")
