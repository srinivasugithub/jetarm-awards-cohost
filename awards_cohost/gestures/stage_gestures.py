"""
Stage gesture choreography and servo target poses for Hiwonder JetArm.

Servos:
- ID 1: Waist (0 = Right, 500 = Center, 1000 = Left)
- ID 2: Shoulder (Lower/Raise primary link)
- ID 3: Elbow
- ID 4: Wrist Pitch
- ID 5: Wrist Roll
- ID 6: Gripper (200 = open, 550 = closed)
"""

GESTURE_POSES = {
    # Idle state: upright, slight angle towards the presenter
    "IDLE_ATTENTIVE": {
        "description": "Upright relaxed posture, tilted slightly toward presenter",
        "servos": {1: 520, 2: 500, 3: 500, 4: 500, 5: 500, 6: 450},
        "duration_ms": 1200,
    },
    # Turn and address the audience directly
    "LOOK_AUDIENCE": {
        "description": "Waist centered, arm raised confidently facing audience",
        "servos": {1: 500, 2: 560, 3: 420, 4: 520, 5: 500, 6: 350},
        "duration_ms": 1500,
    },
    # Animated speaking gesture with open posture
    "EXPLAIN_GESTURE": {
        "description": "Gentle rhythmic arm extension illustrating an idea",
        "servos": {1: 480, 2: 600, 3: 380, 4: 550, 5: 550, 6: 280},
        "duration_ms": 1400,
    },
    # Build suspense with rhythmic drumroll / table tap
    "DRUMROLL_TAP": {
        "description": "Arm lowers close to podium, gripper clicks rhythmically",
        "servos": {1: 500, 2: 420, 3: 650, 4: 400, 5: 500, 6: 550},
        "duration_ms": 1200,
    },
    # Grand reveal pointing upward at the projector screen
    "POINT_SCREEN": {
        "description": "Arm elevates high and points toward the projector screen",
        "servos": {1: 650, 2: 720, 3: 280, 4: 650, 5: 500, 6: 200},
        "duration_ms": 1600,
    },
    # Gripper clapping celebration
    "CLAP_APPLAUSE": {
        "description": "Gripper rapid clapping with arm joyfully centered",
        "servos": {1: 500, 2: 550, 3: 450, 4: 500, 5: 500, 6: 250},
        "duration_ms": 1000,
    },
    # Dignified stage bow to honor the winner
    "GENTLE_BOW": {
        "description": "Shoulder bows forward 30 degrees politely",
        "servos": {1: 500, 2: 380, 3: 600, 4: 450, 5: 500, 6: 450},
        "duration_ms": 1500,
    },
}
