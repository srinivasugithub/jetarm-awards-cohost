# JetArm Awards Ceremony Co-Host 🏆

An embodied stage co-host application for the **Hiwonder JetArm 6-DOF Robotic Arm**. It introduces award categories, executes synchronized stage gestures (audience eye contact, suspense drumrolls, winner pointing, gripper clapping, bowing), and announces winners on cue via a wireless USB presentation remote or keyboard.

---

## 🚀 Quick Setup on JetArm Hardware (Jetson Nano)

Since your hardware has internet connectivity, run these commands directly in the Jetson Nano terminal:

```bash
# 1. Clone this repository
git clone https://github.com/srinivasugithub/jetarm-awards-cohost.git
cd jetarm-awards-cohost

# 2. Install dependencies
pip3 install -r requirements.txt

# 3. (Optional) Pre-cache show audio if you updated awards_show.yaml
python3 awards_cohost/scripts/prepare_show_audio.py --mock
# OR with neural voices:
# python3 awards_cohost/scripts/prepare_show_audio.py --voice en-US-ChristopherNeural

# 4. Run live on stage connected to JetArm
python3 run_show.py --hardware
```

---

## 💻 Rehearsal on Laptop (Dry-Run Mode)

You can rehearse and test the show on any computer without physical arm hardware:

```bash
# Interactive rehearsal with spacebar/clicker:
python3 run_show.py --dry-run

# Automated rehearsal walkthrough:
python3 run_show.py --dry-run --auto-advance --rehearse-delay 1.0
```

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
- `LOOK_AUDIENCE`: Turns toward crowd with an open, welcoming arm posture.
- `EXPLAIN_GESTURE`: Conversational gestures matching presenter speech.
- `DRUMROLL_TAP`: Lowers near podium table, tapping rhythmically for suspense.
- `POINT_SCREEN`: Sweeps arm upward and points toward the stage/screen.
- `CLAP_APPLAUSE`: Rapid gripper applause with celebratory bounce.
- `GENTLE_BOW`: Polite 30-degree stage bow honoring the winner.
- `IDLE_ATTENTIVE`: Default attentive posture facing presenter.

---

## 📖 Complete Documentation

For the full stage manual including soundboard cabling, USB clicker mapping, timing notes, and emergency recovery, see:
👉 **[STAGE_OPERATOR_GUIDE.md](STAGE_OPERATOR_GUIDE.md)**

---

## 🧪 Running Tests

```bash
pytest awards_cohost/tests/
```
