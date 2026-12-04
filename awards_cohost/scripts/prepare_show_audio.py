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

    for award in manifest.awards:
        segments = {
            f"award_{award.id}_intro": award.intro,
            f"award_{award.id}_suspense": award.suspense_phrase,
            f"award_{award.id}_reveal": f"{award.winner}!",
            f"award_{award.id}_outro": award.outro,
        }

        for cue_key, text in segments.items():
            wav_path = os.path.join(output_dir, f"{cue_key}.wav")
            
            if mock or (not openai_key and not _is_edge_tts_available()):
                # Create offline mock WAV
                logger.info(f"Synthesizing [MOCK]: {cue_key} -> '{text}'")
                create_mock_wav(wav_path, duration_sec=0.25)
            else:
                # Real TTS generation
                _synthesize_text_to_file(text, wav_path, voice=voice, openai_key=openai_key)

            generated_files[cue_key] = wav_path

    logger.info(f"Generated {len(generated_files)} audio segments in: {output_dir}")
    return generated_files

def _is_edge_tts_available() -> bool:
    """Checks if edge_tts library is installed."""
    try:
        import edge_tts  # noqa: F401
        return True
    except ImportError:
        return False

def _synthesize_text_to_file(text: str, output_path: str, voice: str, openai_key: str | None = None) -> None:
    """Invokes Edge-TTS or OpenAI TTS to render text to audio file."""
    if openai_key:
        try:
            from openai import OpenAI
            client = OpenAI(api_key=openai_key)
            response = client.audio.speech.create(model="tts-1", voice="onyx", input=text)
            response.stream_to_file(output_path)
            return
        except Exception as e:
            logger.warning(f"OpenAI TTS failed ({e}). Falling back to Edge-TTS or mock.")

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
    parser.add_argument("--output-dir", default=default_audio_dir, help="Output directory for WAVs")
    parser.add_argument("--voice", default="en-US-ChristopherNeural", help="Voice model name")
    parser.add_argument("--mock", action="store_true", help="Generate mock WAVs without network access")
    args = parser.parse_args()

    manifest = load_manifest(args.config)
    synthesize_show_audio(manifest, args.output_dir, voice=args.voice, mock=args.mock)
    print("Audio pre-generation complete!")

if __name__ == "__main__":
    main()
