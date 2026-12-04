#!/usr/bin/env python3
"""
JetArm Awards Ceremony Stage Runner

Interactive runtime and rehearsal loop for live stage award announcements.
Responds to wireless presenter slide clickers, USB remotes, or keyboard spacebar.
"""
from __future__ import annotations
import os
import sys
import time
import argparse
import logging

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.abspath(os.path.join(current_dir, ".."))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from awards_cohost.core.manifest_parser import load_manifest
from awards_cohost.core.arm_controller import ArmController
from awards_cohost.core.audio_player import AudioPlayer
from awards_cohost.core.show_state_machine import ShowStateMachine, ShowPhase

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("ShowRunner")

def print_hud(sm: ShowStateMachine) -> None:
    """Renders stage HUD on the operator terminal."""
    os.system("clear" if os.name == "posix" else "cls")
    print("=" * 64)
    print(f"  🏆  {sm.manifest.show_title.upper()}")
    print(f"  Hosts: {sm.manifest.presenter_name} & {sm.manifest.cohost_name}")
    print("=" * 64)

    if sm.current_phase == ShowPhase.FINISHED:
        print("\n  🎉  ALL AWARDS COMPLETED! CONGRATULATIONS TO ALL WINNERS!\n")
        print("=" * 64)
        return

    award = sm.current_award
    if award:
        print(f"\n  Award [{award.id}/{len(sm.manifest.awards)}]: {award.category}")
        print(f"  Department: {award.department}")
        print(f"  Stage Phase: [{sm.current_phase.name}]")
        print(f"  Arm Gesture: [{sm.arm.current_gesture}]")
        if sm.current_phase in (ShowPhase.REVEAL, ShowPhase.OUTRO):
            print(f"  🏆 Winner: >>> {award.winner} <<<")
        else:
            print("  🏆 Winner: [Hidden until reveal cue]")
    else:
        print("\n  Show State: READY TO START (Press Clicker to begin)")

    print("\n" + "-" * 64)
    print("  Controls: [SPACE / CLICKER] Next Cue  |  [R] Replay  |  [Q / ESC] Quit")
    print("-" * 64 + "\n")

def run_show_loop(
    manifest_path: str,
    audio_dir: str,
    dry_run: bool = False,
    auto_advance: bool = False,
    rehearse_delay: float = 1.5,
) -> None:
    manifest = load_manifest(manifest_path)
    arm = ArmController(dry_run=dry_run)
    audio = AudioPlayer(cache_dir=audio_dir, mock_audio=dry_run)
    sm = ShowStateMachine(manifest=manifest, arm=arm, audio=audio, audio_cache_dir=audio_dir)

    print_hud(sm)

    if auto_advance:
        logger.info(f"--- AUTO-REHEARSAL MODE ACTIVE (Delay: {rehearse_delay}s) ---")
        while sm.current_phase != ShowPhase.FINISHED:
            time.sleep(rehearse_delay)
            sm.trigger_advance()
            print_hud(sm)
        logger.info("Auto-rehearsal complete!")
        return

    # Interactive Clicker Loop
    try:
        import select
        while sm.current_phase != ShowPhase.FINISHED:
            line = input("Press [ENTER/CLICKER] to advance cue, 'r' to replay, 'q' to quit: ").strip().lower()
            if line == "q":
                sm.emergency_reset()
                break
            elif line == "r":
                logger.info("Replaying current award...")
                sm.current_phase = ShowPhase.IDLE
                sm.trigger_advance()
            else:
                sm.trigger_advance()
            print_hud(sm)

    except (KeyboardInterrupt, EOFError):
        sm.emergency_reset()
        print("\nShow stopped by operator.")

def main():
    pkg_dir = os.path.abspath(os.path.dirname(__file__))
    default_config = os.path.join(pkg_dir, "config", "awards_show.yaml")
    default_audio_dir = os.path.join(pkg_dir, "audio_cache")

    parser = argparse.ArgumentParser(description="Hiwonder JetArm Awards Ceremony Co-Host Runner")
    parser.add_argument("--config", default=default_config, help="Path to manifest YAML")
    parser.add_argument("--audio-dir", default=default_audio_dir, help="Path to cached WAV files")
    parser.add_argument("--dry-run", action="store_true", default=True, help="Run without physical arm hardware")
    parser.add_argument("--hardware", action="store_true", help="Connect to physical JetArm hardware")
    parser.add_argument("--auto-advance", action="store_true", help="Auto-advance cues for automated rehearsal/testing")
    parser.add_argument("--rehearse-delay", type=float, default=1.0, help="Delay between cues in auto-advance mode")
    args = parser.parse_args()

    is_dry_run = not args.hardware
    run_show_loop(
        manifest_path=args.config,
        audio_dir=args.audio_dir,
        dry_run=is_dry_run,
        auto_advance=args.auto_advance,
        rehearse_delay=args.rehearse_delay,
    )

if __name__ == "__main__":
    main()
