"""
Stage gesture choreography and calibrated servo target poses for Hiwonder JetArm.

Hardware: Hiwonder JetArm 6-DOF Robotic Arm (Jetson Orin Nano / ROS2 image).

Servos (0-1000 units, 500 = center, ~0.24 deg per unit):
- ID 1: Waist / Pan (0 = Right, 500 = Center, 1000 = Left)
- ID 2: Shoulder (Lower/Raise primary link, 550 = Rest)
- ID 3: Elbow (225 = Rest, 500 = Raised)
- ID 4: Wrist Pitch (400 = Rest, 500 = Level)
- ID 5: Wrist Roll (500 = Level)
- ID 10: Gripper (300 = Open, 600 = Closed)
"""
from __future__ import annotations

# Servo ID Constants
SERVO_BASE = 1
SERVO_SHOULDER = 2
SERVO_ELBOW = 3
SERVO_WRIST_PITCH = 4
SERVO_WRIST_ROLL = 5
SERVO_GRIPPER = 10

ALL_SERVO_IDS = (SERVO_BASE, SERVO_SHOULDER, SERVO_ELBOW, SERVO_WRIST_PITCH, SERVO_WRIST_ROLL, SERVO_GRIPPER)

# Base calibrated poses verified on JetArm hardware
REST_POSE: dict[int, int] = {1: 500, 2: 550, 3: 225, 4: 400, 5: 500, 10: 600}
OFF_POSE: dict[int, int] = {1: 500, 2: 550, 3: 100, 4: 100, 5: 500, 10: 600}
RAISED_POSE: dict[int, int] = {1: 125, 2: 500, 3: 500, 4: 500, 5: 100, 10: 300}
WAVE_LEFT: dict[int, int] = {1: 125, 2: 500, 3: 500, 4: 400, 5: 100, 10: 300}
WAVE_RIGHT: dict[int, int] = {1: 125, 2: 500, 3: 500, 4: 600, 5: 100, 10: 300}

def clamp_servo(value: int | float) -> int:
    """Clamps servo target to safe hardware limits (0 to 1000)."""
    return max(0, min(1000, int(round(value))))

def pose_shift(base_pose: dict[int, int], shifts: dict[int, int]) -> dict[int, int]:
    """Returns a copy of base_pose with servo offsets applied, clamped to safe limits."""
    pose = dict(base_pose)
    for servo_id, delta in shifts.items():
        pose[servo_id] = clamp_servo(pose.get(servo_id, 500) + delta)
    return pose

GESTURE_POSES: dict[str, dict] = {
    # Idle state: upright, slight angle towards the presenter
    "IDLE_ATTENTIVE": {
        "description": "Upright relaxed posture, attentive toward presenter",
        "servos": dict(REST_POSE),
        "duration_ms": 1200,
    },
    # Turn and address the audience directly
    "LOOK_AUDIENCE": {
        "description": "Waist centered, arm raised confidently facing audience",
        "servos": {1: 500, 2: 550, 3: 350, 4: 450, 5: 500, 10: 450},
        "duration_ms": 1200,
    },
    # Animated speaking gesture with conversational posture
    "EXPLAIN_GESTURE": {
        "description": "Gentle rhythmic arm extension illustrating speech",
        "servos": {1: 470, 2: 580, 3: 300, 4: 480, 5: 520, 10: 350},
        "duration_ms": 1400,
    },
    # Build suspense with rhythmic drumroll posture
    "DRUMROLL_TAP": {
        "description": "Arm lowers close to podium table ready for suspense tapping",
        "servos": {1: 500, 2: 520, 3: 220, 4: 300, 5: 500, 10: 550},
        "duration_ms": 1200,
    },
    # Grand reveal pointing upward at the projector screen
    "POINT_SCREEN": {
        "description": "Arm elevates high and points toward projector screen",
        "servos": {1: 250, 2: 650, 3: 450, 4: 550, 5: 300, 10: 300},
        "duration_ms": 1500,
    },
    # Gripper clapping celebration
    "CLAP_APPLAUSE": {
        "description": "Gripper rapid clapping with arm joyfully centered",
        "servos": {1: 500, 2: 550, 3: 300, 4: 450, 5: 500, 10: 300},
        "duration_ms": 1000,
    },
    # Dignified stage bow to honor the winner
    "GENTLE_BOW": {
        "description": "Shoulder bows forward politely honoring the winner",
        "servos": {1: 500, 2: 420, 3: 350, 4: 350, 5: 500, 10: 550},
        "duration_ms": 1200,
    },
    # Friendly stage wave
    "WAVE": {
        "description": "Arm raised, waving left and right to audience",
        "servos": dict(RAISED_POSE),
        "duration_ms": 1200,
    },
}
