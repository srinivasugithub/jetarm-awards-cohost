import pytest
import os
import sys

# Ensure JetArm/awards_cohost is importable
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.abspath(os.path.join(current_dir, "..", ".."))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from awards_cohost.core.manifest_parser import load_manifest, ManifestValidationError, AwardItem, AwardsShowManifest

def test_load_valid_manifest(tmp_path):
    yaml_content = """
show_title: "Test Gala 2026"
presenter_name: "Host"
cohost_name: "JetArm"
awards:
  - id: 1
    category: "Code Ninja"
    department: "Engineering"
    intro: "Fastest code commits."
    suspense_phrase: "And the winner is..."
    winner: "Jane Doe"
    outro: "Great job Jane!"
    intro_gesture: "LOOK_AUDIENCE"
    suspense_gesture: "DRUMROLL_TAP"
    reveal_gesture: "POINT_SCREEN"
    outro_gesture: "CLAP_APPLAUSE"
"""
    p = tmp_path / "awards.yaml"
    p.write_text(yaml_content)
    manifest = load_manifest(str(p))
    assert manifest.show_title == "Test Gala 2026"
    assert manifest.presenter_name == "Host"
    assert manifest.cohost_name == "JetArm"
    assert len(manifest.awards) == 1
    award = manifest.awards[0]
    assert award.id == 1
    assert award.category == "Code Ninja"
    assert award.winner == "Jane Doe"
    assert award.intro_gesture == "LOOK_AUDIENCE"
    assert award.spoken_intro == f"Award category: {award.category}. {award.intro}"

def test_load_invalid_manifest_missing_fields(tmp_path):
    bad_yaml = "show_title: 'Incomplete'\nawards: [{id: 1}]"
    p = tmp_path / "bad.yaml"
    p.write_text(bad_yaml)
    with pytest.raises(ManifestValidationError):
        load_manifest(str(p))

def test_load_default_config_manifest():
    default_path = os.path.abspath(os.path.join(current_dir, "..", "config", "awards_show.yaml"))
    assert os.path.exists(default_path)
    manifest = load_manifest(default_path)
    assert len(manifest.awards) == 3
    assert manifest.awards[0].category == "The Midnight Bug Hunter"
