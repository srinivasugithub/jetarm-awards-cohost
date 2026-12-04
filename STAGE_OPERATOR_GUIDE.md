# JetArm Awards Ceremony Co-Host: Stage Operator Guide 🏆

This is the all-in-one operator manual for running the **Hiwonder JetArm 6-DOF Robotic Arm** as an embodied awards co-host during live department and fun activity awards ceremonies.

---

## Table of Contents
1. [Overview: How the Show Works](#1-overview-how-the-show-works)
2. [Quick Reference: What to Click & Press](#2-quick-reference-what-to-click--press)
3. [Step 1: How to Feed Your Script & Winners](#3-step-1-how-to-feed-your-script--winners)
4. [Step 2: Pre-Generate the Audio (Offline Mode)](#4-step-2-pre-generate-the-audio-offline-mode)
5. [Step 3: Rehearse on Your Laptop (Dry-Run Mode)](#5-step-3-rehearse-on-your-laptop-dry-run-mode)
6. [Step 4: Live Stage Setup & Connections](#6-step-4-live-stage-setup--connections)
7. [Step 5: Running Live on Stage](#7-step-5-running-live-on-stage)
8. [Emergency Controls & Troubleshooting](#8-emergency-controls--troubleshooting)

---

## 1. Overview: How the Show Works

During each award, the JetArm acts as your physical co-host alongside the human presenter:

```
[ Clicker Cue 1 ] ──▶  INTRO: JetArm faces the audience and explains the award overview.
[ Clicker Cue 2 ] ──▶  DRUMROLL: JetArm lowers and executes rhythmic suspense tapping.
[ Clicker Cue 3 ] ──▶  REVEAL: JetArm raises up, points at the screen/stage, and announces the WINNER!
[ Clicker Cue 4 ] ──▶  CELEBRATE: JetArm claps its gripper and celebrates while the winner approaches.
[ Clicker Cue 5 ] ──▶  Advances to the next award category.
```

---

## 2. Quick Reference: What to Click & Press

Whether you are using a wireless USB presentation remote (clicker) or a laptop keyboard, the controls are identical:

| Action | Presentation Clicker | Laptop Keyboard | What Happens on Stage |
| :--- | :--- | :--- | :--- |
| **Advance Cue** | **Forward / Right Arrow / PageDown** | **`Spacebar`** or **`Enter`** | Steps to the next phase (Intro $\rightarrow$ Drumroll $\rightarrow$ Winner $\rightarrow$ Celebrate $\rightarrow$ Next Award). |
| **Replay Award** | (Assigned button if programmable) | **`R`** | Restarts the current award from the beginning. |
| **Emergency Stop** | (Blackout / Blank button) | **`Q`** or **`Esc`** | **Instantly silences all audio** and moves the arm to safe neutral park posture. |

---

## 3. Step 1: How to Feed Your Script & Winners

All script content, inside jokes, department names, and winners are stored in one readable file:
📁 **File location:** `awards_cohost/config/awards_show.yaml`

Open this file in any text editor and fill in your awards:

```yaml
show_title: "Annual Department & Fun Awards 2026"
presenter_name: "Host"
cohost_name: "JetArm"

awards:
  - id: 1
    category: "The Midnight Bug Hunter"
    department: "Quality Assurance & Testing"
    intro: "Our opening award of the evening honors someone who catches bugs that nobody else could see, and probably dreams in stack traces."
    suspense_phrase: "And the bug-hunting champion is..."
    winner: "Sarah Jenkins"
    outro: "Congratulations Sarah! Please come forward to collect your trophy!"
    intro_gesture: "LOOK_AUDIENCE"
    suspense_gesture: "DRUMROLL_TAP"
    reveal_gesture: "POINT_SCREEN"
    outro_gesture: "CLAP_APPLAUSE"

  - id: 2
    category: "The Caffeine Powered Architect"
    department: "Cloud & Infrastructure"
    intro: "This next honor goes to the engineer who single-handedly converted over one thousand cups of coffee into five nines of production uptime."
    suspense_phrase: "The trophy goes to..."
    winner: "David Rodriguez"
    outro: "Give it up for David! Thank you for keeping our servers breathing!"
    intro_gesture: "EXPLAIN_GESTURE"
    suspense_gesture: "DRUMROLL_TAP"
    reveal_gesture: "POINT_SCREEN"
    outro_gesture: "CLAP_APPLAUSE"

  - id: 3
    category: "Department of the Year"
    department: "Cross-Functional"
    intro: "And now for our pinnacle team recognition: the department that delivered beyond expectations and made this year unforgettable."
    suspense_phrase: "And the Department of the Year is..."
    winner: "AI Platform & Robotics Group"
    outro: "Huge congratulations to the entire AI Platform and Robotics Group! Everyone please stand and applaud!"
    intro_gesture: "LOOK_AUDIENCE"
    suspense_gesture: "DRUMROLL_TAP"
    reveal_gesture: "POINT_SCREEN"
    outro_gesture: "GENTLE_BOW"
```

### Available Arm Gestures:
You can choose which gesture matches each moment in the YAML file:
* **`LOOK_AUDIENCE`**: Arm centers and gestures out toward the crowd.
* **`EXPLAIN_GESTURE`**: Conversational, lively arm movements matching speech cadence.
* **`DRUMROLL_TAP`**: Arm tilts down toward the table and taps rhythmically to build suspense.
* **`POINT_SCREEN`**: Arm sweeps high and points directly at the projection screen.
* **`CLAP_APPLAUSE`**: Gripper rapid-fires open/close clapping with a victory bounce.
* **`GENTLE_BOW`**: Arm executes a dignified 30-degree stage bow honoring the winner.
* **`IDLE_ATTENTIVE`**: Neutral upright pose, angled toward the human presenter.

---

## 4. Step 2: Pre-Generate the Audio (Offline Mode)

Run this script **before the event** while you have internet access. It converts all your text into high-quality `.wav` audio files cached on disk. Once generated, **no internet or cloud API is needed on stage**.

```bash
# Option A: Offline Fast Mock Audio (for immediate testing without waiting):
python3 awards_cohost/scripts/prepare_show_audio.py --mock

# Option B: Studio-Quality Neural Voice (Recommended for the actual show):
python3 awards_cohost/scripts/prepare_show_audio.py --voice en-US-ChristopherNeural
```

*All generated audio is safely stored in `awards_cohost/audio_cache/`.*

---

## 5. Step 3: Rehearse on Your Laptop (Dry-Run Mode)

You can rehearse right now on your computer without plugging in the robotic arm:

### A. Interactive Clicker Rehearsal
Run:
```bash
python3 run_show.py --dry-run
```
* **What you see:** A stage HUD display with the current category, department, and winner name.
* **What you do:** Press **`Enter`** or **`Spacebar`** to trigger each speech line and gesture transition.

### B. Automated Rehearsal Walkthrough
Run:
```bash
python3 run_show.py --dry-run --auto-advance --rehearse-delay 1.0
```
* This walks through the entire ceremony automatically so you can listen to all voice lines and verify timings end-to-end.

---

## 6. Step 4: Connecting the Arm Hardware to Your Laptop

### Important: `--dry-run` vs. `--hardware`
* **`--dry-run` (Rehearsal Only):** The physical arm **will NOT move**. It displays gestures on your laptop screen and plays audio so you can practice timing safely without hardware plugged in.
* **`--hardware` (Live Movement):** Transmits real movement packets to the 6-DOF bus servos. Use this when connected to the arm!

---

### Hardware Connection Architecture

```
METHOD A: Direct USB Cable (Laptop runs the show, Arm follows via USB)
┌──────────────────────┐         USB Cable         ┌────────────────────────┐
│    Your Laptop       │──────────────────────────▶│  JetArm STM32 Board   │
│ run_show.py --hardw. │   (/dev/ttyUSB0 or COM)   │ (Moves the bus servos) │
└──────────────────────┘                           └────────────────────────┘

METHOD B: Over Wi-Fi / SSH (Jetson onboard the Arm runs the show)
┌──────────────────────┐         Wi-Fi / SSH       ┌────────────────────────┐
│    Your Laptop       │ - - - - - - - - - - - - -▶│  NVIDIA Jetson Board   │
│ (Press clicker cues) │     (192.168.149.1)       │ (Onboard the Arm Base) │
└──────────────────────┘                           └────────────────────────┘
```

---

### Method A: Direct USB Cable (Easiest from Laptop)
In this setup, your laptop runs the show runner script and controls the arm directly through a USB cable.

1. **Power the Arm:** Plug the **12V / 5A DC power adapter** into the JetArm’s STM32 base board.
2. **Connect the USB Cable:** Plug a standard USB data cable from your laptop into the **Micro-USB / Type-C port on the STM32 board** (or the USB-to-UART debug port on the base).
3. **Launch Live Controller on Laptop:**
   ```bash
   python3 run_show.py --hardware
   ```
   * The program automatically detects the serial connection (e.g. `/dev/ttyUSB0` on Linux or `COMx` on Windows) using the Hiwonder servo bus protocol.
   * As you click, the arm physically executes the stage gestures.

---

### Method B: Over Wi-Fi / SSH or Internet (Onboard Jetson)
Because the JetArm already has an onboard **NVIDIA Jetson computer** mounted to its base, you can let the Jetson run the arm directly:

1. **Power Both Boards:**
   * Plug **12V / 5A** into the STM32 board.
   * Plug **19V** into the Jetson board.
2. **On the Jetson (via SSH, Wi-Fi, or direct monitor/keyboard):**
   ```bash
   # Clone or pull updates directly from GitHub:
   git clone https://github.com/srinivasugithub/jetarm-awards-cohost.git
   cd jetarm-awards-cohost
   pip3 install -r requirements.txt
   ```
3. **Start the show on the JetArm:**
   ```bash
   python3 run_show.py --hardware
   ```
   Now the arm moves autonomously on stage, and you trigger cues from your laptop terminal over Wi-Fi (or by plugging the wireless clicker dongle directly into the Jetson's USB port).
   ```
   Now the arm moves autonomously on stage, and you trigger cues from your laptop terminal over Wi-Fi (or by plugging the wireless clicker dongle directly into the Jetson's USB port).

---

### Live Stage 5-Point Hardware Checklist
1. **Podium Placement:** Place JetArm firmly on the stage podium or table, clear of any water glasses or loose papers within a 50cm radius.
2. **Dual Power:**
   * Plug the **12V / 5A DC adapter** into the STM32 servo expansion board.
   * Plug the **19V DC adapter** into the NVIDIA Jetson compute board.
3. **Audio Connection:** Plug a 3.5mm audio cable or HDMI output from your laptop/Jetson into the auditorium PA sound mixer.
4. **Wireless Clicker:** Plug the USB receiver dongle for your presentation clicker into the laptop/Jetson.
5. **Volume Soundcheck:** Play any test sound from your laptop to set PA volume levels with the venue audio engineer.

---

## 7. Step 5: Running Live on Stage

Once the hardware is connected, launch the live show controller:

```bash
python3 run_show.py --hardware
```

### Stage Terminal HUD Display:
```text
================================================================
  🏆  ANNUAL DEPARTMENT & FUN AWARDS 2026
  Hosts: Host & JetArm
================================================================

  Award [1/3]: The Midnight Bug Hunter
  Department: Quality Assurance & Testing
  Stage Phase: [INTRO]
  Arm Gesture: [LOOK_AUDIENCE]
  🏆 Winner: [Hidden until reveal cue]

----------------------------------------------------------------
  Controls: [SPACE / CLICKER] Next Cue  |  [R] Replay  |  [Q / ESC] Quit
----------------------------------------------------------------
```

### Presenter Stage Script Routine:

1. **Human Host:** *"Welcome everyone to our Annual Awards! Please welcome my co-host tonight, the JetArm!"*
2. **Click `[Advance]`:** JetArm turns to the crowd (`LOOK_AUDIENCE`) and delivers the intro overview:
   > *"Our opening award of the evening honors someone who catches bugs that nobody else could see, and probably dreams in stack traces."*
3. **Click `[Advance]`:** JetArm lowers and starts rhythmic tapping (`DRUMROLL_TAP`):
   > *"And the bug-hunting champion is..."*
4. **Click `[Advance]`:** JetArm raises upward and points toward the projector screen (`POINT_SCREEN`):
   > *"Sarah Jenkins!"*
5. **Click `[Advance]`:** JetArm claps its gripper rapidly in celebration (`CLAP_APPLAUSE`):
   > *"Congratulations Sarah! Please come forward to collect your trophy!"*
6. **Click `[Advance]`:** Advances to Award #2 and prepares the next intro.

---

## 8. Emergency Controls & Troubleshooting

### Emergency Stop
* If you need to immediately cut sound or freeze the arm, press **`Q`** or **`Esc`** on the laptop keyboard.
* The system will silence audio output and smoothly park the arm in its neutral upright pose.

### Replay a Line
* If someone in the audience cheered too loudly over the announcement or you want to repeat the winner:
* Press **`R`** on the keyboard to restart the current award from its intro.

### Rapid Clicker Protection
* The software includes an automatic 0.4-second debounce filter. If you accidentally double-click the remote, it will ignore the second click so lines are never skipped mid-sentence.

### Verification Health Check
Before going on stage, you can verify that all 13 internal components and kinematics routines are healthy by running:
```bash
pytest awards_cohost/tests/ -v
```
*(All 13 tests should display `PASSED` in green).*
