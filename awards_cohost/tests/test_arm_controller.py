import pytest
import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.abspath(os.path.join(current_dir, "..", ".."))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from awards_cohost.core.arm_controller import ArmController
from awards_cohost.gestures.stage_gestures import (
    ALL_SERVO_IDS,
    GESTURE_POSES,
    REST_POSE,
    clamp_servo,
    pose_shift,
)

def test_all_stage_poses_defined():
    expected_poses = [
        "IDLE_ATTENTIVE", "LOOK_AUDIENCE", "EXPLAIN_GESTURE",
        "DRUMROLL_TAP", "POINT_SCREEN", "CLAP_APPLAUSE", "GENTLE_BOW", "WAVE"
    ]
    for pose in expected_poses:
        assert pose in GESTURE_POSES, f"Missing pose definition: {pose}"
        pose_data = GESTURE_POSES[pose]
        assert "servos" in pose_data
        assert "duration_ms" in pose_data
        # Verify valid servo limits (0 to 1000) and proper JetArm bus IDs (1, 2, 3, 4, 5, 10)
        for servo_id, pos in pose_data["servos"].items():
            assert servo_id in ALL_SERVO_IDS, f"Invalid JetArm servo ID {servo_id}"
            assert 0 <= pos <= 1000

def test_dry_run_arm_controller():
    arm = ArmController(dry_run=True)
    assert arm.is_connected is False
    assert arm.dry_run is True

    # Playing known gesture in dry-run should succeed without errors
    result = arm.play_gesture("LOOK_AUDIENCE", animated=False)
    assert result is True
    assert arm.current_gesture == "LOOK_AUDIENCE"

def test_animated_gestures_execution():
    arm = ArmController(dry_run=True)
    for gesture in ("CLAP_APPLAUSE", "DRUMROLL_TAP", "POINT_SCREEN", "GENTLE_BOW", "WAVE", "IDLE_ATTENTIVE"):
        result = arm.play_gesture(gesture, animated=True)
        assert result is True
        assert arm.current_gesture == gesture

def test_unknown_gesture_raises():
    arm = ArmController(dry_run=True)
    with pytest.raises(ValueError, match="Unknown gesture"):
        arm.play_gesture("NON_EXISTENT_GESTURE")

def test_emergency_stop():
    arm = ArmController(dry_run=True)
    arm.emergency_stop()
    assert arm.current_gesture == "IDLE_ATTENTIVE"

def test_clamp_and_pose_shift():
    assert clamp_servo(-50) == 0
    assert clamp_servo(1200) == 1000
    assert clamp_servo(500.4) == 500

    shifted = pose_shift(REST_POSE, {1: 50, 4: -100})
    assert shifted[1] == REST_POSE[1] + 50
    assert shifted[4] == REST_POSE[4] - 100
    assert shifted[10] == REST_POSE[10]

def test_beep_dry_run():
    arm = ArmController(dry_run=True)
    # In dry run without ROS2 buzzer pub, returns None safely without raising
    assert arm.beep(freq=1500) is None
