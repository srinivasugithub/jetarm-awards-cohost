import pytest
import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.abspath(os.path.join(current_dir, "..", ".."))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from awards_cohost.core.audio_player import AudioPlayer, create_mock_wav
from awards_cohost.scripts.prepare_show_audio import synthesize_show_audio
from awards_cohost.core.manifest_parser import load_manifest

def test_mock_audio_player(tmp_path):
    player = AudioPlayer(cache_dir=str(tmp_path), mock_audio=True)
    duration = player.play_text_mock("Welcome to our awards ceremony!")
    assert duration > 0.0
    assert player.is_playing is False

def test_create_and_play_mock_wav(tmp_path):
    wav_file = tmp_path / "test_sample.wav"
    created_path = create_mock_wav(str(wav_file), duration_sec=0.2)
    assert os.path.exists(created_path)
    
    player = AudioPlayer(cache_dir=str(tmp_path), mock_audio=True)
    duration = player.play_file(created_path, blocking=True)
    assert duration >= 0.1

def test_synthesize_show_audio_mock(tmp_path):
    config_path = os.path.abspath(os.path.join(current_dir, "..", "config", "awards_show.yaml"))
    manifest = load_manifest(config_path)
    audio_dir = tmp_path / "audio_cache"
    
    generated_files = synthesize_show_audio(manifest, str(audio_dir), mock=True)
    assert len(generated_files) == len(manifest.awards) * 4  # intro, suspense, reveal, outro for each award
    for file_path in generated_files.values():
        assert os.path.exists(file_path)
