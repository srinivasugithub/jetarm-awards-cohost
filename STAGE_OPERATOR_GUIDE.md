# JetArm Awards Ceremony Co-Host: Stage Operator Guide 🏆

This is the all-in-one operator manual for running the **Hiwonder JetArm 6-DOF Robotic Arm** as an embodied awards co-host during live department and fun activity awards ceremonies.

---

## Table of Contents
1. [Overview: How the Show Works](#1-overview-how-the-show-works)
2. [Quick Reference: What to Click & Press](#2-quick-reference-what-to-click--press)
3. [Step 1: How to Feed Your Script & Winners](#3-step-1-how-to-feed-your-script--winners)
4. [Step 2: Pre-Generate the Audio (Offline Mode)](#4-step-2-pre-generate-the-audio-offline-mode)
5. [Step 3: Rehearse on Your Laptop (Dry-Run Mode)](#5-step-3-rehearse-on-your-laptop-dry-run-mode)
6. [Step 4: Connecting & Launching on JetArm Hardware](#6-step-4-connecting--launching-on-jetarm-hardware-jetson-orin-nano)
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

These controls apply to keyboard rehearsal and live operation. Voice-only laptop rehearsal plays one full award per **“next award”** command; press **Ctrl+C** to exit.

| Action | Presentation Clicker | Laptop Keyboard | What Happens on Stage |
| :--- | :--- | :--- | :--- |
| **Advance Cue** | **Forward / Right Arrow / PageDown** | **`Spacebar`** or **`Enter`** | Advances one cue. Test the clicker in the focused show terminal before the event. |
| **Stop Show** | Use the keyboard | **`Q`** or **`Esc`** | Requests a software stop. This is not a hardware emergency stop. |

---

## 3. Step 1: How to Feed Your Script & Winners

All script content, inside jokes, department names, and winners are stored in one readable file:
📁 **File location:** `awards_cohost/config/awards_show.yaml`

Open this file in any text editor and fill in your awards:

- Add or reorder entries under `awards:` in the order you want them announced. Give each entry a unique numeric `id` and keep the YAML indentation shown below.
- Set `cohost_intro` for the first **“introduces”** command and `cohost_intro_repeat` for later requests. Say **“introduces”** at a voice prompt, including between awards. This does not advance the awards, and **“next award”** never plays either introduction automatically. Leave `cohost_intro` blank to disable introductions, or leave `cohost_intro_repeat` blank for a one-time welcome.
- Update `category` for both the display and speech: in the Piper recordings, JetArm says “Award category: [name]”, pauses for two seconds, then reads the award's `intro`. Update `department` for the display. Edit `intro`, `suspense_phrase`, `winner`, and `outro` for the rest of the spoken lines. If you change the winner, also check whether the old name is still in `outro`.
- Save the file, stop any running rehearsal with **Ctrl+C**, and regenerate the Piper audio in Step 2. The show plays cached recordings; saving the YAML alone does not update the speech.

```yaml
show_title: "Annual Department & Fun Awards 2026"
presenter_name: "Host"
cohost_name: "JetArm"
cohost_intro: "Hello, everyone! I'm JetArm, your robotic co-host. Let's get started with our first award!"
cohost_intro_repeat: "I'm JetArm, your robotic co-host."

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

Run this from the project folder after every script edit. It uses the installed Piper Lessac model offline and generates WAV files at the slower rehearsal pace. Keep the cache outside `/tmp` so it can be reused after a WSL restart.

```bash
cd ~/AI/jetarm-awards-cohost
VOICE_DIR="$HOME/jetarm-voice-test"
python3 -m awards_cohost.scripts.prepare_show_audio \
  --piper-model "$VOICE_DIR/en_US-lessac-medium.onnx" \
  --piper-python "$VOICE_DIR/.venv/bin/python" \
  --output-dir "$VOICE_DIR/award-audio"
```

Wait for `Audio pre-generation complete!` before starting the show. This assumes the Piper virtual environment, the `.onnx` model, and its matching `.onnx.json` file are already in place. Do not use `--mock` to preview speech; it generates beeps.

Each award ID gets four WAVs. For example, ID `1` uses `award_1_intro.wav`, `award_1_suspense.wav`, `award_1_reveal.wav`, and `award_1_outro.wav`. If a clip is missing, rerun this step and use the same directory for `--audio-dir` when launching.

---

## 5. Step 3: Rehearse on Your Laptop (Dry-Run Mode)

You can rehearse right now on your computer without plugging in the robotic arm:

Speech plays through the system's default audio output. `--pulse-source default` selects the default **microphone** on WSLg; it does not change the speaker output.

### A. Voice-Only Rehearsal on WSL

The Python environment below must have `vosk` and `PyYAML` installed, and `vosk-model-small-en-us-0.15` must be unpacked inside `~/jetarm-voice-test`. The WSLg command uses FFmpeg with PulseAudio support rather than `sounddevice`. Run from the project folder:

```bash
./start_voice_show.sh
```

- When prompted, say **“next award”** once. The laptop plays the entire award, then listens again. After the last award, it stays open but will not repeat completed awards.
- Say **“report the awards category”** to hear the category names in script order without replaying the awards or revealing winners. Say **“stop”** at a prompt, or press **Ctrl+C** at any time to exit.
- To hear a winner again, say **“repeat winner of The Midnight Bug Hunter”** or **“can you please say the winner of The Midnight Bug Hunter awards category.”** Substitute any category from your YAML. This plays only the winner clip for an award already announced, without advancing the show.
- If the microphone times out, confirm the Windows **Sound → Input** meter moves. In WSL, run `timeout 8s ffmpeg -hide_banner -sources pulse`; if it lists a microphone, pass its exact name instead of `default`. If no microphone appears, use keyboard rehearsal while troubleshooting WSL audio.
- On native Linux, install `sounddevice` in the same environment and run the Python command from `start_voice_show.sh` without `--pulse-source default`. If needed, list inputs with `"$HOME/jetarm-voice-test/.venv/bin/python" -m sounddevice` and select one with `--mic-device NUMBER`.
- Voice-only rehearsal does not connect to the arm. Do not add `--live` or `--hardware`.

### B. Keyboard Rehearsal (No Microphone Required)

```bash
python3 run_show.py --dry-run --audio-dir "$HOME/jetarm-voice-test/award-audio"
```

Press **Space** or **Enter** to advance one cue at a time. Press **Q** to quit.

---

## 6. Step 4: Connecting & Launching on JetArm Hardware (Jetson Orin Nano)

### Important: `--dry-run` vs. `--live` / `--hardware`
* **`--dry-run` (Rehearsal Only):** The physical arm **will NOT move**. It displays gestures on screen and plays audio so you can practice timing safely without hardware plugged in.
* **`--live` or `--hardware` (Live Movement):** Connects to the JetArm ROS 2 node and transmits real movement commands to the 6-DOF bus servos.

---

### Hardware Connection & Launch Sequence

On Hiwonder JetArm running the official ROS 2 image:

```bash
# Step 1: Stop the stock auto-start demo service (once per boot)
sudo systemctl stop start_app_node.service

# Step 2: In Terminal 1, launch the official JetArm hardware controller SDK
ros2 launch sdk jetarm_sdk.launch.py

# Step 3: In Terminal 2, navigate to jetarm-awards-cohost and run diagnostic checks:
python3 run_show.py --test tts        # Test speaker voice output
python3 run_show.py --test sfx        # Test drumroll, fanfare, applause, beep SFX
python3 run_show.py --live --test wave       # Test physical arm wave
python3 run_show.py --live --test gestures   # Test all stage gestures
python3 run_show.py --live --test buzzer     # Test onboard hardware buzzer

```

---

### ROS 2 Topic & Servo Mapping Reference
* **Servo Topic:** `/ros_robot_controller/bus_servo/set_position` (`ros_robot_controller_msgs/msg/ServosPosition`)
* **Buzzer Topic:** `/ros_robot_controller/set_buzzer` (`ros_robot_controller_msgs/msg/BuzzerState`)
* **Service Ready:** `/ros_robot_controller/init_finish` (`std_srvs/srv/Trigger`)

**Servo IDs:**
* **ID 1:** Base / Waist Pan (0 = Right, 500 = Center, 1000 = Left)
* **ID 2:** Shoulder (550 = Rest)
* **ID 3:** Elbow (225 = Rest, 500 = Raised)
* **ID 4:** Wrist Pitch (400 = Rest, 500 = Level)
* **ID 5:** Wrist Roll (500 = Level)
* **ID 10:** Gripper (300 = Open, 600 = Closed)

---

### Live Stage 5-Point Hardware Checklist
1. **Podium Placement:** Use a stable surface and keep people and loose objects outside the arm’s full movement area.
2. **Power:** Use only the adapters specified for your hardware, and verify the connector and power ratings against the device labels before connecting them.
3. **Audio Connection:** Plug USB speaker, 3.5mm audio cable, or HDMI output from your Jetson/laptop into the auditorium PA sound mixer.
4. **Wireless Clicker:** Plug the USB receiver dongle for your presentation clicker into the Jetson or laptop USB port.
5. **Volume Soundcheck:** Run `python3 run_show.py --test sfx` to verify drumroll and applause sound levels with the venue audio engineer.

---

## 7. Step 5: Running Live on Stage

Copy the updated YAML and the matching Piper WAVs to the Jetson before the soundcheck. The paths below assume the YAML is in the project's default config location and the WAVs are in `~/jetarm-voice-test/award-audio` on the **Jetson**. If you copied them elsewhere, supply that location with `--config` or `--audio-dir` as appropriate.

```bash
python3 run_show.py --live --audio-dir "$HOME/jetarm-voice-test/award-audio"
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

### Stop the Show
* Press **`Q`** or **`Esc`** in the focused keyboard/clicker terminal to request a software stop. In voice-only rehearsal, use **Ctrl+C**.
* Stopping the live show can command a park movement; it does not guarantee the arm freezes in place. Keep clear and follow the venue's hardware stop procedure if movement is unsafe.

### Repeat a Winner Announcement
* Have the presenter repeat the name aloud. The current `R` shortcut restarts from the first award, not the current line; avoid it during the live show.

### Rapid Clicker Protection
* The keyboard/clicker loop filters very rapid repeats (0.35 seconds). This is not an audio lock: wait until the current line finishes before advancing.

### Verification Health Check
Run the project's automated checks from the project folder:
```bash
python3 -m pytest awards_cohost/tests/ -v
```
Passing tests do not replace a microphone, PA, clicker, and hardware soundcheck.
