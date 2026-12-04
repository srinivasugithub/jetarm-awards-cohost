from __future__ import annotations
import os
import sys
import time
import glob
import logging
from typing import Optional
from awards_cohost.gestures.stage_gestures import GESTURE_POSES

logger = logging.getLogger("ArmController")

class ArmController:
    """
    Bridge controller for Hiwonder JetArm stage gestures.
    Supports physical execution via Hiwonder serial driver or ROS2,
    with built-in dry-run simulation mode for rehearsal.
    """

    def __init__(self, dry_run: bool = False, serial_port: Optional[str] = None):
        self.dry_run = dry_run
        self.serial_port = serial_port
        self.is_connected = False
        self.board = None
        self.current_gesture: str = "IDLE_ATTENTIVE"
        self.servo_positions: dict[int, int] = {1: 500, 2: 500, 3: 500, 4: 500, 5: 500, 6: 500}

        if not self.dry_run:
            self._init_hardware()

    def _init_hardware(self) -> None:
        """Attempts to initialize physical serial bus connection to STM32 board."""
        try:
            import glob
            available_ports = glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyTHS*")
            target_port = self.serial_port or (available_ports[0] if available_ports else None)
            
            if target_port:
                logger.info(f"Connecting to JetArm hardware on port: {target_port}")
                # Search candidate paths for Hiwonder ROS Robot Controller SDK
                candidate_paths = [
                    os.environ.get("JETARM_DRIVER_PATH"),
                    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src", "driver", "ros_robot_controller")),
                    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src", "driver", "ros_robot_controller")),
                    os.path.expanduser("~/JetArm/src/driver/ros_robot_controller"),
                    "/home/hiwonder/JetArm/src/driver/ros_robot_controller",
                ]
                for p in candidate_paths:
                    if p and os.path.exists(p) and p not in sys.path:
                        sys.path.insert(0, p)
                
                from ros_robot_controller.ros_robot_controller_sdk import Board
                self.board = Board(port=target_port)
                self.board.enable_reception()
                self.is_connected = True
                logger.info("Successfully connected to JetArm STM32 servo bus.")
            else:
                logger.warning("No physical JetArm serial ports found (/dev/ttyUSB*). Defaulting to dry-run mode.")
                self.dry_run = True
                self.is_connected = False
        except Exception as e:
            logger.warning(f"Hardware init failed ({e}). Running in dry-run mode.")
            self.dry_run = True
            self.is_connected = False

    def play_gesture(self, gesture_name: str) -> bool:
        """
        Executes a named choreography pose from GESTURE_POSES.
        
        Args:
            gesture_name: Name of the stage pose (e.g. 'LOOK_AUDIENCE').
            
        Returns:
            True if gesture was dispatched successfully.
            
        Raises:
            ValueError: If gesture_name is not registered.
        """
        if gesture_name not in GESTURE_POSES:
            raise ValueError(f"Unknown gesture '{gesture_name}'. Available: {list(GESTURE_POSES.keys())}")

        pose = GESTURE_POSES[gesture_name]
        servos = pose["servos"]
        duration = pose["duration_ms"]

        logger.info(f"Executing gesture [{gesture_name}] ({duration}ms): {pose['description']}")

        # Update internal state tracking
        self.current_gesture = gesture_name
        self.servo_positions.update(servos)

        if not self.dry_run and self.is_connected:
            self._send_hardware_packet(servos, duration)
            
        return True

    def _send_hardware_packet(self, servos: dict[int, int], duration_ms: int) -> None:
        """Dispatches servo position commands to hardware bus."""
        positions = []
        for servo_id, position in servos.items():
            safe_pos = max(0, min(1000, position))
            positions.append((servo_id, safe_pos))
            logger.debug(f"Hardware Servo ID {servo_id} -> {safe_pos} ({duration_ms}ms)")

        if self.board is not None:
            try:
                # duration in seconds for Hiwonder SDK
                self.board.bus_servo_set_position(duration_ms / 1000.0, tuple(positions))
            except Exception as e:
                logger.error(f"Failed to transmit servo packet: {e}")

    def emergency_stop(self) -> None:
        """Instantly parks the arm in safe neutral posture."""
        logger.warning("EMERGENCY STOP TRIGGERED: Parking JetArm in neutral pose.")
        self.play_gesture("IDLE_ATTENTIVE")
