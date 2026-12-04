from __future__ import annotations
import os
import time
import logging
from enum import Enum, auto
from typing import Optional

from awards_cohost.core.manifest_parser import AwardsShowManifest, AwardItem
from awards_cohost.core.arm_controller import ArmController
from awards_cohost.core.audio_player import AudioPlayer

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
    ):
        self.manifest = manifest
        self.arm = arm
        self.audio = audio
        self.audio_cache_dir = os.path.abspath(audio_cache_dir)
        
        self.current_award_index: int = 0
        self.current_phase: ShowPhase = ShowPhase.IDLE
        self._last_trigger_time: float = 0.0
        self.debounce_sec: float = 0.4  # Prevents rapid clicker bounce

    @property
    def current_award(self) -> Optional[AwardItem]:
        if 0 <= self.current_award_index < len(self.manifest.awards):
            return self.manifest.awards[self.current_award_index]
        return None

    def trigger_advance(self) -> ShowPhase:
        """
        Advances the show to the next phase on presenter cue (e.g. clicker press).
        """
        now = time.time()
        if now - self._last_trigger_time < self.debounce_sec:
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

        return self.current_phase

    def _transition_to(self, phase: ShowPhase) -> None:
        """Executes actions associated with entering a new show phase."""
        self.current_phase = phase
        award = self.current_award

        if not award and phase != ShowPhase.FINISHED:
            return

        if phase == ShowPhase.INTRO:
            logger.info(f"\n=== [AWARD #{award.id}: {award.category}] ===")
            logger.info(f"Department: {award.department}")
            self.arm.play_gesture(award.intro_gesture)
            self._play_segment(f"award_{award.id}_intro", award.intro)

        elif phase == ShowPhase.SUSPENSE:
            logger.info(f"Suspense: '{award.suspense_phrase}'")
            self.arm.play_gesture(award.suspense_gesture)
            self._play_segment(f"award_{award.id}_suspense", award.suspense_phrase)

        elif phase == ShowPhase.REVEAL:
            logger.info(f"🎉 WINNER REVEAL: {award.winner}!")
            self.arm.play_gesture(award.reveal_gesture)
            self._play_segment(f"award_{award.id}_reveal", f"{award.winner}!")

        elif phase == ShowPhase.OUTRO:
            logger.info(f"Outro: '{award.outro}'")
            self.arm.play_gesture(award.outro_gesture)
            self._play_segment(f"award_{award.id}_outro", award.outro)

        elif phase == ShowPhase.FINISHED:
            logger.info("\n🎉 AWARDS SHOW CONCLUDED! JetArm taking final bow.")
            self.arm.play_gesture("GENTLE_BOW")

    def _play_segment(self, cue_key: str, fallback_text: str) -> None:
        """Plays cached WAV audio if available, or falls back to text simulation."""
        wav_path = os.path.join(self.audio_cache_dir, f"{cue_key}.wav")
        if os.path.exists(wav_path):
            self.audio.play_file(wav_path, blocking=False)
        else:
            self.audio.play_text_mock(fallback_text)

    def emergency_reset(self) -> None:
        """Halts audio and resets arm to neutral pose."""
        self.audio.stop()
        self.arm.emergency_stop()
        self.current_phase = ShowPhase.IDLE
        logger.warning("Show state machine reset to IDLE.")
