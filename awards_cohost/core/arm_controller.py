from __future__ import annotations
import logging
import shutil
import subprocess
import threading
import time
from typing import Optional

from awards_cohost.gestures.stage_gestures import (
    ALL_SERVO_IDS,
    GESTURE_POSES,
    OFF_POSE,
    RAISED_POSE,
    REST_POSE,
    WAVE_LEFT,
    WAVE_RIGHT,
    clamp_servo,
    pose_shift,
)

logger = logging.getLogger("ArmController")

SERVO_TOPIC = "/ros_robot_controller/bus_servo/set_position"
BUZZER_TOPIC = "/ros_robot_controller/set_buzzer"
CLI_MIN_DURATION = 1.2
BUZZER_FREQ = 1500

try:
    from ros_robot_controller.ros_robot_controller_sdk import Board
except ImportError:
    Board = None


class ArmController:
    """
    Controller for Hiwonder JetArm stage gestures.
    Publishes servo positions and buzzer state over ROS 2 topics:
      - /ros_robot_controller/bus_servo/set_position (ServosPosition)
      - /ros_robot_controller/set_buzzer (BuzzerState)

    Supports execution backends:
      - "rclpy": Direct ROS 2 node publisher (fast, zero CLI latency, default for live).
      - "board": Direct Hiwonder Board Python SDK over serial bus (/dev/ttyUSB0).
      - "cli": Subprocess fallback using `ros2 topic pub` when rclpy is unavailable.
      - Dry-run simulation mode for rehearsal without physical hardware.
    """

    def __init__(
        self,
        dry_run: bool = True,
        backend: str = "rclpy",
        serial_port: Optional[str] = None,  # retained for backward compatibility
    ):
        self.dry_run = dry_run
        self.backend = backend
        self.is_connected = False
        self.node = None
        self._rclpy = None
        self.pub = None
        self.buzzer_pub = None
        self.board = None
        self._ServoPosition = None
        self._ServosPosition = None
        self._BuzzerState = None
        self.current_gesture: str = "IDLE_ATTENTIVE"
        self.servo_positions: dict[int, int] = dict(REST_POSE)
        self._abort = threading.Event()
        self._move_lock = threading.Lock()

        if not self.dry_run:
            self._init_hardware()

    def _init_hardware(self) -> None:
        """Initializes ROS 2 or Board connection to JetArm robot controller."""
        if self.backend == "board":
            if Board is not None:
                try:
                    self.board = Board()
                    self.is_connected = True
                    logger.info("JetArm hardware connected directly via Board SDK.")
                    return
                except Exception as e:
                    logger.warning(f"Board SDK connection failed: {e}")
            else:
                logger.warning("Board SDK not available on this machine.")
            self.dry_run = True
            self.is_connected = False
            return

        if self.backend == "cli":
            if not shutil.which("ros2"):
                logger.warning("'ros2' command not found. Defaulting to dry-run mode.")
                self.dry_run = True
                self.is_connected = False
                return
            self.is_connected = True
            logger.info("JetArm hardware connected via CLI backend ('ros2 topic pub').")
            return

        # Attempt rclpy backend
        try:
            import rclpy
            from ros_robot_controller_msgs.msg import ServoPosition, ServosPosition
            from std_srvs.srv import Trigger
            try:
                from ros_robot_controller_msgs.msg import BuzzerState
            except ImportError:
                BuzzerState = None

            self._rclpy = rclpy
            self._ServoPosition = ServoPosition
            self._ServosPosition = ServosPosition
            self._BuzzerState = BuzzerState

            if not rclpy.ok():
                rclpy.init()

            self.node = rclpy.create_node("jetarm_awards_cohost")
            self.pub = self.node.create_publisher(ServosPosition, SERVO_TOPIC, 1)
            if BuzzerState is not None:
                self.buzzer_pub = self.node.create_publisher(BuzzerState, BUZZER_TOPIC, 1)

            client = self.node.create_client(Trigger, "/ros_robot_controller/init_finish")
            if not client.wait_for_service(timeout_sec=2.0):
                logger.warning(
                    "Servo controller service not found. Is 'ros2 launch sdk jetarm_sdk.launch.py' running?"
                )
                if Board is not None:
                    try:
                        self.board = Board()
                        logger.info("Initialized Board SDK as direct hardware fallback.")
                    except Exception as be:
                        logger.warning(f"Board SDK fallback connection failed: {be}")
            else:
                logger.info("JetArm servo controller service verified.")

            self.is_connected = True
            logger.info("Successfully connected to JetArm via ROS 2 rclpy node.")

        except Exception as e:
            logger.warning(f"rclpy initialization failed ({e}). Checking for Board SDK fallback...")
            if Board is not None:
                try:
                    self.board = Board()
                    self.backend = "board"
                    self.is_connected = True
                    logger.info("Connected to JetArm hardware via Board SDK.")
                    return
                except Exception as be:
                    logger.warning(f"Board SDK fallback failed: {be}")
            if shutil.which("ros2"):
                self.backend = "cli"
                self.is_connected = True
                logger.info("Fell back to 'ros2' CLI backend.")
            else:
                logger.warning("No ROS 2 or Board toolchain available. Defaulting to dry-run mode.")
                self.dry_run = True
                self.is_connected = False

    def move(self, pose: dict[int, int], duration_sec: float) -> None:
        """
        Sends {servo_id: position} to hardware and blocks until the move completes.
        Safe clamping to 0-1000 is applied to all servo values.
        """
        if self._abort.is_set():
            return

        clamped_pose = {sid: clamp_servo(pos) for sid, pos in pose.items()}
        self.servo_positions.update(clamped_pose)

        if self.dry_run or not self.is_connected:
            logger.debug(f"[dry run] move {clamped_pose} over {duration_sec:.2f}s")
            time.sleep(duration_sec)
            return

        t0 = time.monotonic()
        if self.backend == "board" or (self.board is not None and not self.pub):
            positions = [[i, int(p)] for i, p in clamped_pose.items()]
            self.board.bus_servo_set_position(duration_sec, positions)
        elif self.backend == "cli":
            d = max(float(duration_sec), CLI_MIN_DURATION)
            items = ", ".join(f"{{id: {i}, position: {int(p)}}}" for i, p in clamped_pose.items())
            yaml_payload = f"{{duration: {d}, position: [{items}]}}"
            logger.debug(f"ros2 topic pub {yaml_payload}")
            subprocess.run(
                [
                    "ros2", "topic", "pub", "-t", "3", "-r", "20",
                    SERVO_TOPIC, "ros_robot_controller_msgs/msg/ServosPosition", yaml_payload,
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=10,
                check=False,
            )
        else:
            if self.board is not None:
                try:
                    positions = [[i, int(p)] for i, p in clamped_pose.items()]
                    self.board.bus_servo_set_position(duration_sec, positions)
                except Exception as e:
                    logger.debug(f"Board move error: {e}")
            if self.pub:
                try:
                    msg = self._ServosPosition()
                    msg.duration = float(duration_sec)
                    msg.position = [self._ServoPosition(id=i, position=int(p)) for i, p in clamped_pose.items()]
                    self.pub.publish(msg)
                except Exception as e:
                    logger.error(f"Failed to publish servo positions: {e}")

        elapsed = time.monotonic() - t0
        remaining = duration_sec - elapsed
        if remaining > 0:
            time.sleep(remaining)

    def send(self, pose: dict[int, int], duration_sec: float) -> None:
        """Publishes a move non-blocking."""
        if self.dry_run or not self.is_connected:
            logger.debug(f"[dry run] send {pose} over {duration_sec:.2f}s")
            return
        if self.backend == "board" or (self.board is not None and not self.pub):
            positions = [[i, int(clamp_servo(p))] for i, p in pose.items()]
            self.board.bus_servo_set_position(duration_sec, positions)
            return
        if self.backend == "rclpy" and self.pub:
            if self.board is not None:
                try:
                    positions = [[i, int(clamp_servo(p))] for i, p in pose.items()]
                    self.board.bus_servo_set_position(duration_sec, positions)
                except Exception:
                    pass
            msg = self._ServosPosition()
            msg.duration = float(duration_sec)
            msg.position = [self._ServoPosition(id=i, position=clamp_servo(p)) for i, p in pose.items()]
            self.pub.publish(msg)
        else:
            threading.Thread(target=self.move, args=(pose, duration_sec), daemon=True).start()

    def beep(self, freq: int = BUZZER_FREQ, on_time: float = 0.15, off_time: float = 0.1, repeat: int = 1) -> Optional[float]:
        """
        Triggers the arm's onboard hardware buzzer.
        Returns timestamp when published, or None if buzzer is unavailable.
        """
        if self.dry_run or not self.is_connected:
            logger.debug(f"[buzzer] beep freq={freq}Hz repeat={repeat}")
            return None
        t0 = time.monotonic()
        beeped = False
        if self.board is not None:
            try:
                self.board.set_buzzer(freq, on_time, off_time, repeat)
                beeped = True
            except Exception as e:
                logger.debug(f"Board buzzer error: {e}")
        if self.buzzer_pub is not None:
            try:
                msg = self._BuzzerState()
                msg.freq = int(freq)
                msg.on_time = float(on_time)
                msg.off_time = float(off_time)
                msg.repeat = int(repeat)
                self.buzzer_pub.publish(msg)
                beeped = True
            except Exception as e:
                logger.warning(f"Buzzer trigger failed: {e}")
        return t0 if beeped else None

    # ----------------- Stage Gesture Choreographies -----------------

    def go_rest(self, duration: float = 1.2) -> None:
        """Returns smoothly to standard attentive rest posture."""
        logger.info("Arm: Moving to REST_POSE")
        self.move(REST_POSE, duration)

    def go_off(self, duration: float = 1.2) -> None:
        """Folds down safely into park/off posture."""
        logger.info("Arm: Moving to OFF_POSE")
        self.move(OFF_POSE, duration)

    def wave(self, cycles: int = 3) -> None:
        """Friendly greeting wave to the audience."""
        logger.info("Arm: Executing WAVE choreography")
        self.move(RAISED_POSE, 1.2)
        for _ in range(cycles):
            if self._abort.is_set():
                break
            self.move(WAVE_LEFT, 0.45)
            self.move(WAVE_RIGHT, 0.45)
        self.move(RAISED_POSE, 0.45)
        self.move(REST_POSE, 1.2)

    def clap(self, cycles: int = 4) -> None:
        """Celebratory gripper applause with lively arm posture."""
        logger.info("Arm: Executing CLAP_APPLAUSE choreography")
        clap_base = {1: 500, 2: 550, 3: 300, 4: 450, 5: 500}
        self.move({**clap_base, 10: 300}, 0.8)
        for _ in range(cycles):
            if self._abort.is_set():
                break
            self.move({**clap_base, 10: 600}, 0.22)
            self.move({**clap_base, 10: 250}, 0.22)
        self.move(REST_POSE, 0.8)

    def drumroll_tap(self, cycles: int = 4) -> None:
        """Suspense drumroll tapping near the podium table."""
        logger.info("Arm: Executing DRUMROLL_TAP choreography")
        tap_down = {1: 500, 2: 520, 3: 220, 4: 280, 5: 500, 10: 600}
        tap_up = {1: 500, 2: 520, 3: 220, 4: 340, 5: 500, 10: 350}
        self.move(tap_down, 0.8)
        self.beep(freq=1200, on_time=0.1, off_time=0.08, repeat=cycles)
        for _ in range(cycles):
            if self._abort.is_set():
                break
            self.move(tap_up, 0.2)
            self.move(tap_down, 0.2)
        self.move(REST_POSE, 0.8)

    def point_screen(self, hold_sec: float = 1.0) -> None:
        """Sweeps arm upward and points grandly toward stage/screen."""
        logger.info("Arm: Executing POINT_SCREEN choreography")
        point_pose = {1: 250, 2: 650, 3: 450, 4: 550, 5: 300, 10: 300}
        self.move(point_pose, 1.2)
        if hold_sec > 0:
            time.sleep(hold_sec)
        self.move(REST_POSE, 1.0)

    def look_audience(self) -> None:
        """Turns waist and raises arm warmly addressing the audience."""
        logger.info("Arm: Executing LOOK_AUDIENCE pose")
        pose = {1: 500, 2: 550, 3: 350, 4: 450, 5: 500, 10: 450}
        self.move(pose, 1.2)

    def explain_gesture(self) -> None:
        """Gentle conversational arm extension illustrating ideas."""
        logger.info("Arm: Executing EXPLAIN_GESTURE choreography")
        pose1 = {1: 470, 2: 580, 3: 300, 4: 480, 5: 520, 10: 350}
        pose2 = {1: 530, 2: 560, 3: 320, 4: 440, 5: 480, 10: 450}
        self.move(pose1, 0.8)
        self.move(pose2, 0.8)
        self.move(REST_POSE, 0.8)

    def gentle_bow(self) -> None:
        """Polite 30-degree stage bow honoring the winner."""
        logger.info("Arm: Executing GENTLE_BOW choreography")
        bow_pose = {1: 500, 2: 420, 3: 350, 4: 350, 5: 500, 10: 550}
        self.move(bow_pose, 1.0)
        time.sleep(0.5)
        self.move(REST_POSE, 1.0)

    def nod(self, times: int = 2) -> None:
        """Wrist nod indicating affirmative agreement."""
        logger.info("Arm: Nodding")
        up = pose_shift(REST_POSE, {4: 70})
        down = pose_shift(REST_POSE, {4: -70})
        for _ in range(times):
            self.move(up, 0.3)
            self.move(down, 0.3)
        self.move(REST_POSE, 0.4)

    def shake(self, times: int = 2) -> None:
        """Waist turn indicating playful disagreement."""
        logger.info("Arm: Shaking head")
        left = pose_shift(REST_POSE, {1: -80})
        right = pose_shift(REST_POSE, {1: 80})
        for _ in range(times):
            self.move(left, 0.35)
            self.move(right, 0.35)
        self.move(REST_POSE, 0.4)

    def play_gesture(self, gesture_name: str, animated: bool = True) -> bool:
        """
        Executes a named choreography pose or dynamic motion sequence.

        Args:
            gesture_name: Registered gesture key (e.g. 'CLAP_APPLAUSE', 'POINT_SCREEN').
            animated: If True, executes animated routine. If False, sends single target pose.

        Returns:
            True if gesture completed successfully.
        """
        if gesture_name not in GESTURE_POSES:
            raise ValueError(f"Unknown gesture '{gesture_name}'. Available: {list(GESTURE_POSES.keys())}")

        self.current_gesture = gesture_name
        self._abort.clear()

        with self._move_lock:
            if animated:
                if gesture_name == "CLAP_APPLAUSE":
                    self.clap()
                elif gesture_name == "DRUMROLL_TAP":
                    self.drumroll_tap()
                elif gesture_name == "POINT_SCREEN":
                    self.point_screen()
                elif gesture_name == "LOOK_AUDIENCE":
                    self.look_audience()
                elif gesture_name == "EXPLAIN_GESTURE":
                    self.explain_gesture()
                elif gesture_name == "GENTLE_BOW":
                    self.gentle_bow()
                elif gesture_name == "WAVE":
                    self.wave()
                elif gesture_name == "IDLE_ATTENTIVE":
                    self.go_rest()
                else:
                    pose = GESTURE_POSES[gesture_name]["servos"]
                    dur = GESTURE_POSES[gesture_name]["duration_ms"] / 1000.0
                    self.move(pose, dur)
            else:
                pose = GESTURE_POSES[gesture_name]["servos"]
                dur = GESTURE_POSES[gesture_name]["duration_ms"] / 1000.0
                self.move(pose, dur)

        return True

    def emergency_stop(self) -> None:
        """Halts active movement and returns arm to safe rest posture."""
        logger.warning("EMERGENCY STOP TRIGGERED: Halting move and parking arm.")
        self._abort.set()
        self.current_gesture = "IDLE_ATTENTIVE"
        try:
            self.move(REST_POSE, 0.8)
        except Exception:
            pass

    def close(self) -> None:
        """Releases ROS resources safely on exit."""
        node, self.node = self.node, None
        if not node:
            return
        try:
            if self.pub:
                node.destroy_publisher(self.pub)
        except Exception:
            pass
        try:
            if self.buzzer_pub:
                node.destroy_publisher(self.buzzer_pub)
        except Exception:
            pass
        try:
            node.destroy_node()
        except Exception:
            pass
        try:
            if self._rclpy and self._rclpy.ok():
                self._rclpy.shutdown()
        except Exception:
            pass
