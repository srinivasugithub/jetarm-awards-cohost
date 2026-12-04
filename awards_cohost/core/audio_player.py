from __future__ import annotations
import os
import time
import math
import wave
import struct
import shutil
import logging
import subprocess
from typing import Optional

logger = logging.getLogger("AudioPlayer")

def create_mock_wav(file_path: str, duration_sec: float = 0.5, freq: float = 440.0) -> str:
    """
    Generates a valid 16-bit mono PCM WAV file using standard library.
    Used for offline rehearsal, unit tests, and hardware-free environments.
    """
    os.makedirs(os.path.dirname(os.path.abspath(file_path)), exist_ok=True)
    sample_rate = 16000
    num_samples = int(sample_rate * duration_sec)
    
    with wave.open(file_path, "wb") as wav_file:
        wav_file.setnchannels(1)      # Mono
        wav_file.setsampwidth(2)     # 16-bit
        wav_file.setframerate(sample_rate)
        
        frames = bytearray()
        for i in range(num_samples):
            # Generate gentle sine tone
            value = int(10000 * math.sin(2 * math.pi * freq * (i / sample_rate)))
            frames.extend(struct.pack("<h", value))
        wav_file.writeframes(frames)
        
    return file_path

def get_wav_duration(file_path: str) -> float:
    """Reads the duration in seconds of a WAV file."""
    try:
        with wave.open(file_path, "rb") as wf:
            frames = wf.getnframes()
            rate = wf.getframerate()
            return max(0.1, frames / float(rate))
    except Exception:
        return 1.0

class AudioPlayer:
    """
    Audio player for stage announcements.
    Supports playback via system CLI (ffplay, aplay) or mock dry-run simulation.
    """

    def __init__(self, cache_dir: str = "audio_cache", mock_audio: bool = False):
        self.cache_dir = os.path.abspath(cache_dir)
        self.mock_audio = mock_audio
        self.is_playing = False
        self._current_process: Optional[subprocess.Popen] = None

        # Check system audio player availability
        self.player_cmd = None
        if not self.mock_audio:
            if shutil.which("ffplay"):
                self.player_cmd = ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet"]
            elif shutil.which("aplay"):
                self.player_cmd = ["aplay", "-q"]
            elif shutil.which("paplay"):
                self.player_cmd = ["paplay"]
            else:
                logger.warning("No audio player CLI (ffplay/aplay/paplay) found. Defaulting to mock audio.")
                self.mock_audio = True

    def play_file(self, wav_path: str, blocking: bool = True) -> float:
        """
        Plays an audio file.
        
        Args:
            wav_path: Absolute or relative path to WAV file.
            blocking: If True, waits for playback to finish.
            
        Returns:
            Duration of the audio clip in seconds.
        """
        if not os.path.exists(wav_path):
            logger.warning(f"Audio file not found: {wav_path}. Simulating speech.")
            return self.play_text_mock("Audio file missing, proceeding with simulation.")

        duration = get_wav_duration(wav_path)
        logger.info(f"Playing audio: {os.path.basename(wav_path)} (est. {duration:.1f}s)")

        if self.mock_audio or not self.player_cmd:
            if blocking:
                time.sleep(min(duration, 0.5))  # Brief sleep for mock
            return duration

        try:
            self.is_playing = True
            cmd = self.player_cmd + [wav_path]
            self._current_process = subprocess.Popen(cmd)
            if blocking:
                self._current_process.wait()
                self.is_playing = False
            return duration
        except Exception as e:
            logger.error(f"Playback failed: {e}")
            self.is_playing = False
            return duration

    def play_text_mock(self, text: str) -> float:
        """
        Simulates speech playback duration based on word count.
        (~140 words per minute = ~2.3 words/sec).
        """
        words = len(text.split())
        duration = max(0.5, words / 2.3)
        logger.info(f"Mock speaking: '{text}' ({duration:.1f}s)")
        time.sleep(min(duration, 0.4))
        self.is_playing = False
        return duration

    def stop(self) -> None:
        """Stops any currently active audio playback."""
        if self._current_process and self._current_process.poll() is None:
            try:
                self._current_process.terminate()
                self._current_process.wait(timeout=1.0)
            except Exception:
                pass
        self.is_playing = False
