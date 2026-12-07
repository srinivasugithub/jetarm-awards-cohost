# Fun@ETAS Awards 2026: Stage Operator Guide 🏆🤖

This is the complete operational guide for running the **Hiwonder JetArm 6-DOF Robotic Arm** as the live stage co-host for the **Fun@ETAS Awards 2026** ceremony.

---

## Table of Contents
1. [Quick Start: Resuming Work Next Day](#1-quick-start-resuming-work-next-day)
2. [Hardware & Network Specifications](#2-hardware--network-specifications)
3. [Pre-Flight Readiness Check](#3-pre-flight-readiness-check)
4. [Voice Commands & Stage Controls](#4-voice-commands--stage-controls)
5. [Award Presentation Flow (10 Awards)](#5-award-presentation-flow-10-awards)
6. [Post-Show Conclusion Handling](#6-post-show-conclusion-handling)
7. [Hardware Diagnostics & Testing](#7-hardware-diagnostics--testing)
8. [Hardware Backups & Source Control](#8-hardware-backups--source-control)
9. [Emergency Procedures & Troubleshooting](#9-emergency-procedures--troubleshooting)

---

## 1. Quick Start: Resuming Work Next Day

To launch the live show on the JetArm hardware:

```bash
# 1. Connect to the JetArm Wi-Fi AP: HW-25100698
# 2. SSH into the Jetson Orin Nano:
ssh ubuntu@192.168.149.1   # Password: ubuntu

# 3. Navigate to the project directory:
cd /home/ubuntu/ETAS/jetarm-awards-cohost

# 4. Start the live show:
python3 run_show.py --live
```

When started, the program automatically runs the **Pre-Flight Hardware Check** to ensure all devices are available, initializes neural speech and voice recognition, parks the arm in attentive posture, and begins listening for cues.

---

## 2. Hardware & Network Specifications

| Component | Target Specification |
| :--- | :--- |
| **Compute Controller** | NVIDIA Jetson Orin Nano, Ubuntu 22.04 LTS, ROS 2 Humble |
| **Network** | Wi-Fi Access Point `HW-25100698` (`192.168.149.1`) |
| **SSH Login** | `ubuntu` / `ubuntu` |
| **Robot Arm** | Hiwonder JetArm 6-DOF with serial bus servos (IDs: 1, 2, 3, 4, 5, 10) |
| **Hardware Bus** | `/dev/ttyUSB0` (QinHeng CH341 at 1,000,000 baud) via Hiwonder `Board` SDK |
| **Microphone** | Device 1: **XFM-DP-V0.0.18** circular mic array (`hw:1,0`, 16 kHz mono) |
| **Speaker Output** | ALSA **`sysdefault`** (`device 26` / Card 0) with automatic 24 kHz ➔ 44.1 kHz conversion |
| **TTS Engine** | Offline **Kokoro-82M** (45 pre-rendered WAV clips in `awards_cohost/audio_cache/`) |
| **Speech Recognition** | Offline **Vosk** (`/home/ubuntu/roadshow_bot/vosk-model-small-en-us-0.15`) |
| **Git Repository** | `https://github.com/srinivasugithub/jetarm-awards-cohost.git` (`main`) |

---

## 3. Pre-Flight Readiness Check

At every startup, `run_show.py` verifies device health and detects conflicts:

```text
================================================================
  🔍 PRE-FLIGHT HARDWARE READINESS CHECK
================================================================
  [✓] Show Process:      CLEAN (No conflicting run_show processes)
  [✓] Motors / Bus:      READY (/dev/ttyUSB0 detected (driver PID 1004))
  [✓] Speaker Output:    READY (sysdefault)
  [✓] Microphone Input:  READY (XFM-DP-V0.0.18: USB Audio (hw:1,0))
  [✓] Speech Model:      READY (vosk-model-small-en-us-0.15)
================================================================
```

If another `run_show.py` process is already active or holding audio/serial devices, the runner warns:
```text
  ❌ TASK CONFLICT: Another show runner process is currently running!
     -> PID 40485: python3 run_show.py --live
     Tip: Run 'pkill -f run_show.py' or 'kill -9 <PID>' before starting.
```

---

## 4. Voice Commands & Stage Controls

You can control JetArm using **spoken voice**, a **wireless presentation clicker**, or the **keyboard**.

### Spoken Voice Commands

You can speak the single command word, or precede it with **"hi jet arm"** / **"jetarm"** / **"hi jet ram"**:

| Action | Spoken Trigger | Clicker / Key | Robot Response |
| :--- | :--- | :--- | :--- |
| **Next Award** | `"next award"`, `"next"`, `"hi jet arm next"` | **Spacebar / Enter / PageDown** | Runs full sequence: INTRO ➔ SUSPENSE ➔ REVEAL ➔ OUTRO |
| **Wave** | `"wave"`, `"wave hand"`, `"hi jet arm wave"` | **`W`** | Arm lifts and performs friendly stage greeting wave |
| **Clap** | `"clap"`, `"applause"`, `"hi jet arm clap"` | **`C`** | Plays **Applause SFX** and gripper celebratory clapping |
| **Drumroll** | `"drumroll"`, `"drum"`, `"hi jet arm drumroll"` | **`D`** | Plays **Drumroll SFX** and table suspense tapping |
| **Point Screen** | `"point"`, `"point screen"`, `"hi jet arm point"` | **`P`** | Sweeps up and points grandly at presentation slide |
| **Bow** | `"bow"`, `"gentle bow"`, `"hi jet arm bow"` | **`B`** | Performs polite 30-degree stage bow honoring winner |
| **Replay** | `"replay"`, `"repeat"`, `"hi jet arm replay"` | **`R`** | Re-announces the current award from INTRO to OUTRO |
| **Introduction** | `"hi jet arm"`, `"hello jetarm"` | Voice only | JetArm introduces itself and waves to audience |
| **Emergency Halt**| `"stop"`, `"quit"`, `"hi jet arm stop"` | **`Q`** / **`Esc`** / **Ctrl+C** | Halts movement immediately and parks at rest |

*Note: Isolated single letters like "d", "w", "c" are rejected to avoid false triggers from throat sounds.*

---

## 5. Award Presentation Flow (10 Awards)

All 10 Fun@ETAS 2026 tournament categories announce **Runner-up first**, followed by **Winner**:

1. **UNO Runner-up**: Rastogi Parth (ETAS)
2. **UNO Winner**: Mahesh Babu Yarlagadda (ETAS)
3. **Carrom Singles Runner-up**: Adepu Raviteja (MS/EBB4-ETAS)
4. **Carrom Singles Winner**: Katikani Karthik (MS/ECP2-ETAS)
5. **Carrom Doubles Runners-up**: Adepu Raviteja & Ramella Shashi Kumar (MS/EBB4-ETAS & BGSW/EBW2-SWC)
6. **Carrom Doubles Winners**: Katikani Karthik & Boosa Sravan Kumar (MS/ECP2-ETAS & MS/EBB4-ETAS)
7. **Table Tennis Singles Runner-up**: Katikani Karthik (MS/ECP2-ETAS)
8. **Table Tennis Singles Winner**: Adepu Raviteja (MS/EBB4-ETAS)
9. **Table Tennis Doubles Runners-up**: Boosa Sravan Kumar & Kesidi Yamini (MS/EBB4-ETAS)
10. **Table Tennis Doubles Winners**: Katikani Karthik & Pathan Madhar Khan (MS/ECP2-ETAS & MS/EBB4-ETAS)

### Full-Award Sequential Flow:
When triggered with `"next award"` or clicker:
1. **INTRO** (Look Audience gesture + speaks category & intro) ➔ *1.0s pause*
2. **SUSPENSE** (Drumroll gesture + drumroll sound + speaks suspense phrase) ➔ *1.0s pause*
3. **REVEAL** (Point Screen gesture + fanfare sound + speaks winner name) ➔ *1.0s pause*
4. **OUTRO** (Clap Applause gesture + applause sound + speaks congratulations) ➔ *Stops at OUTRO awaiting next cue*.

---

## 6. Post-Show Conclusion Handling

After Award 10 completes, JetArm announces:
> *"Thank you everyone from Fun at ETAS Awards 2026! Congratulations to all our winners!"*
and takes its final bow (`ShowPhase.FINISHED`).

The interactive program **remains active**. If someone says `"next award"` or presses the clicker again, JetArm bows and says:
> *"Awards are finished for today, we will see new winner next year in fun awards!"*

The show only exits when explicitly told **"stop"** or when the operator presses **`[Q]`**.

---

## 7. Hardware Diagnostics & Testing

Run individual component tests on the Jetson anytime:

```bash
cd /home/ubuntu/ETAS/jetarm-awards-cohost

# 1. Microphone test (listens for 8 seconds and prints recognized words & intents):
python3 run_show.py --test mic

# 2. Wave gesture test:
python3 run_show.py --test wave

# 3. All gestures sequence (Look, Explain, Drumroll, Point, Clap, Bow):
python3 run_show.py --test gestures

# 4. Onboard buzzer & audio SFX:
python3 run_show.py --test buzzer

# 5. Hardware motor serial bus connection:
python3 run_show.py --test hardware

# 6. Run full unit test suite (24 tests):
pytest awards_cohost/tests/
```

---

## 8. Hardware Backups & Source Control

### Hardware Backups on Jetson:
All show files, scripts, and pre-rendered neural audio files are backed up locally on the robot:
- Location: `/home/ubuntu/jetarm_backups/`
  - `jetarm-awards-cohost-backup-20261207_221436.tar.gz` (55 MB compressed archive)
  - `jetarm-awards-cohost-latest-backup/` (Complete directory clone)

To restore from backup if needed:
```bash
cp -r /home/ubuntu/jetarm_backups/jetarm-awards-cohost-latest-backup /home/ubuntu/ETAS/jetarm-awards-cohost
```

### Git Repository:
- **Workstation path**: `/home/skd1cob/AI/jetarm-awards-cohost`
- **GitHub Remote**: `https://github.com/srinivasugithub/jetarm-awards-cohost.git`
- **Branch**: `main` (fully up to date and clean)

---

## 9. Emergency Procedures & Troubleshooting

| Symptom | Cause | Quick Fix |
| :--- | :--- | :--- |
| **Arm does not move** | 12V power supply disconnected or switch off | Verify 12V DC barrel jack is firmly connected and power switch LED is illuminated. |
| **Microphone not hearing voice** | Process conflict or wrong card | Run `pkill -f run_show.py` to kill stale sessions. Run `python3 run_show.py --test mic`. Speak toward the circular mic array. |
| **No audio / speaker silent** | Audio card busy or ALSA conflict | Run `pkill -f aplay` and test `aplay -D sysdefault awards_cohost/audio_cache/show_conclusion.wav`. |
| **Arm collision or errant gesture** | Immediate physical stop needed | Press **`Q`** or **Ctrl+C** in the terminal to trigger software stop, or toggle the 12V power switch for emergency physical disconnect. |
