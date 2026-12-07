import pytest
import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.abspath(os.path.join(current_dir, "..", ".."))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from awards_cohost.core.show_state_machine import ShowStateMachine, ShowPhase
from awards_cohost.core.manifest_parser import load_manifest
from awards_cohost.core.arm_controller import ArmController
from awards_cohost.core.audio_player import AudioPlayer

def test_state_machine_progression(tmp_path):
    yaml_content = """
show_title: "Test Show"
presenter_name: "Host"
cohost_name: "JetArm"
awards:
  - id: 1
    category: "Superstar"
    department: "Sales"
    intro: "Top seller."
    suspense_phrase: "And the winner is..."
    winner: "Bob Smith"
    outro: "Congrats Bob!"
    intro_gesture: "LOOK_AUDIENCE"
    suspense_gesture: "DRUMROLL_TAP"
    reveal_gesture: "POINT_SCREEN"
    outro_gesture: "CLAP_APPLAUSE"
"""
    p = tmp_path / "show.yaml"
    p.write_text(yaml_content)
    manifest = load_manifest(str(p))
    arm = ArmController(dry_run=True)
    audio = AudioPlayer(cache_dir=str(tmp_path), mock_audio=True)
    sm = ShowStateMachine(manifest=manifest, arm=arm, audio=audio)

    assert sm.current_phase == ShowPhase.IDLE
    assert sm.current_award_index == 0

    # Cue 1: Introduces Award 1
    sm.trigger_advance()
    assert sm.current_phase == ShowPhase.INTRO
    assert arm.current_gesture == "LOOK_AUDIENCE"

    # Cue 2: Drumroll / Suspense
    sm.trigger_advance()
    assert sm.current_phase == ShowPhase.SUSPENSE
    assert arm.current_gesture == "DRUMROLL_TAP"

    # Cue 3: Reveal Winner
    sm.trigger_advance()
    assert sm.current_phase == ShowPhase.REVEAL
    assert arm.current_gesture == "POINT_SCREEN"

    # Cue 4: Celebrate / Outro
    sm.trigger_advance()
    assert sm.current_phase == ShowPhase.OUTRO
    assert arm.current_gesture == "CLAP_APPLAUSE"

    # Cue 5: End of Show (since only 1 award)
    sm.trigger_advance()
    assert sm.current_phase == ShowPhase.FINISHED

def test_state_machine_multiple_awards(tmp_path):
    config_path = os.path.abspath(os.path.join(current_dir, "..", "config", "awards_show.yaml"))
    manifest = load_manifest(config_path)
    assert len(manifest.awards) == 10
    
    arm = ArmController(dry_run=True)
    audio = AudioPlayer(cache_dir=str(tmp_path), mock_audio=True)
    sm = ShowStateMachine(manifest=manifest, arm=arm, audio=audio)

    # Award 1
    sm.trigger_advance() # INTRO
    assert sm.current_award_index == 0
    sm.trigger_advance() # SUSPENSE
    sm.trigger_advance() # REVEAL
    sm.trigger_advance() # OUTRO
    
    # Next Cue moves to Award 2 INTRO
    sm.trigger_advance()
    assert sm.current_award_index == 1
    assert sm.current_phase == ShowPhase.INTRO

def test_state_machine_emergency_reset(tmp_path):
    config_path = os.path.abspath(os.path.join(current_dir, "..", "config", "awards_show.yaml"))
    manifest = load_manifest(config_path)
    arm = ArmController(dry_run=True)
    audio = AudioPlayer(cache_dir=str(tmp_path), mock_audio=True)
    sm = ShowStateMachine(manifest=manifest, arm=arm, audio=audio)

    sm.trigger_advance()
    assert sm.current_phase == ShowPhase.INTRO
    sm.emergency_reset()
    assert sm.current_phase == ShowPhase.IDLE
    assert arm.current_gesture == "IDLE_ATTENTIVE"

def test_play_full_award_continuous(tmp_path):
    config_path = os.path.abspath(os.path.join(current_dir, "..", "config", "awards_show.yaml"))
    manifest = load_manifest(config_path)
    arm = ArmController(dry_run=True)
    audio = AudioPlayer(cache_dir=str(tmp_path), mock_audio=True)
    sm = ShowStateMachine(manifest=manifest, arm=arm, audio=audio)

    phases_seen = []
    # Play Award 1 fully
    final_phase = sm.play_full_award(delay_sec=0.01, callback=lambda: phases_seen.append(sm.current_phase))
    assert final_phase == ShowPhase.OUTRO
    assert sm.current_award_index == 0
    assert ShowPhase.INTRO in phases_seen
    assert ShowPhase.SUSPENSE in phases_seen
    assert ShowPhase.REVEAL in phases_seen
    assert ShowPhase.OUTRO in phases_seen

    # Trigger next: Plays Award 2 fully
    final_phase_2 = sm.play_full_award(delay_sec=0.01)
    assert final_phase_2 == ShowPhase.OUTRO
    assert sm.current_award_index == 1

def test_post_show_concluded_cue(tmp_path):
    config_path = os.path.abspath(os.path.join(current_dir, "..", "config", "awards_show.yaml"))
    manifest = load_manifest(config_path)
    arm = ArmController(dry_run=True)
    audio = AudioPlayer(cache_dir=str(tmp_path), mock_audio=True)
    sm = ShowStateMachine(manifest=manifest, arm=arm, audio=audio, concurrent_motion=False)

    sm.current_phase = ShowPhase.FINISHED
    phase = sm.play_full_award(delay_sec=0.01)
    assert phase == ShowPhase.FINISHED
    assert arm.current_gesture in ("GENTLE_BOW", "IDLE_ATTENTIVE")
