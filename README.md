# JetArm Awards Ceremony Co-Host 🏆

An embodied stage co-host application for the **Hiwonder JetArm 6-DOF Robotic Arm** (Jetson Orin Nano, ROS 2). It introduces award categories, executes synchronized stage gestures (audience eye contact, suspense drumrolls, winner pointing, gripper clapping, bowing), plays stage sound effects (drumroll, fanfare, crowd applause), speaks lines via Kokoro or espeak-ng, and announces winners on cue via a wireless USB presentation remote or keyboard.

## Voice-Only Laptop Rehearsal

Install `vosk` and `sounddevice` into the Python environment that runs the show, and unpack the English Vosk model `vosk-model-small-en-us-0.15` into `~/jetarm-voice-test`. Use the existing Piper cache or regenerate it after editing the awards YAML.

```bash
python3 run_show.py --audio-dir /tmp/jetarm-piper-rehearsal \
  --voice-model "$HOME/jetarm-voice-test/vosk-model-small-en-us-0.15"
```

Say **“next award”** at a microphone prompt to play one award. The show keeps listening after the last award without repeating announcements. Say **“report the awards category”** to hear the category names without winners, or **“stop”** to exit. The microphone listens only at the prompts; Ctrl+C stops the show at any time. No arm connection is made.

If the default microphone is unavailable, run `python3 -m sounddevice` using the same Python as the show. Pick a device that lists input channels and add `--mic-device NUMBER` to the launch command. If no input devices are listed, check that the OS detects the microphone before launching again.

On WSLg, if `sounddevice` lists no devices, add `--pulse-source default` instead of `--mic-device`. This captures the Windows default microphone through WSLg using FFmpeg with PulseAudio support.

---

## 🚀 Quick Setup on JetArm Hardware (Jetson Orin Nano)

### 1. Hardware Startup & Launch
On the Jetson terminal, launch the JetArm hardware SDK:

```bash
# Step A: Stop stock auto-start node (once per boot)
sudo systemctl stop start_app_node.service

# Step B: Start the ROS 2 JetArm hardware controller SDK (Terminal 1)
ros2 launch sdk jetarm_sdk.launch.py
```

### 2. Verify Hardware with Diagnostic Tests (Terminal 2)
```bash
# Test speaker speech
python3 run_show.py --test tts

# Test stage sound effects (drumroll, fanfare, applause, beep)
python3 run_show.py --test sfx

# Test physical arm movement (wave)
python3 run_show.py --live --test wave

# Test full stage gesture suite
python3 run_show.py --live --test gestures

# Test onboard hardware buzzer
python3 run_show.py --live --test buzzer
```

### 3. Run Live on Stage
```bash
python3 run_show.py --live
```
*(You can also use `python3 run_show.py --hardware`)*

---

## 💻 Rehearsal on Laptop (Dry-Run Mode)

You can rehearse and test the entire show on any computer without physical arm hardware:

```bash
# Interactive rehearsal with wireless clicker or spacebar:
python3 run_show.py --dry-run

# Automated rehearsal walkthrough:
python3 run_show.py --dry-run --auto-advance --rehearse-delay 1.0
```

---

## 🎮 Presentation Clicker & Keyboard Controls

The interactive runner responds immediately to single keypresses and standard USB slide clickers without pressing Enter:

| Action | Presentation Clicker | Keyboard | Description |
| :--- | :--- | :--- | :--- |
| **Next Cue** | **Forward / Right Arrow / PageDown** | **`Spacebar`** or **`Enter`** | Advances: Intro $\rightarrow$ Drumroll $\rightarrow$ Winner $\rightarrow$ Celebrate $\rightarrow$ Next |
| **Replay Award** | **Back / Left Arrow / PageUp** | **`R`** | Restarts the current award from Intro |
| **Stop / Reset** | **Blackout (B) / Blank** | **`Q`** or **`Esc`** | Emergency stop: silences audio and parks arm |
| **Manual Wave** | — | **`W`** | Triggers friendly greeting wave |
| **Manual Clap** | — | **`C`** | Triggers gripper applause |
| **Manual Drumroll**| — | **`D`** | Triggers suspense table drumroll |
| **Manual Point** | — | **`P`** | Points arm at presentation screen |
| **Manual Bow** | — | **`B`** | Executes polite stage bow |

---

## 🤖 Servo Bus & Topic Architecture

The arm connects over ROS 2 topics:
* **Servo Commands:** `/ros_robot_controller/bus_servo/set_position` (`ros_robot_controller_msgs/msg/ServosPosition`)
* **Buzzer:** `/ros_robot_controller/set_buzzer` (`ros_robot_controller_msgs/msg/BuzzerState`)
* **Service Ready:** `/ros_robot_controller/init_finish` (`std_srvs/srv/Trigger`)

### Servo Channel Mapping:
* **ID 1:** Base / Waist Pan (0 = Right, 500 = Center, 1000 = Left)
* **ID 2:** Shoulder (550 = Rest)
* **ID 3:** Elbow (225 = Rest, 500 = Raised)
* **ID 4:** Wrist Pitch (400 = Rest, 500 = Level)
* **ID 5:** Wrist Roll (500 = Level)
* **ID 10:** Gripper (300 = Open, 600 = Closed)

---

## 📝 Customizing Awards, Script & Winners

Edit `awards_cohost/config/awards_show.yaml` to configure your categories, script lines, and winners:

```yaml
show_title: "Annual Department & Fun Awards 2026"
presenter_name: "Host"
cohost_name: "JetArm"

awards:
  - id: 1
    category: "The Midnight Bug Hunter"
    department: "Quality Assurance & Testing"
    intro: "Our opening award of the evening honors someone who catches bugs that nobody else could see."
    suspense_phrase: "And the bug-hunting champion is..."
    winner: "Sarah Jenkins"
    outro: "Congratulations Sarah! Please come forward to collect your trophy!"
    intro_gesture: "LOOK_AUDIENCE"
    suspense_gesture: "DRUMROLL_TAP"
    reveal_gesture: "POINT_SCREEN"
    outro_gesture: "CLAP_APPLAUSE"
```

### Supported Gestures:
- `LOOK_AUDIENCE`: Centers waist and raises arm warmly addressing crowd.
- `EXPLAIN_GESTURE`: Conversational arm extension and wrist tilt matching speech cadence.
- `DRUMROLL_TAP`: Arm lowers close to table, tapping rhythmically for suspense.
- `POINT_SCREEN`: Sweeps arm upward and points toward stage/projector screen.
- `CLAP_APPLAUSE`: Rapid gripper clapping with celebratory arm posture.
- `GENTLE_BOW`: Polite 30-degree stage bow honoring the winner.
- `WAVE`: Friendly stage wave to audience.
- `IDLE_ATTENTIVE`: Default attentive posture facing presenter.

---

## 🔊 Audio & Sound Effects

* **Built-in Sound Effects:** Automatic pure-numpy synthesis for **drumroll** (suspense), **fanfare** (winner reveal), and **applause** (celebration outro).
* **Text-To-Speech:** Supports `kokoro` neural TTS (if installed) or `espeak-ng` (standard on Jetson Linux), plus pre-cached `.wav` files.
* **Pre-rendering audio (optional for offline zero-latency stage):**
  ```bash
  python3 awards_cohost/scripts/prepare_show_audio.py --mock
  ```

---

## 📖 Complete Documentation

For the full stage manual including soundboard cabling, USB clicker mapping, timing notes, and emergency recovery, see:
👉 **[STAGE_OPERATOR_GUIDE.md](STAGE_OPERATOR_GUIDE.md)**

---

## 🧪 Running Tests

```bash
pytest awards_cohost/tests/
```
