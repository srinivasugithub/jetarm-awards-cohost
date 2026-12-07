import pytest
import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.abspath(os.path.join(current_dir, "..", ".."))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from awards_cohost.core.audio_player import (
    AudioPlayer,
    SoundFX,
    Voice,
    create_mock_wav,
    make_applause,
    make_beep,
    make_fanfare,
    make_rimshot,
)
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
    assert len(generated_files) == len(manifest.awards) * 4 + 5
    assert "award_categories_report" in generated_files
    assert "cohost_intro" in generated_files
    assert "cohost_intro_repeat" in generated_files
    assert "show_conclusion" in generated_files
    assert "awards_finished" in generated_files
    for file_path in generated_files.values():
        assert os.path.exists(file_path)

def test_sound_fx_synthesis():
    rimshot = make_rimshot()
    assert len(rimshot) > 0
    applause = make_applause()
    assert len(applause) > 0
    fanfare = make_fanfare()
    assert len(fanfare) > 0
    beep = make_beep()
    assert len(beep) > 0

def test_sound_fx_player():
    sfx = SoundFX(enabled=False)
    # Should not raise even when disabled
    sfx.play("drumroll")
    sfx.play("unknown_cue")

def test_voice_simulation():
    voice = Voice(engine="mock")
    dur = voice.say("Hello JetArm testing voice", blocking=True)
    assert dur > 0.0

def test_play_cue_coordination(tmp_path):
    player = AudioPlayer(cache_dir=str(tmp_path), mock_audio=True)
    dur = player.play_cue("award_1_intro", "Welcome to the award!", sfx="drumroll", blocking=True)
    assert dur > 0.0
