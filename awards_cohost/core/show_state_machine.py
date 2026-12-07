from __future__ import annotations
import logging
import os
import threading
import time
from enum import Enum, auto
from typing import Optional

from awards_cohost.core.arm_controller import ArmController
from awards_cohost.core.audio_player import AudioPlayer
from awards_cohost.core.manifest_parser import AwardItem, AwardsShowManifest

logger = logging.getLogger("ShowStateMachine")


class ShowPhase(Enum):
    IDLE = auto()
    INTRO = auto()
    SUSPENSE = auto()
    REVEAL = auto()
    OUTRO = auto()
    FINISHED = auto()


class ShowStateMachine:
    """
    Manages the stage awards ceremony workflow, synchronizing
    gesture choreography, audio speech playback, and presenter cues.
    """

    def __init__(
        self,
        manifest: AwardsShowManifest,
        arm: ArmController,
        audio: AudioPlayer,
        audio_cache_dir: str = "audio_cache",
        concurrent_motion: bool = True,
        debounce_sec: float = 0.0,
    ):
        self.manifest = manifest
        self.arm = arm
        self.audio = audio
        self.audio_cache_dir = os.path.abspath(audio_cache_dir)
        self.concurrent_motion = concurrent_motion
        self.debounce_sec = debounce_sec

        self.current_award_index: int = 0
        self.current_phase: ShowPhase = ShowPhase.IDLE
        self._last_trigger_time: float = 0.0
        self._action_threads: list[threading.Thread] = []
        self._abort = threading.Event()

    @property
    def current_award(self) -> Optional[AwardItem]:
        if 0 <= self.current_award_index < len(self.manifest.awards):
            return self.manifest.awards[self.current_award_index]
        return None

    def trigger_advance(self, force: bool = False) -> ShowPhase:
        """
        Advances the show to the next phase on presenter cue (e.g. clicker press).
        """
        now = time.time()
        if not force and self.debounce_sec > 0 and (now - self._last_trigger_time < self.debounce_sec):
            logger.debug("Clicker bounce ignored (debounced).")
            return self.current_phase
        self._last_trigger_time = now

        if self.current_phase == ShowPhase.IDLE:
            self.current_award_index = 0
            self._transition_to(ShowPhase.INTRO)

        elif self.current_phase == ShowPhase.INTRO:
            self._transition_to(ShowPhase.SUSPENSE)

        elif self.current_phase == ShowPhase.SUSPENSE:
            self._transition_to(ShowPhase.REVEAL)

        elif self.current_phase == ShowPhase.REVEAL:
            self._transition_to(ShowPhase.OUTRO)

        elif self.current_phase == ShowPhase.OUTRO:
            if self.current_award_index + 1 < len(self.manifest.awards):
                self.current_award_index += 1
                self._transition_to(ShowPhase.INTRO)
            else:
                self._transition_to(ShowPhase.FINISHED)

        elif self.current_phase == ShowPhase.FINISHED:
            finished_msg = "Awards are finished for today, we will see new winner next year in fun awards!"
            logger.info(f"🎉 Post-show cue: '{finished_msg}'")
            if self.concurrent_motion:
                t = threading.Thread(target=self.arm.gentle_bow, daemon=True)
                t.start()
                self._action_threads.append(t)
            else:
                self.arm.gentle_bow()
            self.audio.play_cue("awards_finished", finished_msg, blocking=False)

        return self.current_phase

    def play_full_award(
        self,
        delay_sec: float = 1.0,
        callback: Optional[object] = None,
    ) -> ShowPhase:
        """
        Announces the entire sequence for the award:
        INTRO -> SUSPENSE -> REVEAL -> OUTRO
        with small delays between phases, then stops at OUTRO awaiting the next award.
        """
        self._abort.clear()

        if self.current_phase == ShowPhase.FINISHED:
            finished_msg = "Awards are finished for today, we will see new winner next year in fun awards!"
            logger.info(f"🎉 Post-show cue: '{finished_msg}'")
            if self.concurrent_motion:
                t = threading.Thread(target=self.arm.gentle_bow, daemon=True)
                t.start()
                self._action_threads.append(t)
            else:
                self.arm.gentle_bow()
            self.audio.play_cue("awards_finished", finished_msg, blocking=True)
            if callable(callback):
                callback()
            return self.current_phase

        if self.current_phase == ShowPhase.OUTRO:
            if self.current_award_index + 1 < len(self.manifest.awards):
                self.current_award_index += 1
                self.current_phase = ShowPhase.IDLE
            else:
                self._transition_to(ShowPhase.FINISHED, blocking=True)
                if callable(callback):
                    callback()
                return self.current_phase

        # Phase 1: INTRO
        self._transition_to(ShowPhase.INTRO, blocking=True)
        if callable(callback):
            callback()
        if self._abort.is_set():
            return self.current_phase
        time.sleep(delay_sec)

        # Phase 2: SUSPENSE
        if self._abort.is_set():
            return self.current_phase
        self._transition_to(ShowPhase.SUSPENSE, blocking=True)
        if callable(callback):
            callback()
        if self._abort.is_set():
            return self.current_phase
        time.sleep(delay_sec)

        # Phase 3: REVEAL
        if self._abort.is_set():
            return self.current_phase
        self._transition_to(ShowPhase.REVEAL, blocking=True)
        if callable(callback):
            callback()
        if self._abort.is_set():
            return self.current_phase
        time.sleep(delay_sec)

        # Phase 4: OUTRO
        if self._abort.is_set():
            return self.current_phase
        self._transition_to(ShowPhase.OUTRO, blocking=True)
        if callable(callback):
            callback()

        return self.current_phase

    def replay_current_award(
        self,
        delay_sec: float = 1.0,
        callback: Optional[object] = None,
    ) -> ShowPhase:
        """Replays the current award from INTRO through OUTRO."""
        self.current_phase = ShowPhase.IDLE
        return self.play_full_award(delay_sec=delay_sec, callback=callback)

    def _transition_to(self, phase: ShowPhase, blocking: bool = False) -> None:
        """Executes coordinated speech and gesture actions for each phase."""
        self.current_phase = phase
        award = self.current_award

        if not award and phase != ShowPhase.FINISHED:
            return

        def _dispatch(gesture_name: str, cue_key: str, text: str, sfx: Optional[str] = None):
            if self.concurrent_motion:
                t = threading.Thread(target=self.arm.play_gesture, args=(gesture_name,), daemon=True)
                t.start()
                self._action_threads.append(t)
            else:
                self.arm.play_gesture(gesture_name)

            self.audio.play_cue(cue_key, text, sfx=sfx, blocking=blocking)

        if phase == ShowPhase.INTRO:
            logger.info(f"\n=== [AWARD #{award.id}: {award.category}] ===")
            logger.info(f"Department: {award.department}")
            _dispatch(award.intro_gesture, f"award_{award.id}_intro", award.spoken_intro)

        elif phase == ShowPhase.SUSPENSE:
            logger.info(f"Suspense: '{award.suspense_phrase}'")
            _dispatch(award.suspense_gesture, f"award_{award.id}_suspense", award.suspense_phrase, sfx="drumroll")

        elif phase == ShowPhase.REVEAL:
            logger.info(f"🎉 WINNER REVEAL: {award.winner}!")
            reveal_text = f"The winner is {award.winner}!"
            _dispatch(award.reveal_gesture, f"award_{award.id}_reveal", reveal_text, sfx="fanfare")

        elif phase == ShowPhase.OUTRO:
            logger.info(f"Outro: '{award.outro}'")
            _dispatch(award.outro_gesture, f"award_{award.id}_outro", award.outro, sfx="applause")

        elif phase == ShowPhase.FINISHED:
            logger.info("\n🎉 AWARDS SHOW CONCLUDED! JetArm taking final bow.")
            closing = f"Thank you everyone from {self.manifest.show_title}! Congratulations to all our winners!"
            _dispatch("GENTLE_BOW", "show_conclusion", closing, sfx="applause")

    def emergency_reset(self) -> None:
        """Halts audio and resets arm to neutral pose."""
        self._abort.set()
        self.audio.stop()
        self.arm.emergency_stop()
        self.current_phase = ShowPhase.IDLE
        logger.warning("Show state machine reset to IDLE.")
