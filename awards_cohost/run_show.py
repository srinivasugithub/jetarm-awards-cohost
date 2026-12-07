#!/usr/bin/env python3
"""
JetArm Awards Ceremony Stage Runner

Interactive runtime and rehearsal loop for live stage award announcements.
Responds instantly to wireless presenter slide clickers, USB remotes, or keyboard.
"""
from __future__ import annotations
import argparse
import shutil
from functools import partial
import logging
import os
import re
import select
import sys
import time
import threading
import queue
from typing import Optional

# Ensure offline operation by default for neural models (e.g. Kokoro)
os.environ.setdefault("HF_HUB_OFFLINE", "1")

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.abspath(os.path.join(current_dir, ".."))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from awards_cohost.core.arm_controller import ArmController
from awards_cohost.core.audio_player import AudioPlayer, SoundFX, Voice, find_working_speaker_device
from awards_cohost.core.manifest_parser import load_manifest
from awards_cohost.core.show_state_machine import ShowPhase, ShowStateMachine
from awards_cohost.core.voice_cues import (
    INTRODUCE_CUE, NEXT_AWARD_CUE, REPORT_CATEGORIES_CUE, STOP_CUE, wait_for_cue, winner_requests,
)
from awards_cohost.gestures.stage_gestures import GESTURE_POSES

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("ShowRunner")


def find_task_related_processes() -> list[tuple[int, str]]:
    """Identifies any other running instances of run_show.py or conflicting show scripts."""
    my_pid = os.getpid()
    my_ppid = os.getppid()
    conflicts = []
    if not os.path.exists("/proc"):
        return conflicts
    for p in os.listdir("/proc"):
        if not p.isdigit():
            continue
        pid_int = int(p)
        if pid_int in (my_pid, my_ppid):
            continue
        try:
            with open(f"/proc/{p}/cmdline", "rb") as f:
                cmd = f.read().replace(b"\0", b" ").decode("utf-8", errors="replace").strip()
            # Only match actual Python runners executing run_show.py or robot scripts
            if "python" in cmd and ("run_show.py" in cmd or "jetarm_buddy" in cmd):
                conflicts.append((pid_int, cmd))
        except (OSError, PermissionError):
            pass
    return conflicts


def find_processes_using_file(target_path: str) -> list[tuple[int, str]]:
    """Finds processes holding open file descriptors to target_path or its realpath."""
    if not os.path.exists(target_path) or not os.path.exists("/proc"):
        return []
    real_target = os.path.realpath(target_path)
    my_pid = os.getpid()
    matches = []
    for p in os.listdir("/proc"):
        if not p.isdigit() or int(p) == my_pid:
            continue
        fd_dir = f"/proc/{p}/fd"
        try:
            for fd in os.listdir(fd_dir):
                try:
                    dest = os.path.realpath(os.path.join(fd_dir, fd))
                    if dest == real_target or dest == target_path:
                        with open(f"/proc/{p}/cmdline", "rb") as f:
                            cmd = f.read().replace(b"\0", b" ").decode("utf-8", errors="replace").strip()
                        matches.append((int(p), cmd))
                        break
                except (OSError, PermissionError):
                    pass
        except (OSError, PermissionError):
            pass
    return matches


def check_hardware_readiness(is_live: bool, voice_enabled: bool) -> bool:
    """
    Pre-flight diagnostic check:
    Verifies that microphone, speaker, motor controller serial bus, and voice model
    are available and not locked by another process. If busy or conflicting, displays
    the exact PID and command line of the conflicting process.
    """
    print("=" * 64)
    print("  🔍 PRE-FLIGHT HARDWARE READINESS CHECK")
    print("=" * 64)

    all_ready = True

    # 1. Task-related process conflict check
    task_conflicts = find_task_related_processes()
    if task_conflicts:
        all_ready = False
        print("  ❌ TASK CONFLICT: Another show runner process is currently running!")
        for pid, cmd in task_conflicts:
            print(f"     -> PID {pid}: {cmd}")
        print("     Tip: Run 'pkill -f run_show.py' or 'kill -9 <PID>' before starting.\n")
    else:
        print("  [✓] Show Process:      CLEAN (No conflicting run_show processes)")

    # 2. Arm Motors & Serial Bus
    if is_live:
        serial_dev = "/dev/ttyUSB0"
        if os.path.exists(serial_dev):
            dev_users = find_processes_using_file(serial_dev)
            conflicts = [u for u in dev_users if "run_show.py" in u[1] or "jetarm_buddy" in u[1]]
            if conflicts:
                all_ready = False
                print(f"  ❌ MOTORS / SERIAL:   CONFLICT on {serial_dev}!")
                for pid, cmd in conflicts:
                    print(f"     -> Locked by PID {pid}: {cmd}")
            else:
                user_info = f" (driver PID {dev_users[0][0]})" if dev_users else ""
                print(f"  [✓] Motors / Bus:      READY ({serial_dev} detected{user_info})")
        else:
            print(f"  ⚠️  Motors / Bus:      NOTICE ({serial_dev} not found; verify USB cable & 12V power)")
    else:
        print("  [✓] Motors / Bus:      SIMULATION (Dry-run mode active)")

    # 3. Speaker Output
    speaker_dev = find_working_speaker_device()
    try:
        import sounddevice as sd
        dev_name = sd.query_devices(speaker_dev)["name"] if speaker_dev is not None else "sysdefault"
        print(f"  [✓] Speaker Output:    READY ({dev_name})")
    except Exception as e:
        print(f"  ⚠️  Speaker Output:    WARNING ({e})")

    # 4. Microphone Input
    if voice_enabled:
        mic_dev = find_working_mic_device()
        try:
            import sounddevice as sd
            dev_name = sd.query_devices(mic_dev)["name"] if mic_dev is not None else "sysdefault"
            # Check for conflicting processes holding audio capture nodes
            snd_capture_users = []
            if os.path.exists("/dev/snd"):
                for snd_file in os.listdir("/dev/snd"):
                    if snd_file.endswith("c"):
                        snd_capture_users.extend(find_processes_using_file(f"/dev/snd/{snd_file}"))
            conflicting_mics = [u for u in snd_capture_users if "run_show.py" in u[1] or "jetarm_buddy" in u[1]]
            if conflicting_mics:
                all_ready = False
                print("  ❌ MICROPHONE:         LOCKED by conflicting process!")
                for pid, cmd in conflicting_mics:
                    print(f"     -> Locked by PID {pid}: {cmd}")
            else:
                print(f"  [✓] Microphone Input:  READY ({dev_name})")
        except Exception as e:
            print(f"  ⚠️  Microphone Input:  WARNING ({e})")

        # 5. Speech Model
        model_path = find_default_voice_model()
        if model_path and os.path.isdir(model_path):
            print(f"  [✓] Speech Model:      READY ({os.path.basename(model_path)})")
        else:
            print("  ⚠️  Speech Model:      NOT FOUND (Voice commands will be disabled)")

    print("=" * 64 + "\n")
    return all_ready


def find_default_voice_model() -> Optional[str]:
    """Auto-detects unpacked Vosk model directory on system or Jetson."""
    candidates = [
        "/home/ubuntu/roadshow_bot/vosk-model-small-en-us-0.15",
        "/home/ubuntu/aqu2kor/vosk-model-small-en-us-0.15",
        os.path.expanduser("~/jetarm-voice-test/vosk-model-small-en-us-0.15"),
        os.path.expanduser("~/vosk-model-small-en-us-0.15"),
        os.path.join(parent_dir, "vosk-model-small-en-us-0.15"),
        os.path.join(current_dir, "vosk-model-small-en-us-0.15"),
    ]
    for c in candidates:
        if os.path.isdir(c):
            return c
    return None


def find_working_mic_device() -> Optional[object]:
    """Finds preferred input microphone (prefers Hiwonder circular mic array XFM-DP, then sysdefault)."""
    try:
        import sounddevice as sd
        devices = sd.query_devices()
        # 1. Prefer Hiwonder circular mic array (XFM-DP-V0.0.18 / ring_mic)
        for idx, d in enumerate(devices):
            if d.get("max_input_channels", 0) > 0:
                name = d.get("name", "").lower()
                if "xfm" in name or "ring" in name:
                    return idx
        # 2. Next prefer sysdefault / default
        for idx, d in enumerate(devices):
            if d.get("max_input_channels", 0) > 0 and "sysdefault" in d.get("name", "").lower():
                return idx
        def_in = sd.default.device[0]
        if def_in is not None and def_in >= 0:
            if sd.query_devices(def_in).get("max_input_channels", 0) > 0:
                return def_in
    except Exception:
        pass
    return None


def classify_voice_intent(text: str) -> Optional[str]:
    """Classifies natural spoken text into stage commands.

    Accepts single command words ('wave', 'clap', 'next', 'drumroll', etc.)
    and wake-phrase variations ('hi jet arm wave', 'jetarm next award', 'hi jet ram clap').
    Single-letter vocalizations ('d', 'w', 'c', etc.) are rejected to prevent false positives.
    """
    raw = text.strip().lower()
    if not raw:
        return None

    # Strip optional wake prefixes ("hi jet arm", "hey jetarm", "jet arm", "hi jet ram", etc.)
    cleaned = re.sub(
        r"^(?:hi|hey|hello)?\s*(?:jet\s*arm|jetarm|jet\s*ram|jetram)\s*",
        "",
        raw,
        flags=re.IGNORECASE,
    ).strip()

    # If the user only said the greeting ("hi jet arm", "hello jetarm") with no command:
    if not cleaned and any(g in raw for g in ("jet arm", "jetarm", "jet ram", "jetram")):
        return "introduce"

    target = cleaned if cleaned else raw
    t = f" {target} "

    # Emergency halt takes top precedence
    if any(w in t for w in (" stop ", " quit ", " exit ", " halt ", " emergency ")):
        return "stop"

    # [W] Wave gesture commands
    if any(w in t for w in (" wave ", " waving ", " wave hand ", " wave hello ", " say hello ")):
        return "wave"

    # [C] Clap / Applause gesture commands
    if any(w in t for w in (" clap ", " clapping ", " applause ", " applaud ", " round of applause ")):
        return "clap"

    # [D] Drumroll gesture commands
    if any(w in t for w in (" drumroll ", " drum roll ", " drumming ", " drum ", " tap table ", " tap ", " drum roll please ")):
        return "drumroll"

    # [P] Point Screen gesture commands
    if any(w in t for w in (" point screen ", " point to screen ", " point at screen ", " point ", " pointing ", " look at screen ", " show screen ")):
        return "point"

    # [B] Bow gesture commands
    if any(w in t for w in (" gentle bow ", " take a bow ", " bow ", " bowing ", " bow down ")):
        return "bow"

    # [R] Replay / Repeat award commands
    if any(w in t for w in (" replay ", " repeat ", " play again ", " again ", " once more ", " repeat award ", " replay award ")):
        return "replay"

    # Introductions & Category Listing
    if any(w in t for w in (" introduce ", " introduces ", " introduction ", " who are you ", " cohost ", " co host ")):
        return "introduce"
    if any(w in t for w in (" category ", " categories ", " category report ", " report categories ", " award categories ")):
        return "categories"

    # Advance to next award
    if any(w in t for w in (" next award ", " next ", " award ", " continue ", " advance ", " go next ")):
        return "next"

    return None


def _voice_listener_thread(
    voice_model,
    audio: AudioPlayer,
    stop_event: threading.Event,
    action_queue: "queue.Queue[str]",
    pulse_source: Optional[str] = None,
    mic_device: Optional[int] = None,
) -> None:
    """Continuously listens to microphone in background and pushes recognized cues to action_queue."""
    try:
        from vosk import KaldiRecognizer, SetLogLevel
        import sounddevice as sd
        import json
    except ImportError:
        logger.warning("Vosk or sounddevice not installed for live voice recognition.")
        return

    SetLogLevel(-1)
    sample_rate = 16000
    try:
        recognizer = KaldiRecognizer(voice_model, sample_rate)
    except Exception as e:
        logger.warning(f"Failed to create KaldiRecognizer: {e}")
        return

    dev = mic_device if mic_device is not None else find_working_mic_device()
    dev_str = f"device {dev}" if dev is not None else "default mic"
    logger.info(f"🎤 Voice Recognition Active ({dev_str}): listening continuously for 'next award'...")

    audio_q: queue.Queue[bytes] = queue.Queue(maxsize=100)

    def audio_callback(indata, frames, time_info, status):
        # Drop incoming audio while JetArm is speaking so it doesn't self-trigger
        if not audio.is_playing and not stop_event.is_set():
            try:
                audio_q.put_nowait(bytes(indata))
            except queue.Full:
                pass

    try:
        with sd.RawInputStream(
            samplerate=sample_rate,
            blocksize=4000,
            device=dev,
            dtype="int16",
            channels=1,
            callback=audio_callback,
        ):
            while not stop_event.is_set():
                try:
                    data = audio_q.get(timeout=0.1)
                except queue.Empty:
                    continue

                if audio.is_playing:
                    recognizer.Reset()
                    continue

                accepted = recognizer.AcceptWaveform(data)
                if accepted:
                    res = json.loads(recognizer.Result())
                    text = res.get("text", "").strip()
                else:
                    res = json.loads(recognizer.PartialResult())
                    text = res.get("partial", "").strip()

                if not text:
                    continue

                intent = classify_voice_intent(text)
                if intent:
                    logger.info(f"\n🎤 Recognized Voice Command: '{intent.upper()}' (heard '{text}')")
                    recognizer.Reset()
                    # Drain any remaining audio in queue to prevent double trigger
                    while not audio_q.empty():
                        try:
                            audio_q.get_nowait()
                        except queue.Empty:
                            break
                    action_queue.put(intent)
                    time.sleep(0.3)
    except Exception as e:
        logger.error(f"Voice listener error: {e}")


def run_voice_awards(manifest, audio_dir: str, model, audio: AudioPlayer, listen=None) -> None:
    listen = listen or wait_for_cue
    playlist = [
        (award.category, [
            os.path.join(audio_dir, f"award_{award.id}_{cue}.wav")
            for cue in ("intro", "suspense", "reveal", "outro")
        ])
        for award in manifest.awards
    ]
    intro_path = os.path.join(audio_dir, "cohost_intro.wav") if manifest.cohost_intro else None
    for _, clips in playlist:
        for clip in clips:
            if not os.path.isfile(clip):
                raise SystemExit(f"Missing rehearsal audio: {clip}. Prepare the Piper audio first.")
    if audio.mock_audio or not audio.player_cmd:
        raise SystemExit("Voice rehearsal needs a working audio player and non-mock audio.")

    requests = {}
    for award_index, (category, _) in enumerate(playlist):
        for phrase in winner_requests(category):
            requests[phrase] = award_index if phrase not in requests else None
    announced_count = 0
    print('To repeat a winner, say "repeat winner of" followed by the category name.', flush=True)
    try:
        while True:
            commands = (NEXT_AWARD_CUE, REPORT_CATEGORIES_CUE, STOP_CUE)
            if intro_path:
                commands += (INTRODUCE_CUE,)
            command = listen(model, (*commands, *requests))
            if command == STOP_CUE:
                print("Voice rehearsal stopped.")
                break
            if command == REPORT_CATEGORIES_CUE:
                print(manifest.category_report, flush=True)
                audio.play_cue("award_categories_report", manifest.category_report, blocking=True)
                continue
            if command == INTRODUCE_CUE:
                if not os.path.isfile(intro_path):
                    print(f"Missing welcome audio: {intro_path}. Regenerate the Piper audio.", flush=True)
                else:
                    audio.play_file(intro_path, blocking=True)
                intro_path = (
                    os.path.join(audio_dir, "cohost_intro_repeat.wav")
                    if manifest.cohost_intro_repeat else None
                )
                continue
            if command in requests:
                award_index = requests[command]
                if award_index is None:
                    print("That category name is ambiguous. Try the full category name.", flush=True)
                elif award_index >= announced_count:
                    print(f"The winner of {playlist[award_index][0]} has not been announced yet.", flush=True)
                else:
                    category, clips = playlist[award_index]
                    print(f"Repeating the winner of {category}.", flush=True)
                    audio.play_file(clips[2], blocking=True)
                continue
            if announced_count >= len(playlist):
                print('All awards have already been announced. Say "report the awards category" or "stop".', flush=True)
                continue
            category, clips = playlist[announced_count]
            print(f"Announcing: {category}", flush=True)
            for clip in clips:
                audio.play_file(clip, blocking=True)
            announced_count += 1
    except KeyboardInterrupt:
        print("\nVoice rehearsal stopped.")
    except RuntimeError as error:
        raise SystemExit(f"Microphone capture failed: {error}") from error
    finally:
        audio.stop()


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
    print("  Controls: [SPACE / ENTER / CLICKER] Next Cue  |  [R] Replay  |  [Q / ESC] Quit")
    print("  Gestures: [W] Wave  |  [C] Clap  |  [D] Drumroll  |  [P] Point Screen  |  [B] Bow")
    print("  Voice:    Say 'next award' | 'wave' | 'clap' | 'drumroll' | 'point' | 'bow' | 'replay'")
    print("-" * 64 + "\n")


def read_interactive_key(timeout: float = 0.2) -> str:
    """
    Reads a single keypress or clicker escape sequence without requiring Enter.
    Handles wireless presentation clickers (PageDown, Right, Left, B, Space).
    """
    if not (os.name == "posix" and sys.stdin.isatty()):
        return ""

    import termios
    import tty

    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)
        rlist, _, _ = select.select([sys.stdin], [], [], timeout)
        if not rlist:
            return ""

        ch = sys.stdin.read(1)
        if ch == "\x1b":  # Escape sequence (arrows, PageDown, Esc)
            rlist, _, _ = select.select([sys.stdin], [], [], 0.05)
            if not rlist:
                return "q"  # Bare Esc key acts as quit / emergency stop
            seq = sys.stdin.read(2)
            if seq in ("[C", "[B", "[6"):  # Right arrow, Down arrow, PageDown
                return " "  # Advance
            if seq in ("[D", "[A", "[5"):  # Left arrow, Up arrow, PageUp
                return "r"  # Replay / back
            return ""
        return ch.lower()
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)


def run_show_loop(
    manifest_path: str,
    audio_dir: str,
    dry_run: bool = True,
    backend: str = "rclpy",
    tts_engine: str = "auto",
    auto_advance: bool = False,
    rehearse_delay: float = 1.0,
    voice_model=None,
    enable_sfx: bool = True,
    pulse_source: str | None = None,
    mic_device: Optional[int] = None,
) -> None:
    manifest = load_manifest(manifest_path)
    audio = AudioPlayer(
        cache_dir=audio_dir,
        mock_audio=(dry_run and tts_engine == "mock"),
        tts_engine=tts_engine,
        enable_sfx=enable_sfx,
    )
    arm = ArmController(dry_run=dry_run, backend=backend)

    sm = ShowStateMachine(
        manifest=manifest,
        arm=arm,
        audio=audio,
        audio_cache_dir=audio_dir,
        concurrent_motion=True,
        debounce_sec=0.35,
    )

    action_queue: "queue.Queue[str]" = queue.Queue()
    stop_event = threading.Event()
    voice_thread = None
    if voice_model is not None:
        voice_thread = threading.Thread(
            target=_voice_listener_thread,
            args=(voice_model, audio, stop_event, action_queue, pulse_source, mic_device),
            daemon=True,
        )
        voice_thread.start()

    print_hud(sm)

    if auto_advance:
        logger.info(f"--- AUTO-REHEARSAL MODE ACTIVE (Delay: {rehearse_delay}s) ---")
        while sm.current_phase != ShowPhase.FINISHED:
            sm.play_full_award(delay_sec=rehearse_delay, callback=lambda: print_hud(sm))
            time.sleep(rehearse_delay)
        logger.info("Auto-rehearsal complete!")
        stop_event.set()
        arm.close()
        return

    # Interactive Clicker / Keyboard / Voice Loop
    try:
        is_tty = os.name == "posix" and sys.stdin.isatty()
        while not stop_event.is_set():
            action = None
            try:
                action = action_queue.get_nowait()
            except queue.Empty:
                pass

            if not action and is_tty:
                key = read_interactive_key(timeout=0.1)
                if key in ("q", "\x03"):
                    action = "stop"
                elif key in (" ", "\r", "\n"):
                    action = "next"
                elif key == "r":
                    action = "replay"
                elif key == "w":
                    action = "wave"
                elif key == "c":
                    action = "clap"
                elif key == "d":
                    action = "drumroll"
                elif key == "p":
                    action = "point"
                elif key == "b":
                    action = "bow"

            if not action and not is_tty:
                rlist, _, _ = select.select([sys.stdin], [], [], 0.05)
                if rlist:
                    line = sys.stdin.readline().strip().lower()
                    if line in ("q", "quit", "\x03"):
                        action = "stop"
                    elif line in ("", "next", " "):
                        action = "next"
                    elif line == "r":
                        action = "replay"

            if not action:
                continue

            if action == "stop":
                sm.emergency_reset()
                break
            elif action == "next":
                sm.play_full_award(delay_sec=1.0, callback=lambda: print_hud(sm))
            elif action == "replay":
                logger.info("🎤 Voice Command Action: REPLAY")
                sm.replay_current_award(delay_sec=1.0, callback=lambda: print_hud(sm))
            elif action == "introduce":
                logger.info("🎤 Voice Command Action: INTRODUCE")
                audio.play_cue("cohost_intro", sm.manifest.cohost_intro)
                sm.arm.wave()
            elif action == "categories":
                logger.info("🎤 Voice Command Action: CATEGORIES")
                audio.play_cue("award_categories_report", sm.manifest.category_report)
            elif action == "wave":
                logger.info("🎤 Voice Command Gesture: [W] WAVE")
                sm.arm.wave()
            elif action == "clap":
                logger.info("🎤 Voice Command Gesture: [C] CLAP")
                audio.play_sfx("applause")
                sm.arm.clap()
            elif action == "drumroll":
                logger.info("🎤 Voice Command Gesture: [D] DRUMROLL")
                audio.play_sfx("drumroll")
                sm.arm.drumroll_tap()
            elif action == "point":
                logger.info("🎤 Voice Command Gesture: [P] POINT SCREEN")
                sm.arm.point_screen()
            elif action == "bow":
                logger.info("🎤 Voice Command Gesture: [B] BOW")
                sm.arm.gentle_bow()

    except (KeyboardInterrupt, EOFError):
        sm.emergency_reset()
        print("\nShow stopped by operator.")
    finally:
        stop_event.set()
        arm.close()


def run_diagnostics(test_name: str, dry_run: bool, backend: str, tts_engine: str) -> None:
    """Standalone diagnostic routines matching jetarm_examples testing style."""
    logger.info(f"--- Running JetArm Diagnostic Test: [{test_name}] ---")

    if test_name == "tts":
        voice = Voice(engine=tts_engine)
        text = "Hello! I am JetArm, your stage co-host. Can you hear me clearly?"
        logger.info(f"Testing speech: '{text}'")
        voice.say(text, blocking=True)
        logger.info("TTS test complete.")

    elif test_name == "sfx":
        sfx = SoundFX(enabled=True)
        for name in ("drumroll", "fanfare", "applause", "beep"):
            logger.info(f"Playing SFX: {name}")
            sfx.play(name, wait=True)
            time.sleep(0.5)
        logger.info("SFX test complete.")

    elif test_name == "wave":
        arm = ArmController(dry_run=dry_run, backend=backend)
        try:
            logger.info("Executing Wave...")
            arm.wave()
            logger.info("Wave test complete.")
        finally:
            arm.close()

    elif test_name == "gestures":
        arm = ArmController(dry_run=dry_run, backend=backend)
        try:
            for gesture in ("LOOK_AUDIENCE", "EXPLAIN_GESTURE", "DRUMROLL_TAP", "POINT_SCREEN", "CLAP_APPLAUSE", "GENTLE_BOW"):
                logger.info(f"Executing gesture: {gesture}")
                arm.play_gesture(gesture, animated=True)
                time.sleep(0.5)
            logger.info("All gestures tested successfully.")
        finally:
            arm.close()

    elif test_name == "buzzer":
        arm = ArmController(dry_run=dry_run, backend=backend)
        try:
            logger.info("Testing onboard buzzer...")
            res = arm.beep(repeat=3)
            if res is None:
                logger.info("Hardware buzzer not available on this bus; testing audio beep SFX.")
                sfx = SoundFX(enabled=True)
                sfx.play("beep", wait=True)
            logger.info("Buzzer test complete.")
        finally:
            arm.close()

    elif test_name == "hardware":
        arm = ArmController(dry_run=False, backend=backend)
        try:
            logger.info(f"Connected: {arm.is_connected}, Backend: {arm.backend}")
            if arm.is_connected:
                logger.info("Hardware connection verified.")
                arm.go_rest()
            else:
                logger.warning("Hardware connection could not be established.")
        finally:
            arm.close()

    elif test_name == "mic":
        model_path = find_default_voice_model()
        if not model_path:
            logger.warning("No Vosk speech model found on this system.")
            return
        try:
            from vosk import Model, KaldiRecognizer, SetLogLevel
            import sounddevice as sd
            import json

            SetLogLevel(-1)
            logger.info(f"Loading Vosk model from: {model_path}")
            model = Model(model_path)
            rec = KaldiRecognizer(model, 16000)
            dev = find_working_mic_device()
            try:
                dev_name = sd.query_devices(dev)["name"] if dev is not None else "system default"
            except Exception:
                dev_name = "default"
            dev_str = f"device {dev} ({dev_name})" if dev is not None else "default mic"
            logger.info(f"🎤 Listening to {dev_str}... Speak 'next award', 'wave', etc. (listening for 8s)...")
            with sd.RawInputStream(samplerate=16000, blocksize=4000, device=dev, dtype="int16", channels=1) as stream:
                for _ in range(32):
                    data, _ = stream.read(4000)
                    if rec.AcceptWaveform(bytes(data)):
                        res = json.loads(rec.Result())
                        text = res.get("text", "").strip()
                        if text:
                            intent = classify_voice_intent(text)
                            logger.info(f"🎤 Heard: '{text}' -> Intent: [{intent}]")
                    else:
                        partial = json.loads(rec.PartialResult()).get("partial", "").strip()
                        if partial:
                            intent = classify_voice_intent(partial)
                            if intent:
                                logger.info(f"🎤 Heard (partial): '{partial}' -> Intent: [{intent}]")
                final = json.loads(rec.FinalResult()).get("text", "").strip()
                if final:
                    intent = classify_voice_intent(final)
                    logger.info(f"🎤 Heard (final): '{final}' -> Intent: [{intent}]")
            logger.info("Microphone test complete.")
        except Exception as e:
            logger.error(f"Microphone test error: {e}")

    else:
        logger.error(f"Unknown test '{test_name}'. Available: tts, sfx, wave, gestures, buzzer, hardware, mic")


def main():
    pkg_dir = os.path.abspath(os.path.dirname(__file__))
    default_config = os.path.join(pkg_dir, "config", "awards_show.yaml")
    default_audio_dir = os.path.join(pkg_dir, "audio_cache")

    parser = argparse.ArgumentParser(description="Hiwonder JetArm Awards Ceremony Co-Host Runner")
    parser.add_argument("--config", default=default_config, help="Path to manifest YAML")
    parser.add_argument("--audio-dir", default=default_audio_dir, help="Path to cached WAV files")
    parser.add_argument("--dry-run", action="store_true", help="Rehearsal simulation mode (arm does not move)")
    parser.add_argument("--live", action="store_true", help="Connect to physical JetArm hardware over ROS 2")
    parser.add_argument("--hardware", action="store_true", help="Alias for --live")
    parser.add_argument("--backend", choices=["rclpy", "cli", "board", "mock"], default="rclpy", help="ROS 2 or Board backend (rclpy, board, or cli)")
    parser.add_argument("--tts", choices=["auto", "kokoro", "espeak", "mock"], default="auto", help="Text-to-speech engine")
    parser.add_argument("--no-sfx", action="store_true", help="Disable sound effects")
    parser.add_argument("--auto-advance", action="store_true", help="Auto-advance cues for automated rehearsal/testing")
    parser.add_argument("--rehearse-delay", type=float, default=1.0, help="Delay between cues in auto-advance mode")
    parser.add_argument("--voice", dest="voice", action="store_true", default=None, help="Enable microphone voice control")
    parser.add_argument("--no-voice", dest="voice", action="store_false", help="Disable microphone voice control")
    parser.add_argument("--voice-model", help='Path to unpacked English Vosk model; say "next award" to advance')
    parser.add_argument("--voice-rehearsal", action="store_true", help="Run audio-only voice rehearsal loop")
    microphone_options = parser.add_mutually_exclusive_group()
    microphone_options.add_argument("--mic-device", type=int, help="Input device number from python -m sounddevice")
    microphone_options.add_argument("--pulse-source", help='PulseAudio input source (use "default" on WSLg)')
    parser.add_argument("--test", choices=["tts", "sfx", "wave", "gestures", "buzzer", "hardware", "mic"], help="Run a standalone hardware diagnostic test")
    args = parser.parse_args()
    if args.mic_device is not None and args.mic_device < 0:
        parser.error("--mic-device requires a nonnegative input device number")

    is_live = bool(args.live or args.hardware)
    dry_run = not is_live

    if args.test:
        run_diagnostics(args.test, dry_run=dry_run, backend=args.backend, tts_engine=args.tts)
        return

    voice_enabled = args.voice if args.voice is not None else True

    # Pre-flight Hardware Readiness Check
    ready = check_hardware_readiness(is_live=is_live, voice_enabled=voice_enabled)
    if not ready:
        logger.warning("⚠️  Pre-flight check detected hardware or process conflicts. See above for details.")

    voice_model = None
    if voice_enabled and not args.auto_advance:
        model_path = args.voice_model or find_default_voice_model()
        if model_path and os.path.isdir(model_path):
            try:
                from vosk import Model

                if args.pulse_source is None:
                    import sounddevice
                    mic_dev = args.mic_device if args.mic_device is not None else find_working_mic_device()
                    if mic_dev is not None:
                        sounddevice.default.device = (mic_dev, sounddevice.default.device[1])
                voice_model = Model(model_path)
                logger.info(f"🎤 Voice recognition loaded from: {model_path}")
            except Exception as e:
                logger.warning(f"Voice recognition initialization failed ({e}). Proceeding without voice control.")
        elif args.voice_model:
            parser.error(f"Vosk model directory not found: {args.voice_model}")

    if args.voice_rehearsal and voice_model:
        run_voice_awards(
            manifest=load_manifest(args.config),
            audio_dir=args.audio_dir,
            model=voice_model,
            audio=AudioPlayer(cache_dir=args.audio_dir, mock_audio=dry_run, tts_engine=args.tts, enable_sfx=(not args.no_sfx)),
            listen=partial(wait_for_cue, pulse_source=args.pulse_source),
        )
        return

    run_show_loop(
        manifest_path=args.config,
        audio_dir=args.audio_dir,
        dry_run=dry_run,
        backend=args.backend,
        tts_engine=args.tts,
        auto_advance=args.auto_advance,
        rehearse_delay=args.rehearse_delay,
        voice_model=voice_model,
        enable_sfx=(not args.no_sfx),
        pulse_source=args.pulse_source,
        mic_device=args.mic_device,
    )


if __name__ == "__main__":
    main()
