from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse, StreamingResponse
import sys
sys.path.append('/app/backend')
from services.openrouter_service import OpenRouterService
from services.elevenlabs_service import ElevenLabsService
from services.kie_service import KieService
from services.audio_service import AudioService
from services.progress_service import ProgressService
from routes.settings import get_api_key, get_model_setting
from models.schemas import PodcastRequest, PodcastResponse
from datetime import datetime
from pathlib import Path
import uuid
import json
import aiofiles
import aiohttp
from pydub import AudioSegment
from server import db
import asyncio
from typing import AsyncGenerator

router = APIRouter()


async def generate_podcast_with_progress(
    content: str,
    style: str,
    duration_minutes: int,
    characters_list: list,
    include_song: bool,
    generate_cover: bool,
    cover_prompt: str,
    promo_code: str,
    gift_description: str
) -> AsyncGenerator[str, None]:
    """Generate podcast with real-time progress updates via SSE"""
    
    print(f"🎬 Starting podcast generation with progress tracking...")
    podcast_id = str(uuid.uuid4())
    progress = ProgressService()
    
    try:
        # Get API keys
        print("⚙️ Step: Setup...")
        yield await progress.start_step("setup", "Подготовка к генерации...")
        
        openrouter_key = await get_api_key("openrouter_api_key")
        elevenlabs_key = await get_api_key("elevenlabs_api_key")
        kie_key = await get_api_key("kie_api_key")
        
        if not openrouter_key or not elevenlabs_key:
            yield await progress.error_step("setup", "API ключи не настроены")
            return
        
        # Get model settings
        openrouter_model = await get_model_setting("openrouter_model", "anthropic/claude-3.5-sonnet")
        cover_model = await get_model_setting("kie_cover_model", "nano-banana-2")
        
        yield await progress.complete_step("setup", "Готово к генерации", {
            "podcast_id": podcast_id,
            "characters_count": len(characters_list),
            "duration": duration_minutes
        })
        
        # STEP 1: Generate script
        print("📝 Step: Script generation...")
        yield await progress.start_step("script", f"Генерация сценария для {duration_minutes}-минутного подкаста...")
        
        try:
            openrouter_service = OpenRouterService(openrouter_key)
            script_data = await openrouter_service.generate_podcast_script(
                content=content,
                style=style,
                characters=characters_list,
                duration_minutes=duration_minutes,
                promo_code=promo_code,
                gift_description=gift_description,
                model=openrouter_model,
                include_song=include_song,
                suno_model="V5"
            )
            
            podcast_script = script_data.get("podcast_script", [])
            suno_song_data = script_data.get("suno_song")
            print(f"✅ Script generated: {len(podcast_script)} lines")
            
            yield await progress.complete_step("script", "Сценарий готов", {
                "lines_count": len(podcast_script),
                "characters": len(characters_list)
            })
        except Exception as e:
            print(f"❌ Script generation error: {str(e)}")
            yield await progress.error_step("script", f"Ошибка генерации сценария: {str(e)}")
            return
        
        # STEP 2: Generate speech using dialogue API
        print("🎙️ Step: Speech synthesis...")
        yield await progress.start_step("speech", "Синтез речи персонажей...")
        
        try:
            elevenlabs_service = ElevenLabsService(elevenlabs_key)
            
            # Prepare script for ElevenLabs dialogue API
            script_parts = []
            for line in podcast_script:
                script_parts.append({
                    "text": line.get("text"),
                    "voice_id": line.get("voice_id")
                })
            
            print(f"📋 Prepared {len(script_parts)} script parts for ElevenLabs")
            
            yield await progress.update_step("speech", 
                f"Генерация диалога ({len(script_parts)} реплик)...", 
                50,
                {"total_lines": len(script_parts)}
            )
            
            # Generate all speech at once using dialogue API
            audio_path = Path(f"/tmp/podcast_{podcast_id}_speech.mp3")
            print(f"🎤 Calling ElevenLabs dialogue API...")
            await elevenlabs_service.text_to_speech_dialogue(script_parts, str(audio_path))
            print(f"✅ Speech generated: {audio_path}")
            
            audio_files = [str(audio_path)]
            
            yield await progress.complete_step("speech", f"Озвучено {len(podcast_script)} реплик")
        except Exception as e:
            print(f"❌ Speech synthesis error: {str(e)}")
            import traceback
            traceback.print_exc()
            yield await progress.error_step("speech", f"Ошибка синтеза речи: {str(e)}")
            return
        
        # STEP 3: Generate song (if requested)
        print(f"🎵 Step: Song generation (include_song={include_song})...")
        song_audio_path = None
        if include_song and suno_song_data:
            try:
                yield await progress.start_step("song", "Генерация песни через SUNO...")
                
                if kie_key:
                    kie_service = KieService(kie_key)
                    print(f"🎼 Calling SUNO API via Kie.ai...")
                    song_result = await kie_service.generate_music_from_song_data(suno_song_data)
                    
                    if song_result and song_result.get("status") == "success" and song_result.get("audio_urls"):
                        song_url = song_result["audio_urls"][0]
                        yield await progress.update_step("song", "Скачивание аудио песни...")
                        
                        async with aiohttp.ClientSession() as session:
                            async with session.get(song_url) as resp:
                                if resp.status == 200:
                                    song_audio_path = Path(f"/tmp/podcast_{podcast_id}_song.mp3")
                                    async with aiofiles.open(song_audio_path, "wb") as f:
                                        await f.write(await resp.read())
                        
                        print(f"✅ Song generated: {song_audio_path}")
                        yield await progress.complete_step("song", "Песня готова", {
                            "title": suno_song_data.get("title", "")
                        })
                    else:
                        print(f"⚠️ Song generation returned no audio_url")
                        yield await progress.error_step("song", "Не удалось сгенерировать песню")
                else:
                    print(f"⚠️ Kie.ai API key not configured")
                    yield await progress.error_step("song", "Kie.ai API ключ не настроен")
            except Exception as e:
                print(f"❌ Song generation error: {str(e)}")
                yield await progress.error_step("song", f"Ошибка генерации песни: {str(e)}")
        else:
            print(f"⏭️ Skipping song generation")
        
        # STEP 4: Generate cover (if requested)
        print(f"🖼️ Step: Cover generation (generate_cover={generate_cover})...")
        cover_url = None
        if generate_cover and kie_key:
            try:
                yield await progress.start_step("cover", "Создание обложки подкаста...")
                
                kie_service = KieService(kie_key)
                
                if not cover_prompt:
                    cover_prompt = f"Обложка подкаста о технологиях и нейросетях, стиль: современный, минималистичный"
                
                print(f"🎨 Generating cover with prompt: {cover_prompt[:50]}...")
                cover_result = await kie_service.generate_cover(
                    prompt=cover_prompt,
                    aspect_ratio="16:9",
                    model=cover_model
                )
                
                if cover_result and cover_result.get("status") == "success" and cover_result.get("result_urls"):
                    cover_url = cover_result["result_urls"][0]
                    print(f"✅ Cover generated: {cover_url}")
                    yield await progress.complete_step("cover", "Обложка готова")
                else:
                    print(f"⚠️ Cover generation returned no URL")
                    yield await progress.error_step("cover", "Не удалось создать обложку")
            except Exception as e:
                print(f"❌ Cover generation error: {str(e)}")
                yield await progress.error_step("cover", f"Ошибка создания обложки: {str(e)}")
        else:
            print(f"⏭️ Skipping cover generation")
        
        # STEP 5: Merge audio
        print("🔊 Step: Merging audio files...")
        try:
            yield await progress.start_step("merge", "Объединение аудио файлов...")
            
            audio_service = AudioService()
            final_audio_path = Path(f"/tmp/podcast_{podcast_id}_final.mp3")
            
            if song_audio_path:
                audio_files.append(str(song_audio_path))
            
            print(f"🎼 Merging {len(audio_files)} audio files...")
            await audio_service.merge_audio_files(audio_files, str(final_audio_path))
            print(f"✅ Audio merged: {final_audio_path}")
            
            yield await progress.complete_step("merge", "Аудио объединено")
        except Exception as e:
            print(f"❌ Audio merge error: {str(e)}")
            import traceback
            traceback.print_exc()
            yield await progress.error_step("merge", f"Ошибка объединения аудио: {str(e)}")
            return
        
        # Save to database
        print("💾 Saving to database...")
        try:
            await db.podcasts.insert_one({
                "_id": podcast_id,
                "status": "completed",
                "created_at": datetime.utcnow(),
                "audio_path": str(final_audio_path),
                "cover_url": cover_url,
                "duration_minutes": duration_minutes,
                "characters": characters_list,
                "style": style
            })
            print(f"✅ Saved to database: {podcast_id}")
        except Exception as e:
            print(f"⚠️ Database save error: {str(e)}")
        
        # Send final result
        result = {
            "podcast_id": podcast_id,
            "cover_url": cover_url,
            "audio_ready": True,
            "lines_count": len(podcast_script),
            "has_song": include_song and song_audio_path is not None
        }
        
        print(f"🎉 Podcast generation complete: {podcast_id}")
        yield await progress.final_result(podcast_id, result)
        
    except Exception as e:
        yield await progress.error_step("unknown", f"Ошибка: {str(e)}")
        raise


@router.post("/podcast/generate-stream")
async def generate_podcast_stream(
    content: str = Form(...),
    style: str = Form(...),
    duration_minutes: int = Form(5),
    characters: str = Form(...),
    include_song: bool = Form(False),
    generate_cover: bool = Form(True),
    cover_prompt: str = Form(None),
    promo_code: str = Form(None),
    gift_description: str = Form(None)
):
    """Generate podcast with Server-Sent Events progress updates"""
    
    print(f"🚀 SSE Generation started for {duration_minutes} min podcast")
    
    try:
        characters_list = json.loads(characters)
        print(f"📋 Characters: {len(characters_list)}")
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid characters JSON")
    
    return StreamingResponse(
        generate_podcast_with_progress(
            content=content,
            style=style,
            duration_minutes=duration_minutes,
            characters_list=characters_list,
            include_song=include_song,
            generate_cover=generate_cover,
            cover_prompt=cover_prompt,
            promo_code=promo_code,
            gift_description=gift_description
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "POST, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type"
        }
    )


@router.post("/podcast/generate")
async def generate_podcast(
    content: str = Form(...),
    style: str = Form(...),
    duration_minutes: int = Form(5),
    characters: str = Form(...),  # JSON string
    include_song: bool = Form(False),
    generate_cover: bool = Form(True),
    cover_prompt: str = Form(None),
    promo_code: str = Form(None),
    gift_description: str = Form(None)
):
    """Generate complete podcast with audio, optional song, and cover"""
    podcast_id = str(uuid.uuid4())
    
    try:
        # Parse characters
        characters_list = json.loads(characters)
        
        # Get API keys
        openrouter_key = await get_api_key("openrouter_api_key")
        elevenlabs_key = await get_api_key("elevenlabs_api_key")
        kie_key = await get_api_key("kie_api_key")
        
        if not openrouter_key or not elevenlabs_key:
            raise HTTPException(status_code=400, detail="Required API keys not configured")
        
        # Get model settings from database
        openrouter_model = await get_model_setting("openrouter_model", "anthropic/claude-3.5-sonnet")
        cover_model = await get_model_setting("kie_cover_model", "nano-banana-2")
        
        # Save initial podcast record
        await db.podcasts.insert_one({
            "_id": podcast_id,
            "status": "generating",
            "created_at": datetime.utcnow(),
            "content": content[:500],
            "style": style,
            "duration_minutes": duration_minutes
        })
        
        # 1. Generate script
        openrouter_service = OpenRouterService(openrouter_key)
        script_data = await openrouter_service.generate_podcast_script(
            content=content,
            style=style,
            characters=characters_list,
            duration_minutes=duration_minutes,
            promo_code=promo_code,
            gift_description=gift_description,
            model=openrouter_model,
            include_song=include_song,
            suno_model="V5"  # Always V5
        )
        
        podcast_script = script_data.get("podcast_script", [])
        suno_song_data = script_data.get("suno_song")
        
        if not podcast_script:
            raise Exception("Failed to generate podcast script")
        
        # 2. Generate speech (podcast dialogue)
        elevenlabs_service = ElevenLabsService(elevenlabs_key)
        temp_dir = Path("/app/backend/static/temp") / podcast_id
        temp_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate audio in batches
        audio_files = await elevenlabs_service.text_to_speech_batch(podcast_script, temp_dir)
        
        # Merge audio files (podcast speech)
        audio_service = AudioService()
        podcast_audio_path = f"/app/backend/static/podcasts/{podcast_id}_podcast.mp3"
        await audio_service.merge_audio_files(audio_files, podcast_audio_path)
        
        final_audio_path = podcast_audio_path
        song_url = None
        
        # 3. Generate song if requested (separate from podcast, not background music)
        if include_song and suno_song_data and kie_key:
            try:
                kie_service = KieService(kie_key)
                song_result = await kie_service.generate_music_from_song_data(suno_song_data)
                
                if song_result.get("status") == "success" and song_result.get("audio_urls"):
                    song_url = song_result["audio_urls"][0]
                    
                    # Merge podcast + song (song comes AFTER podcast, not as background)
                    final_audio_path = f"/app/backend/static/podcasts/{podcast_id}_with_song.mp3"
                    
                    # Download song
                    song_temp_path = temp_dir / "song.mp3"
                    async with aiohttp.ClientSession() as session:
                        async with session.get(song_url) as response:
                            if response.status == 200:
                                async with aiofiles.open(song_temp_path, 'wb') as f:
                                    await f.write(await response.read())
                    
                    # Concatenate: podcast first, then song
                    from pydub import AudioSegment
                    podcast_audio = AudioSegment.from_file(podcast_audio_path)
                    song_audio = AudioSegment.from_file(str(song_temp_path))
                    
                    # Add small silence between podcast and song (2 seconds)
                    silence = AudioSegment.silent(duration=2000)
                    combined = podcast_audio + silence + song_audio
                    
                    combined.export(final_audio_path, format="mp3")
                    
            except Exception as e:
                print(f"Warning: Failed to add song: {str(e)}")
                # Continue without song
        
        # 4. Generate cover image
        cover_url = None
        if generate_cover and kie_key:
            try:
                kie_service = KieService(kie_key)
                cover_prompt_text = cover_prompt or f"Professional podcast cover art for: {script_data.get('podcast_title', 'Podcast')}"
                cover_result = await kie_service.generate_cover(
                    prompt=cover_prompt_text,
                    aspect_ratio="16:9",
                    model=cover_model
                )
                
                if cover_result.get("status") == "success" and cover_result.get("result_urls"):
                    cover_url = cover_result["result_urls"][0]
            except Exception as e:
                print(f"Warning: Failed to generate cover: {str(e)}")
        
        # 5. Cleanup temp files
        audio_service.cleanup_temp_files(temp_dir)
        
        # Update podcast record
        await db.podcasts.update_one(
            {"_id": podcast_id},
            {"$set": {
                "status": "completed",
                "audio_path": final_audio_path,
                "cover_url": cover_url,
                "song_url": song_url,
                "script": podcast_script,
                "podcast_title": script_data.get("podcast_title"),
                "total_words": script_data.get("total_words"),
                "completed_at": datetime.utcnow()
            }}
        )
        
        return {
            "podcast_id": podcast_id,
            "status": "completed",
            "audio_url": f"/api/podcast/{podcast_id}/audio",
            "cover_url": cover_url,
            "song_url": song_url,
            "podcast_title": script_data.get("podcast_title"),
            "duration_estimate": script_data.get("total_duration_estimate", f"{duration_minutes} минут")
        }
        
    except HTTPException:
        raise
    except Exception as e:
        # Update status to failed
        await db.podcasts.update_one(
            {"_id": podcast_id},
            {"$set": {
                "status": "failed",
                "error": str(e),
                "failed_at": datetime.utcnow()
            }}
        )
        raise HTTPException(status_code=500, detail=f"Error generating podcast: {str(e)}")


@router.get("/podcast/{podcast_id}/audio")
async def get_podcast_audio(podcast_id: str):
    """Download podcast audio file"""
    try:
        podcast = await db.podcasts.find_one({"_id": podcast_id})
        if not podcast:
            raise HTTPException(status_code=404, detail="Podcast not found")
        
        if podcast.get("status") != "completed":
            raise HTTPException(status_code=400, detail="Podcast not ready yet")
        
        audio_path = podcast.get("audio_path")
        if not audio_path or not Path(audio_path).exists():
            raise HTTPException(status_code=404, detail="Audio file not found")
        
        return FileResponse(
            path=audio_path,
            media_type="audio/mpeg",
            filename=f"podcast_{podcast_id}.mp3"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/podcast/{podcast_id}/status")
async def get_podcast_status(podcast_id: str):
    """Get podcast generation status"""
    try:
        podcast = await db.podcasts.find_one({"_id": podcast_id})
        if not podcast:
            raise HTTPException(status_code=404, detail="Podcast not found")
        
        return {
            "podcast_id": podcast_id,
            "status": podcast.get("status"),
            "created_at": podcast.get("created_at"),
            "error": podcast.get("error")
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/podcast/upload-file")
async def upload_text_file(file: UploadFile = File(...)):
    """Upload and extract text from file (txt, docx)"""
    try:
        content = await file.read()
        
        if file.filename.endswith('.txt'):
            text = content.decode('utf-8')
        elif file.filename.endswith('.docx'):
            # Handle docx files
            import docx
            from io import BytesIO
            doc = docx.Document(BytesIO(content))
            text = '\n'.join([paragraph.text for paragraph in doc.paragraphs])
        else:
            raise HTTPException(status_code=400, detail="Unsupported file format. Use .txt or .docx")
        
        return {"content": text, "filename": file.filename}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")


@router.get("/podcast/{podcast_id}/audio")
async def download_podcast_audio(podcast_id: str):
    """Download podcast audio file"""
    try:
        # Get podcast from database
        podcast = await db.podcasts.find_one({"_id": podcast_id}, {"_id": 0})
        
        if not podcast:
            raise HTTPException(status_code=404, detail="Podcast not found")
        
        audio_path = podcast.get("audio_path")
        if not audio_path or not Path(audio_path).exists():
            raise HTTPException(status_code=404, detail="Audio file not found")
        
        return FileResponse(
            path=audio_path,
            media_type="audio/mpeg",
            filename=f"podcast_{podcast_id}.mp3"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error downloading audio: {str(e)}")


@router.get("/podcast/{podcast_id}/cover")
async def get_podcast_cover(podcast_id: str):
    """Get podcast cover URL"""
    try:
        podcast = await db.podcasts.find_one({"_id": podcast_id}, {"_id": 0})
        
        if not podcast:
            raise HTTPException(status_code=404, detail="Podcast not found")
        
        cover_url = podcast.get("cover_url")
        if not cover_url:
            raise HTTPException(status_code=404, detail="Cover not generated for this podcast")
        
        return {"cover_url": cover_url}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting cover: {str(e)}")
