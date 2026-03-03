from pydub import AudioSegment
from pathlib import Path
import aiofiles
import aiohttp
from typing import List
import os


class AudioService:
    @staticmethod
    async def merge_audio_files(audio_files: List[str], output_path: str) -> str:
        """Merge multiple audio files into one"""
        try:
            # Load first audio file
            combined = AudioSegment.from_file(audio_files[0])
            
            # Append remaining files
            for audio_file in audio_files[1:]:
                audio = AudioSegment.from_file(audio_file)
                combined += audio
            
            # Export merged audio
            combined.export(output_path, format="mp3")
            return output_path
        except Exception as e:
            raise Exception(f"Error merging audio files: {str(e)}")
    
    @staticmethod
    async def add_background_music(speech_path: str, music_url: str, output_path: str, music_volume: float = -20.0) -> str:
        """Add background music to speech audio"""
        try:
            # Download music file
            music_temp_path = Path(speech_path).parent / "temp_music.mp3"
            async with aiohttp.ClientSession() as session:
                async with session.get(music_url) as response:
                    if response.status == 200:
                        async with aiofiles.open(music_temp_path, 'wb') as f:
                            await f.write(await response.read())
            
            # Load audio files
            speech = AudioSegment.from_file(speech_path)
            music = AudioSegment.from_file(str(music_temp_path))
            
            # Reduce music volume
            music = music + music_volume  # Reduce volume (in dB)
            
            # Loop music to match speech duration if needed
            if len(music) < len(speech):
                times_to_loop = (len(speech) // len(music)) + 1
                music = music * times_to_loop
            
            # Trim music to speech duration
            music = music[:len(speech)]
            
            # Overlay music on speech
            combined = speech.overlay(music)
            
            # Export final audio
            combined.export(output_path, format="mp3")
            
            # Cleanup temp file
            if music_temp_path.exists():
                music_temp_path.unlink()
            
            return output_path
        except Exception as e:
            raise Exception(f"Error adding background music: {str(e)}")
    
    @staticmethod
    def cleanup_temp_files(temp_dir: Path):
        """Clean up temporary audio files"""
        try:
            for file in temp_dir.glob("*.mp3"):
                file.unlink()
        except Exception as e:
            print(f"Warning: Could not cleanup temp files: {str(e)}")
