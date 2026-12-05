import os
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.abspath(os.path.join(current_dir, "..", ".."))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from awards_cohost import run_show


def test_next_award_plays_one_complete_award_in_manifest_order(tmp_path, monkeypatch):
    awards = [SimpleNamespace(id=9, category="The Midnight Bug Hunter"),
              SimpleNamespace(id=2, category="Department of the Year")]
    clips = [
        [f"award_{award.id}_{cue}.wav" for cue in ("intro", "suspense", "reveal", "outro")]
        for award in awards
    ]
    for award_clips in clips:
        for clip in award_clips:
            (tmp_path / clip).touch()
    (tmp_path / "cohost_intro.wav").touch()
    (tmp_path / "cohost_intro_repeat.wav").touch()

    events = []
    model = object()
    repeat_first = "can you please repeat the winner of the midnight bug hunter awards category"
    repeat_second = "say winner of department of the year"
    commands = iter((repeat_first, "introduces", "next award", repeat_first, "introduces", "introduces",
                     "next award", "next award", "report the awards category", repeat_second, "stop"))

    def listen(model, allowed):
        command = next(commands)
        assert command in allowed
        events.append(command)
        return command

    monkeypatch.setattr(run_show, "wait_for_cue", listen)
    audio = Mock(mock_audio=False, player_cmd=["ffplay"])

    def play_file(path, *, blocking):
        assert blocking
        events.append(Path(path).name)

    audio.play_file.side_effect = play_file
    report = "Here are the award categories.\n9.\n2."
    manifest = SimpleNamespace(awards=awards, cohost_intro="Hello! I'm JetArm.",
                               cohost_intro_repeat="I'm JetArm.", category_report=report)
    run_show.run_voice_awards(manifest, str(tmp_path), model, audio)

    assert events == [
        repeat_first, "introduces", "cohost_intro.wav", "next award", *clips[0], repeat_first, clips[0][2],
        "introduces", "cohost_intro_repeat.wav", "introduces", "cohost_intro_repeat.wav",
        "next award", *clips[1], "next award", "report the awards category", repeat_second, clips[1][2], "stop",
    ]
    audio.play_cue.assert_called_once_with("award_categories_report", report, blocking=True)
    audio.stop.assert_called_once_with()
