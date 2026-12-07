#!/usr/bin/env python3
"""
Pre-renders all speech segments in the awards manifest into cached WAV audio files.
Allows the awards ceremony to run 100% offline with zero cloud API latency on stage.
"""
from __future__ import annotations
import os
import sys
import argparse
import logging
import shutil
import subprocess
import tempfile

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.abspath(os.path.join(current_dir, "..", ".."))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from awards_cohost.core.manifest_parser import load_manifest, AwardsShowManifest
from awards_cohost.core.audio_player import create_mock_wav

logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
logger = logging.getLogger("AudioPreparer")

def synthesize_show_audio(
    manifest: AwardsShowManifest,
    output_dir: str,
    voice: str = "en-US-ChristopherNeural",
    mock: bool = False,
    openai_key: str | None = None,
    piper_model: str | None = None,
    piper_python: str = sys.executable,
) -> dict[str, str]:
    """
    Synthesizes and caches WAV files for all awards show spoken lines.
    
    Args:
        manifest: Loaded AwardsShowManifest instance.
        output_dir: Destination folder for .wav files.
        voice: Voice identifier for Edge-TTS or OpenAI.
        mock: If True, produces synthetic sine audio (zero network required).
        openai_key: Optional OpenAI API key if using cloud TTS.
        
    Returns:
        Dictionary mapping audio cue keys to file paths.
    """
    os.makedirs(output_dir, exist_ok=True)
    generated_files: dict[str, str] = {}

    for award_index, award in enumerate(manifest.awards):
        segments = {
            f"award_{award.id}_intro": award.spoken_intro,
            f"award_{award.id}_suspense": award.suspense_phrase,
            f"award_{award.id}_reveal": f"{award.winner}!",
            f"award_{award.id}_outro": award.outro,
        }
        if award_index == 0:
            segments["award_categories_report"] = manifest.category_report
            if manifest.cohost_intro:
                segments = {"cohost_intro": manifest.cohost_intro, **segments}
                if manifest.cohost_intro_repeat:
                    segments["cohost_intro_repeat"] = manifest.cohost_intro_repeat
        if award_index == len(manifest.awards) - 1:
            segments["show_conclusion"] = f"Thank you everyone from {manifest.show_title}! Congratulations to all our winners!"
            segments["awards_finished"] = "Awards are finished for today, we will see new winner next year in fun awards!"

        for cue_key, text in segments.items():
            wav_path = os.path.join(output_dir, f"{cue_key}.wav")
            
            if piper_model:
                logger.info("Synthesizing [PIPER]: %s", cue_key)
                with tempfile.TemporaryDirectory(dir=output_dir) as temp_dir:
                    slowed_path = os.path.join(temp_dir, "slowed.wav")
                    is_award_intro = cue_key == f"award_{award.id}_intro" and bool(award.intro.strip())
                    parts = (award.spoken_category, award.intro) if is_award_intro else (text,)
                    ffmpeg = ["ffmpeg", "-nostdin", "-loglevel", "error"]
                    for part_index, part in enumerate(parts):
                        raw_path = os.path.join(temp_dir, f"part_{part_index}.wav")
                        subprocess.run(
                            [piper_python, "-m", "piper", "-m", piper_model, "-f", raw_path, "--", part],
                            check=True,
                        )
                        ffmpeg.extend(["-i", raw_path])
                    if is_award_intro:
                        ffmpeg.extend([
                            "-filter_complex",
                            "[0:a]atempo=0.80,apad=pad_dur=2[category];"
                            "[1:a]atempo=0.80[intro];[category][intro]concat=n=2:v=0:a=1",
                        ])
                    else:
                        ffmpeg.extend(["-af", "atempo=0.80"])
                    subprocess.run([*ffmpeg, slowed_path], check=True)
                    os.replace(slowed_path, wav_path)
            elif mock or (not openai_key and not _is_kokoro_available() and not _is_edge_tts_available()):
                # Create offline mock WAV
                logger.info(f"Synthesizing [MOCK]: {cue_key} -> '{text}'")
                create_mock_wav(wav_path, duration_sec=0.25)
            else:
                # Real TTS generation
                _synthesize_text_to_file(text, wav_path, voice=voice, openai_key=openai_key)

            generated_files[cue_key] = wav_path

    logger.info(f"Generated {len(generated_files)} audio segments in: {output_dir}")
    return generated_files

_KOKORO_PIPELINE = None

def _is_kokoro_available() -> bool:
    """Checks if kokoro and soundfile are installed."""
    try:
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        import kokoro  # noqa: F401
        import soundfile  # noqa: F401
        return True
    except Exception:
        return False

def _is_edge_tts_available() -> bool:
    """Checks if edge_tts library is installed."""
    try:
        import edge_tts  # noqa: F401
        return True
    except ImportError:
        return False

def _synthesize_text_to_file(text: str, output_path: str, voice: str, openai_key: str | None = None) -> None:
    """Invokes Kokoro, OpenAI TTS, or Edge-TTS to render text to audio file."""
    global _KOKORO_PIPELINE
    if openai_key:
        try:
            from openai import OpenAI
            client = OpenAI(api_key=openai_key)
            response = client.audio.speech.create(model="tts-1", voice="onyx", input=text)
            response.stream_to_file(output_path)
            return
        except Exception as e:
            logger.warning(f"OpenAI TTS failed ({e}). Falling back to Kokoro/Edge-TTS.")

    if _is_kokoro_available():
        try:
            from kokoro import KPipeline
            import soundfile as sf
            import numpy as np

            if _KOKORO_PIPELINE is None:
                _KOKORO_PIPELINE = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M")

            chunks = []
            for _, _, audio in _KOKORO_PIPELINE(text, voice="af_heart", speed=1.0):
                if audio is not None:
                    if hasattr(audio, "detach"):
                        audio = audio.detach().cpu().numpy()
                    chunks.append(np.asarray(audio, dtype="float32"))
            if chunks:
                combined = np.concatenate(chunks)
                sf.write(output_path, combined, 24000)
                return
        except Exception as e:
            logger.debug(f"Kokoro synthesis failed ({e}). Trying next fallback...")

    try:
        import asyncio
        import edge_tts

        async def _edge_gen():
            communicate = edge_tts.Communicate(text, voice)
            await communicate.save(output_path)

        asyncio.run(_edge_gen())
    except Exception as e:
        logger.warning(f"Edge-TTS failed ({e}). Generating fallback mock WAV.")
        create_mock_wav(output_path, duration_sec=0.5)

def main():
    pkg_dir = os.path.abspath(os.path.join(current_dir, ".."))
    default_config = os.path.join(pkg_dir, "config", "awards_show.yaml")
    default_audio_dir = os.path.join(pkg_dir, "audio_cache")

    parser = argparse.ArgumentParser(description="Pre-render audio for JetArm Awards Show")
    parser.add_argument("--config", default=default_config, help="Path to manifest YAML")
    parser.add_argument("--output-dir", help="Output directory for WAVs")
    parser.add_argument("--voice", default="en-US-ChristopherNeural", help="Voice model name")
    parser.add_argument("--mock", action="store_true", help="Generate mock WAVs without network access")
    parser.add_argument("--piper-model", help="Path to a local Piper ONNX voice model")
    parser.add_argument("--piper-python", default=sys.executable, help="Python executable with Piper installed")
    args = parser.parse_args()
    if args.piper_model:
        if args.mock:
            parser.error("--piper-model cannot be combined with --mock")
        if not args.output_dir:
            parser.error("--piper-model requires a separate --output-dir for rehearsal audio")
        if not shutil.which("ffmpeg"):
            parser.error("Piper audio preparation requires ffmpeg")
        if not all(os.path.isfile(args.piper_model + suffix) for suffix in ("", ".json")):
            parser.error("Piper requires the ONNX model and its adjacent .onnx.json file")

    manifest = load_manifest(args.config)
    synthesize_show_audio(
        manifest, args.output_dir or default_audio_dir, voice=args.voice, mock=args.mock,
        piper_model=args.piper_model, piper_python=args.piper_python,
    )
    print("Audio pre-generation complete!")

if __name__ == "__main__":
    main()
