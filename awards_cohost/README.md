# JetArm Awards Ceremony Co-Host Guide 🏆

An embodied stage co-host application for the **Hiwonder JetArm 6-DOF Robotic Arm**. It introduces award categories, executes synchronized stage gestures (audience eye contact, suspense drumrolls, winner pointing, gripper clapping, bowing), and announces winners on cue via a wireless presentation clicker.

---

## Quick Start (Rehearse on Laptop Right Now)

You can rehearse the entire awards show on your laptop right now without having the physical arm connected:

### 1. Pre-generate Show Audio
Generate cached audio files so there is zero cloud latency on stage:
```bash
# Generate offline mock audio for fast rehearsal:
python3 awards_cohost/scripts/prepare_show_audio.py --mock

# OR generate studio-quality neural voices (requires internet connection once before the show):
python3 awards_cohost/scripts/prepare_show_audio.py --voice en-US-ChristopherNeural
```

### 2. Run Rehearsal (Dry-Run Mode)
```bash
# Automated rehearsal walkthrough:
python3 run_show.py --dry-run --auto-advance --rehearse-delay 1.0

# Interactive clicker rehearsal:
python3 run_show.py --dry-run
```

---

## How to Edit Awards, Scripts, and Winners

All awards script content lives in:
`awards_cohost/config/awards_show.yaml`

To add or change an award, open the file and edit the YAML block:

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
```

### Available Gestures:
* `LOOK_AUDIENCE`: Turns toward crowd with an open, welcoming arm posture.
* `EXPLAIN_GESTURE`: Rhythmic conversational arm gestures matching speech.
* `DRUMROLL_TAP`: Lowers near podium table, tapping rhythmically for suspense.
* `POINT_SCREEN`: Sweeps arm upward and points toward the projector screen.
* `CLAP_APPLAUSE`: Rapid gripper open/close applause with celebration bounce.
* `GENTLE_BOW`: Polite 30-degree stage bow honoring the winner.
* `IDLE_ATTENTIVE`: Default attentive posture, slightly angled toward human host.

---

## Live Stage Setup & Clicker Operation

### Physical Setup
1. Place JetArm on the podium or demonstration table.
2. Power the STM32 board with **12V / 5A** and Jetson with **19V / 2.37A**.
3. Connect the audio output (laptop or Jetson 3.5mm jack / HDMI) to the venue soundboard or PA mixer.
4. Plug your wireless USB presentation remote / clicker into the laptop or Jetson USB port.

### Live Run Command
```bash
python3 run_show.py --hardware
```

### Clicker Key Controls
* **Next / Advance Cue (`[Space]` / `[PageDown]` / Clicker Forward):**
  * **Click 1:** JetArm introduces the category and delivers the background overview.
  * **Click 2:** JetArm performs the drumroll and builds suspense.
  * **Click 3:** JetArm points at the stage/screen and announces the winner!
  * **Click 4:** JetArm claps/celebrates as the winner walks up.
  * **Click 5:** Advances to the next award category.
* **Replay Current Award (`[R]`):** Restarts the current award from intro.
* **Emergency Stop (`[Q]` / `[Esc]`):** Immediately stops audio and returns arm to safe neutral pose.

---

## Running Verification Tests
```bash
pytest awards_cohost/tests/ -v
```
