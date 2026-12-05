from __future__ import annotations
import os
import yaml
from dataclasses import dataclass, field

class ManifestValidationError(ValueError):
    """Raised when the awards manifest YAML is missing required fields or has invalid structure."""
    pass

@dataclass
class AwardItem:
    id: int
    category: str
    department: str
    intro: str
    suspense_phrase: str
    winner: str
    outro: str
    intro_gesture: str = "LOOK_AUDIENCE"
    suspense_gesture: str = "DRUMROLL_TAP"
    reveal_gesture: str = "POINT_SCREEN"
    outro_gesture: str = "CLAP_APPLAUSE"

    @property
    def spoken_category(self) -> str:
        return f"Award category: {self.category}."

    @property
    def spoken_intro(self) -> str:
        return f"{self.spoken_category} {self.intro}"

@dataclass
class AwardsShowManifest:
    show_title: str
    presenter_name: str
    cohost_name: str
    awards: list[AwardItem] = field(default_factory=list)
    cohost_intro: str = ""
    cohost_intro_repeat: str = ""

    @property
    def category_report(self) -> str:
        categories = "\n".join(f"{award.category.rstrip('.!?')}." for award in self.awards)
        return f"Here are the award categories.\n{categories}"

def load_manifest(yaml_path: str) -> AwardsShowManifest:
    """
    Loads and validates the awards show manifest YAML file.
    
    Args:
        yaml_path: Path to the YAML file.
        
    Returns:
        AwardsShowManifest instance.
        
    Raises:
        FileNotFoundError: If the YAML file does not exist.
        ManifestValidationError: If YAML is malformed or missing required fields.
    """
    if not os.path.exists(yaml_path):
        raise FileNotFoundError(f"Manifest file not found: {yaml_path}")
        
    try:
        with open(yaml_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
    except Exception as e:
        raise ManifestValidationError(f"Failed to parse YAML file: {e}") from e

    if not isinstance(data, dict):
        raise ManifestValidationError("Manifest root must be a YAML dictionary.")

    required_root_keys = ["show_title", "awards"]
    for key in required_root_keys:
        if key not in data:
            raise ManifestValidationError(f"Missing required manifest field: '{key}'")

    awards_list = data.get("awards")
    if not isinstance(awards_list, list) or len(awards_list) == 0:
        raise ManifestValidationError("Field 'awards' must be a non-empty list of award items.")

    parsed_awards: list[AwardItem] = []
    required_award_keys = ["id", "category", "winner", "intro"]

    for idx, item in enumerate(awards_list):
        if not isinstance(item, dict):
            raise ManifestValidationError(f"Award item #{idx+1} must be a dictionary.")
        for rk in required_award_keys:
            if rk not in item:
                raise ManifestValidationError(f"Award #{idx+1} is missing mandatory field: '{rk}'")

        parsed_awards.append(
            AwardItem(
                id=int(item["id"]),
                category=str(item["category"]),
                department=str(item.get("department", "General")),
                intro=str(item["intro"]),
                suspense_phrase=str(item.get("suspense_phrase", "And the winner is...")),
                winner=str(item["winner"]),
                outro=str(item.get("outro", f"Congratulations to {item['winner']}!")),
                intro_gesture=str(item.get("intro_gesture", "LOOK_AUDIENCE")),
                suspense_gesture=str(item.get("suspense_gesture", "DRUMROLL_TAP")),
                reveal_gesture=str(item.get("reveal_gesture", "POINT_SCREEN")),
                outro_gesture=str(item.get("outro_gesture", "CLAP_APPLAUSE")),
            )
        )

    return AwardsShowManifest(
        show_title=str(data["show_title"]),
        presenter_name=str(data.get("presenter_name", "Host")),
        cohost_name=str(data.get("cohost_name", "JetArm")),
        awards=parsed_awards,
        cohost_intro=str(data.get("cohost_intro") or "").strip(),
        cohost_intro_repeat=str(data.get("cohost_intro_repeat") or "").strip(),
    )
