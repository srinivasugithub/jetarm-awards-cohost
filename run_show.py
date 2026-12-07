#!/usr/bin/env python3
"""
JetArm Awards Ceremony Stage Runner (Entrypoint)

Run live on stage or rehearsal dry-run:
    python3 run_show.py --hardware      # Live on stage connected to JetArm
    python3 run_show.py --dry-run       # Rehearsal mode on laptop without arm
"""
from __future__ import annotations
import os
import sys

os.environ.setdefault("HF_HUB_OFFLINE", "1")

# Ensure repository root is on sys.path
repo_root = os.path.dirname(os.path.abspath(__file__))
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)

from awards_cohost.run_show import main

if __name__ == "__main__":
    main()
