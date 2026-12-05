#!/usr/bin/env bash
set -eu

project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
voice_dir="${VOICE_DIR:-$HOME/jetarm-voice-test}"

exec "$voice_dir/.venv/bin/python" "$project_dir/run_show.py" \
  --config "$project_dir/awards_cohost/config/awards_show.yaml" \
  --audio-dir "$voice_dir/award-audio" \
  --voice-model "$voice_dir/vosk-model-small-en-us-0.15" \
  --pulse-source default
