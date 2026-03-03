#!/usr/bin/env python3
"""
PodCraft AI Backend API Testing Script
Tests all core backend functionality including health check, settings, models, voices, file upload and podcast generation.
"""

import asyncio
import aiohttp
import json
import os
from pathlib import Path
import tempfile
import sys

# Test configuration
BACKEND_URL = "http://localhost:8001"  # From frontend/.env REACT_APP_BACKEND_URL
TEST_API_KEYS = {
    "openrouter_api_key": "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",
    "elevenlabs_api_key": "e48bcd3a78005942314455e20afd9d4f9881a935e83c42d9419e09f6c2da90c7",
    "kie_api_key": "f1e2171d4871d930550bb673e46e31ca"
}

# Test results storage
test_results = {}

class PodCraftAPITester:
    def __init__(self):
        self.session = None
        self.base_url = BACKEND_URL
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def test_health_check(self):
        """Test GET /api/health"""
        print("\n=== Testing Health Check API ===")
        try:
            async with self.session.get(f"{self.base_url}/api/health") as response:
                status = response.status
                data = await response.json()
                
                print(f"Status Code: {status}")
                print(f"Response: {data}")
                
                if status == 200 and data.get("status") == "healthy":
                    test_results["health_check"] = {"success": True, "message": "Health check passed"}
                    print("✅ Health check PASSED")
                    return True
                else:
                    test_results["health_check"] = {"success": False, "message": f"Health check failed: {data}"}
                    print("❌ Health check FAILED")
                    return False
                    
        except Exception as e:
            test_results["health_check"] = {"success": False, "message": f"Health check error: {str(e)}"}
            print(f"❌ Health check ERROR: {e}")
            return False
    
    async def test_save_api_keys(self):
        """Test POST /api/settings/api-keys"""
        print("\n=== Testing Save API Keys ===")
        try:
            async with self.session.post(
                f"{self.base_url}/api/settings/api-keys",
                json=TEST_API_KEYS
            ) as response:
                status = response.status
                data = await response.json()
                
                print(f"Status Code: {status}")
                print(f"Response: {data}")
                
                if status == 200 and data.get("success") is True:
                    test_results["save_api_keys"] = {"success": True, "message": "API keys saved successfully"}
                    print("✅ Save API keys PASSED")
                    return True
                else:
                    test_results["save_api_keys"] = {"success": False, "message": f"Save API keys failed: {data}"}
                    print("❌ Save API keys FAILED")
                    return False
                    
        except Exception as e:
            test_results["save_api_keys"] = {"success": False, "message": f"Save API keys error: {str(e)}"}
            print(f"❌ Save API keys ERROR: {e}")
            return False
    
    async def test_get_api_keys(self):
        """Test GET /api/settings/api-keys"""
        print("\n=== Testing Get API Keys Status ===")
        try:
            async with self.session.get(f"{self.base_url}/api/settings/api-keys") as response:
                status = response.status
                data = await response.json()
                
                print(f"Status Code: {status}")
                print(f"Response: {data}")
                
                if (status == 200 and 
                    data.get("openrouter_configured") is True and 
                    data.get("elevenlabs_configured") is True and 
                    data.get("kie_configured") is True):
                    test_results["get_api_keys"] = {"success": True, "message": "All API keys configured"}
                    print("✅ Get API keys status PASSED")
                    return True
                else:
                    test_results["get_api_keys"] = {"success": False, "message": f"API keys status check failed: {data}"}
                    print("❌ Get API keys status FAILED")
                    return False
                    
        except Exception as e:
            test_results["get_api_keys"] = {"success": False, "message": f"Get API keys error: {str(e)}"}
            print(f"❌ Get API keys ERROR: {e}")
            return False
    
    async def test_get_models(self):
        """Test GET /api/models"""
        print("\n=== Testing Get OpenRouter Models ===")
        try:
            async with self.session.get(f"{self.base_url}/api/models") as response:
                status = response.status
                data = await response.json()
                
                print(f"Status Code: {status}")
                print(f"Response keys: {list(data.keys()) if isinstance(data, dict) else 'Not a dict'}")
                
                if status == 200 and isinstance(data.get("models"), list) and len(data["models"]) >= 10:
                    test_results["get_models"] = {"success": True, "message": f"Retrieved {len(data['models'])} models"}
                    print(f"✅ Get models PASSED - Found {len(data['models'])} models")
                    return True
                else:
                    test_results["get_models"] = {"success": False, "message": f"Models API failed: {data}"}
                    print("❌ Get models FAILED - Less than 10 models or error")
                    return False
                    
        except Exception as e:
            test_results["get_models"] = {"success": False, "message": f"Get models error: {str(e)}"}
            print(f"❌ Get models ERROR: {e}")
            return False
    
    async def test_get_voices(self):
        """Test GET /api/voices"""
        print("\n=== Testing Get ElevenLabs Voices ===")
        try:
            async with self.session.get(f"{self.base_url}/api/voices") as response:
                status = response.status
                data = await response.json()
                
                print(f"Status Code: {status}")
                print(f"Response keys: {list(data.keys()) if isinstance(data, dict) else 'Not a dict'}")
                
                if status == 200 and isinstance(data.get("voices"), list) and len(data["voices"]) > 0:
                    test_results["get_voices"] = {"success": True, "message": f"Retrieved {len(data['voices'])} voices"}
                    print(f"✅ Get voices PASSED - Found {len(data['voices'])} voices")
                    # Store first voice ID for podcast generation test
                    if data["voices"]:
                        self.test_voice_id = data["voices"][0].get("voice_id")
                    return True
                else:
                    test_results["get_voices"] = {"success": False, "message": f"Voices API failed: {data}"}
                    print("❌ Get voices FAILED")
                    return False
                    
        except Exception as e:
            test_results["get_voices"] = {"success": False, "message": f"Get voices error: {str(e)}"}
            print(f"❌ Get voices ERROR: {e}")
            return False
    
    async def test_file_upload(self):
        """Test POST /api/podcast/upload-file"""
        print("\n=== Testing File Upload ===")
        try:
            # Create a temporary text file
            test_content = "Добро пожаловать в наш тестовый подкаст. Сегодня мы обсуждаем искусственный интеллект."
            
            with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
                f.write(test_content)
                temp_file_path = f.name
            
            try:
                with open(temp_file_path, 'rb') as f:
                    form_data = aiohttp.FormData()
                    form_data.add_field('file', f, filename='test.txt', content_type='text/plain')
                    
                    async with self.session.post(
                        f"{self.base_url}/api/podcast/upload-file",
                        data=form_data
                    ) as response:
                        status = response.status
                        data = await response.json()
                        
                        print(f"Status Code: {status}")
                        print(f"Response: {data}")
                        
                        if status == 200 and data.get("content") and data.get("filename"):
                            test_results["file_upload"] = {"success": True, "message": "File upload successful"}
                            print("✅ File upload PASSED")
                            return True
                        else:
                            test_results["file_upload"] = {"success": False, "message": f"File upload failed: {data}"}
                            print("❌ File upload FAILED")
                            return False
            finally:
                os.unlink(temp_file_path)
                
        except Exception as e:
            test_results["file_upload"] = {"success": False, "message": f"File upload error: {str(e)}"}
            print(f"❌ File upload ERROR: {e}")
            return False
    
    async def test_podcast_generation(self):
        """Test POST /api/podcast/generate (SHORT TEST)"""
        print("\n=== Testing Podcast Generation (SHORT TEST) ===")
        try:
            # Use minimal test content for short generation
            test_content = "Добро пожаловать в наш тестовый подкаст. Сегодня мы проверяем работу системы. Это короткий тест."
            
            # Get a voice ID from previous test, or use default
            voice_id = getattr(self, 'test_voice_id', 'pNInz6obpgDQGcFmaJgB')  # Default ElevenLabs voice
            
            characters = [
                {
                    "name": "Анна",
                    "role": "ведущая",
                    "voice_id": voice_id
                }
            ]
            
            form_data = aiohttp.FormData()
            form_data.add_field('content', test_content)
            form_data.add_field('style', 'conversational')
            form_data.add_field('characters', json.dumps(characters))
            form_data.add_field('include_music', 'false')  # Skip music for faster test
            form_data.add_field('generate_cover', 'false')  # Skip cover for faster test
            
            print("Submitting podcast generation request...")
            async with self.session.post(
                f"{self.base_url}/api/podcast/generate",
                data=form_data
            ) as response:
                status = response.status
                data = await response.json()
                
                print(f"Status Code: {status}")
                print(f"Response: {data}")
                
                if status == 200 and data.get("podcast_id") and data.get("status") == "completed":
                    test_results["podcast_generation"] = {
                        "success": True, 
                        "message": f"Podcast generated successfully: {data.get('podcast_id')}"
                    }
                    self.test_podcast_id = data.get("podcast_id")
                    print("✅ Podcast generation PASSED")
                    return True
                else:
                    test_results["podcast_generation"] = {"success": False, "message": f"Podcast generation failed: {data}"}
                    print("❌ Podcast generation FAILED")
                    return False
                    
        except Exception as e:
            test_results["podcast_generation"] = {"success": False, "message": f"Podcast generation error: {str(e)}"}
            print(f"❌ Podcast generation ERROR: {e}")
            return False
    
    async def test_download_audio(self):
        """Test GET /api/podcast/{podcast_id}/audio"""
        print("\n=== Testing Download Audio ===")
        if not hasattr(self, 'test_podcast_id'):
            test_results["download_audio"] = {"success": False, "message": "No podcast ID from generation test"}
            print("❌ Download audio SKIPPED - No podcast ID available")
            return False
        
        try:
            async with self.session.get(
                f"{self.base_url}/api/podcast/{self.test_podcast_id}/audio"
            ) as response:
                status = response.status
                
                print(f"Status Code: {status}")
                print(f"Content Type: {response.headers.get('content-type')}")
                print(f"Content Length: {response.headers.get('content-length')}")
                
                if status == 200 and response.headers.get('content-type') == 'audio/mpeg':
                    # Try to read a small portion to verify it's actual audio data
                    audio_data = await response.read()
                    if len(audio_data) > 1000:  # MP3 files should be reasonably sized
                        test_results["download_audio"] = {"success": True, "message": f"Audio download successful, size: {len(audio_data)} bytes"}
                        print(f"✅ Download audio PASSED - {len(audio_data)} bytes received")
                        return True
                    else:
                        test_results["download_audio"] = {"success": False, "message": "Audio file too small"}
                        print("❌ Download audio FAILED - File too small")
                        return False
                else:
                    test_results["download_audio"] = {"success": False, "message": f"Download failed: status {status}"}
                    print("❌ Download audio FAILED")
                    return False
                    
        except Exception as e:
            test_results["download_audio"] = {"success": False, "message": f"Download audio error: {str(e)}"}
            print(f"❌ Download audio ERROR: {e}")
            return False

async def run_all_tests():
    """Run all backend API tests"""
    print("🚀 Starting PodCraft AI Backend API Tests")
    print(f"Backend URL: {BACKEND_URL}")
    
    async with PodCraftAPITester() as tester:
        # Run tests in logical order
        tests = [
            ("Health Check", tester.test_health_check),
            ("Save API Keys", tester.test_save_api_keys),
            ("Get API Keys Status", tester.test_get_api_keys),
            ("Get OpenRouter Models", tester.test_get_models),
            ("Get ElevenLabs Voices", tester.test_get_voices),
            ("File Upload", tester.test_file_upload),
            ("Podcast Generation", tester.test_podcast_generation),
            ("Download Audio", tester.test_download_audio)
        ]
        
        passed = 0
        failed = 0
        
        for test_name, test_func in tests:
            result = await test_func()
            if result:
                passed += 1
            else:
                failed += 1
    
    # Print final summary
    print("\n" + "="*50)
    print("🏁 TEST SUMMARY")
    print("="*50)
    print(f"✅ PASSED: {passed}")
    print(f"❌ FAILED: {failed}")
    print(f"📊 TOTAL:  {passed + failed}")
    
    # Detailed results
    print("\n📋 DETAILED RESULTS:")
    for test_name, result in test_results.items():
        status = "✅ PASS" if result["success"] else "❌ FAIL"
        print(f"{status}: {test_name.replace('_', ' ').title()} - {result['message']}")
    
    return passed, failed

if __name__ == "__main__":
    # Run the async tests
    passed, failed = asyncio.run(run_all_tests())
    
    # Exit with error code if any tests failed
    sys.exit(0 if failed == 0 else 1)