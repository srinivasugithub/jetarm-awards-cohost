import pytest
import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.abspath(os.path.join(current_dir, "..", ".."))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from awards_cohost.core.arm_controller import ArmController
from awards_cohost.gestures.stage_gestures import GESTURE_POSES

def test_all_stage_poses_defined():
    expected_poses = [
        "IDLE_ATTENTIVE", "LOOK_AUDIENCE", "EXPLAIN_GESTURE",
        "DRUMROLL_TAP", "POINT_SCREEN", "CLAP_APPLAUSE", "GENTLE_BOW"
    ]
    for pose in expected_poses:
        assert pose in GESTURE_POSES, f"Missing pose definition: {pose}"
        pose_data = GESTURE_POSES[pose]
        assert "servos" in pose_data
        assert "duration_ms" in pose_data
        # Verify valid servo limits (0 to 1000)
        for servo_id, pos in pose_data["servos"].items():
            assert 1 <= servo_id <= 6
            assert 0 <= pos <= 1000

def test_dry_run_arm_controller():
    arm = ArmController(dry_run=True)
    assert arm.is_connected is False
    assert arm.dry_run is True

    # Playing known gesture in dry-run should succeed without errors
    result = arm.play_gesture("LOOK_AUDIENCE")
    assert result is True
    assert arm.current_gesture == "LOOK_AUDIENCE"

def test_unknown_gesture_raises_or_warns():
    arm = ArmController(dry_run=True)
    with pytest.raises(ValueError, match="Unknown gesture"):
        arm.play_gesture("NON_EXISTENT_GESTURE")

def test_emergency_stop():
    arm = ArmController(dry_run=True)
    arm.emergency_stop()
    assert arm.current_gesture == "IDLE_ATTENTIVE"
