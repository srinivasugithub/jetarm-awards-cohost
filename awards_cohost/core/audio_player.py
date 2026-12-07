from __future__ import annotations
import logging
import math
import os
import shutil
import struct
import subprocess
import threading
import time
import wave
from typing import Optional

logger = logging.getLogger("AudioPlayer")

SFX_RATE = 22050
TTS_PRONUNCIATION = {"JetArm": "Jet Arm"}


def create_mock_wav(file_path: str, duration_sec: float = 0.5, freq: float = 440.0) -> str:
    """
    Generates a valid 16-bit mono PCM WAV file using standard library.
    Used for offline rehearsal, unit tests, and hardware-free environments.
    """
    os.makedirs(os.path.dirname(os.path.abspath(file_path)), exist_ok=True)
    sample_rate = 16000
    num_samples = int(sample_rate * duration_sec)

    with wave.open(file_path, "wb") as wav_file:
        wav_file.setnchannels(1)   # Mono
        wav_file.setsampwidth(2)  # 16-bit
        wav_file.setframerate(sample_rate)

        frames = bytearray()
        for i in range(num_samples):
            value = int(10000 * math.sin(2 * math.pi * freq * (i / sample_rate)))
            frames.extend(struct.pack("<h", value))
        wav_file.writeframes(frames)

    return file_path


def get_wav_duration(file_path: str) -> float:
    """Reads duration in seconds of a WAV file."""
    try:
        with wave.open(file_path, "rb") as wf:
            frames = wf.getnframes()
            rate = wf.getframerate()
            return max(0.1, frames / float(rate))
    except Exception:
        return 1.0


def _norm(np, buf: "np.ndarray", peak: float = 0.9) -> "np.ndarray":
    m = float(np.max(np.abs(buf))) if len(buf) else 0.0
    return (buf * (peak / m)).astype("float32") if m > 1e-6 else buf.astype("float32")


def make_rimshot() -> "np.ndarray":
    """Ba-dum-tss: tom, snare, cymbal (drumroll / suspense cue)."""
    import numpy as np
    rng = np.random.default_rng(3)
    sr = SFX_RATE

    def tom(f0, f1, dur):
        n = int(dur * sr)
        t = np.arange(n) / sr
        f = f1 + (f0 - f1) * np.exp(-t * 30)
        return np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t / 0.08)

    def snare():
        n = int(0.2 * sr)
        t = np.arange(n) / sr
        return rng.standard_normal(n) * np.exp(-t / 0.05) * 0.7 + tom(230, 180, 0.2)[:n] * 0.6

    def cymbal():
        n = int(1.0 * sr)
        t = np.arange(n) / sr
        return np.diff(rng.standard_normal(n), prepend=0.0) * np.exp(-t / 0.22) * 0.6

    buf = np.zeros(int(1.5 * sr))

    def mix(snd, at):
        s = int(at * sr)
        e = min(len(buf), s + len(snd))
        buf[s:e] += snd[:e - s]

    mix(tom(160, 110, 0.25), 0.00)
    mix(snare(), 0.18)
    mix(cymbal(), 0.45)
    return _norm(np, buf)


def make_applause() -> "np.ndarray":
    """A crowd of random claps that swells and fades (celebration outro)."""
    import numpy as np
    rng = np.random.default_rng(11)
    dur = 2.6
    n = int(dur * SFX_RATE)
    out = np.zeros(n)
    times = rng.beta(2.0, 3.0, size=300) * dur * 0.95
    for tt in times:
        s = int(tt * SFX_RATE)
        length = min(int(rng.uniform(0.012, 0.035) * SFX_RATE), n - s)
        if length <= 0:
            continue
        decay = np.exp(-np.arange(length) / (length / 4))
        out[s:s + length] += rng.standard_normal(length) * decay * rng.uniform(0.3, 1.0)
    t = np.arange(n) / SFX_RATE
    fade = np.clip((dur - t) / 0.8, 0.0, 1.0)
    out += rng.standard_normal(n) * 0.10 * fade
    out = np.convolve(out, np.ones(3) / 3, mode="same")
    return _norm(np, out, 0.85)


def make_fanfare() -> "np.ndarray":
    """Short triumphant arpeggio for winner reveal."""
    import numpy as np
    sr = SFX_RATE
    notes = [(523.25, 0.14), (659.25, 0.14), (783.99, 0.14), (1046.5, 0.45)]
    parts = []
    for freq, dur in notes:
        n = int(dur * sr)
        t = np.arange(n) / sr
        tone = np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(4 * np.pi * freq * t)
        env = np.minimum(1.0, t / 0.005) * np.exp(-t / (dur * 0.8))
        parts.append(tone * env)
    return _norm(np, np.concatenate(parts), 0.8)


def make_beep() -> "np.ndarray":
    """Short sharp cue beep."""
    import numpy as np
    sr = SFX_RATE
    n = int(0.15 * sr)
    t = np.arange(n) / sr
    tone = np.sin(2 * np.pi * 1500.0 * t)
    env = np.minimum(1.0, t / 0.003) * np.minimum(1.0, (0.15 - t) / 0.005)
    return _norm(np, tone * env, 0.9)


SFX_BUILDERS = {
    "drumroll": make_rimshot,
    "rimshot": make_rimshot,
    "applause": make_applause,
    "fanfare": make_fanfare,
    "jingle": make_fanfare,
    "beep": make_beep,
}


def find_working_speaker_device() -> Optional[int]:
    """Finds an audio output device with available channels (prefers sysdefault for automatic ALSA resampling)."""
    try:
        import sounddevice as sd
        devices = sd.query_devices()
        # Prefer sysdefault which has automatic rate conversion
        for idx, d in enumerate(devices):
            if d.get("max_output_channels", 0) > 0 and "sysdefault" in d.get("name", "").lower():
                return idx
        # Next check default output device
        default_out = sd.default.device[1]
        if default_out is not None and default_out >= 0:
            dev = sd.query_devices(default_out)
            if dev.get("max_output_channels", 0) > 0:
                return default_out
        # Next prefer USB Audio or any device with output channels
        for idx, d in enumerate(devices):
            if d.get("max_output_channels", 0) > 0 and "usb" in d.get("name", "").lower():
                return idx
        for idx, d in enumerate(devices):
            if d.get("max_output_channels", 0) > 0:
                return idx
    except Exception:
        pass
    return None


class SoundFX:
    """Generates and plays stage sound effects (drumroll, applause, fanfare, beep)."""

    def __init__(self, enabled: bool = True):
        self.enabled = enabled
        self.cache: dict[str, "np.ndarray"] = {}

    def play(self, name: str, wait: bool = False) -> None:
        if not self.enabled:
            return
        builder = SFX_BUILDERS.get(name)
        if not builder:
            logger.warning(f"Unknown sound effect '{name}'")
            return
        try:
            import sounddevice as sd
            import numpy as np  # noqa: F401

            audio = self.cache.get(name)
            if audio is None:
                audio = builder()
                self.cache[name] = audio
            logger.info(f"Playing SFX [{name}]")
            speaker_dev = find_working_speaker_device()
            sd.play(audio, samplerate=SFX_RATE, device=speaker_dev)
            if wait:
                sd.wait()
        except Exception as e:
            logger.debug(f"Direct SFX playback via sounddevice failed ({e}).")


class Voice:
    """Text-to-speech engine supporting Kokoro, espeak-ng, or simulation."""

    def __init__(self, engine: str = "auto"):
        self.engine = engine
        self.exe = shutil.which("espeak-ng") or shutil.which("espeak")
        self.kokoro = None
        self.kokoro_lock = threading.Lock()

        if engine in ("auto", "kokoro"):
            # Set HF_HUB_OFFLINE to prevent hanging if running on stage without internet
            if "HF_HUB_OFFLINE" not in os.environ:
                os.environ["HF_HUB_OFFLINE"] = "1"
            try:
                from kokoro import KPipeline
                self.kokoro = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M")
                logger.info("Voice engine: Kokoro neural TTS initialized from local cache.")
            except Exception as e:
                logger.debug(f"Kokoro initialization failed ({e}).")
                if engine == "kokoro":
                    logger.warning("Kokoro requested but unavailable; falling back to espeak.")

        if not self.kokoro and self.exe:
            logger.info(f"Voice engine: espeak-ng initialized ({self.exe}).")
        elif not self.kokoro and not self.exe:
            logger.info("Voice engine: text simulation mode (no TTS binary found).")

    def say(self, text: str, blocking: bool = True) -> float:
        """Speaks the provided text. Returns estimated duration in seconds."""
        spoken = text
        for k, v in TTS_PRONUNCIATION.items():
            spoken = spoken.replace(k, v)

        if self.kokoro:
            try:
                return self._say_kokoro(spoken, blocking=blocking)
            except Exception as e:
                logger.warning(f"Kokoro speech failed ({e}); falling back to espeak.")

        if self.exe:
            return self._say_espeak(spoken, blocking=blocking)

        words = len(text.split())
        est_duration = max(0.5, words / 2.3)
        logger.info(f"[speech sim] '{text}' ({est_duration:.1f}s)")
        if blocking:
            time.sleep(min(est_duration, 0.4))
        return est_duration

    def _say_kokoro(self, text: str, blocking: bool) -> float:
        import sounddevice as sd
        import numpy as np

        chunks = []
        with self.kokoro_lock:
            for _, _, audio in self.kokoro(text, voice="af_heart", speed=1.0):
                if audio is not None:
                    if hasattr(audio, "detach"):
                        audio = audio.detach().cpu().numpy()
                    chunks.append(np.asarray(audio, dtype="float32"))
        if not chunks:
            raise RuntimeError("Kokoro returned empty audio")

        combined = np.concatenate(chunks)
        duration = len(combined) / 24000.0

        speaker_dev = find_working_speaker_device()

        def _play():
            sd.play(combined, samplerate=24000, device=speaker_dev)
            if blocking:
                sd.wait()

        if blocking:
            _play()
        else:
            threading.Thread(target=_play, daemon=True).start()
        return duration

    def _say_espeak(self, text: str, blocking: bool) -> float:
        words = len(text.split())
        est_duration = max(0.5, words / 2.5)

        def _run():
            subprocess.run(
                [self.exe, "-v", "en-us", "-s", "150", "-p", "65", "-a", "130", text],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )

        if blocking:
            _run()
        else:
            threading.Thread(target=_run, daemon=True).start()
        return est_duration


class AudioPlayer:
    """
    Full-featured stage audio player.
    Seamlessly integrates:
      1. Pre-cached WAV playback (zero stage latency).
      2. Dynamic TTS speech via Voice (Kokoro / espeak-ng).
      3. Generated stage Sound Effects (drumroll, fanfare, applause, beep).
      4. Hardware-free mock simulation for dry-run rehearsals.
    """

    def __init__(
        self,
        cache_dir: str = "audio_cache",
        mock_audio: bool = False,
        tts_engine: str = "auto",
        enable_sfx: bool = True,
    ):
        self.cache_dir = os.path.abspath(cache_dir)
        self.mock_audio = mock_audio
        self.is_playing = False
        self._current_process: Optional[subprocess.Popen] = None
        self._stop_event = threading.Event()

        self.sfx = SoundFX(enabled=(enable_sfx and not mock_audio))
        self.voice = Voice(engine="mock" if mock_audio else tts_engine)

        self.player_cmd = None
        if not self.mock_audio:
            if shutil.which("aplay"):
                self.player_cmd = ["aplay", "-q", "-D", "sysdefault"]
            elif shutil.which("ffplay"):
                self.player_cmd = ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet"]
            elif shutil.which("paplay"):
                self.player_cmd = ["paplay"]

    def play_file(self, wav_path: str, blocking: bool = True) -> float:
        """Plays a WAV file from disk."""
        if not os.path.exists(wav_path):
            logger.warning(f"Audio file not found: {wav_path}. Falling back to TTS speech.")
            return self.play_text("Audio file missing, proceeding with simulation.", blocking=blocking)

        duration = get_wav_duration(wav_path)
        logger.info(f"Playing WAV: {os.path.basename(wav_path)} (est. {duration:.1f}s)")

        if self.mock_audio or not self.player_cmd:
            if blocking:
                time.sleep(min(duration, 0.4))
            return duration

        try:
            self.is_playing = True
            cmd = self.player_cmd + [wav_path]
            env = dict(os.environ)
            env["SDL_AUDIODRIVER"] = "alsa"
            env["AUDIODEV"] = "sysdefault"
            self._current_process = subprocess.Popen(cmd, env=env)
            if blocking:
                self._current_process.wait()
                self.is_playing = False
            return duration
        except Exception as e:
            logger.error(f"Playback error ({e})")
            self.is_playing = False
            return duration

    def play_text(self, text: str, blocking: bool = True) -> float:
        """Speaks text dynamically using Voice."""
        if self.mock_audio:
            return self.play_text_mock(text)
        return self.voice.say(text, blocking=blocking)

    def play_text_mock(self, text: str) -> float:
        """Simulates speech playback duration without audio output."""
        words = len(text.split())
        duration = max(0.5, words / 2.3)
        logger.info(f"Mock speaking: '{text}' ({duration:.1f}s)")
        time.sleep(min(duration, 0.3))
        self.is_playing = False
        return duration

    def play_sfx(self, name: str, wait: bool = False) -> None:
        """Plays a stage sound effect (drumroll, fanfare, applause, beep)."""
        self.sfx.play(name, wait=wait)

    def play_cue(
        self,
        cue_key: str,
        fallback_text: str,
        sfx: Optional[str] = None,
        blocking: bool = False,
    ) -> float:
        """
        Coordinates audio for a stage phase:
        Optionally plays SFX, and speaks either cached WAV or dynamic speech.
        """
        if sfx:
            self.play_sfx(sfx, wait=False)

        wav_path = os.path.join(self.cache_dir, f"{cue_key}.wav")
        if os.path.exists(wav_path):
            duration = get_wav_duration(wav_path)
            # If the cached file is a short mock placeholder (<= 0.3s), don't play dummy beep;
            # speak the actual text dynamically!
            if self.mock_audio or duration > 0.3 or len(fallback_text.split()) <= 2:
                return self.play_file(wav_path, blocking=blocking)
            logger.info(f"Skipping mock WAV placeholder ({duration:.2f}s) for {cue_key}; speaking text dynamically.")
        return self.play_text(fallback_text, blocking=blocking)

    def stop(self) -> None:
        """Halts active audio playback."""
        self._stop_event.set()
        if self._current_process and self._current_process.poll() is None:
            try:
                self._current_process.terminate()
                self._current_process.wait(timeout=0.5)
            except Exception:
                pass
        self.is_playing = False
