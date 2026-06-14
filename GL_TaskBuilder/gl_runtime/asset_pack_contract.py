from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class AssetAnimationSpec:
    animation_id: str
    frame_count: int
    fps: int
    required_states: list[str] = field(default_factory=list)
    fallback_animation_id: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "animation_id": self.animation_id,
            "frame_count": self.frame_count,
            "fps": self.fps,
            "required_states": list(self.required_states),
            "fallback_animation_id": self.fallback_animation_id,
        }


@dataclass(frozen=True)
class AssetPackManifest:
    pack_id: str
    display_name: str
    style: str
    source_kind: str
    animations: list[AssetAnimationSpec]
    allow_generated_replacement: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "schema_id": "gl_asset_pack_manifest/v0",
            "pack_id": self.pack_id,
            "display_name": self.display_name,
            "style": self.style,
            "source_kind": self.source_kind,
            "allow_generated_replacement": self.allow_generated_replacement,
            "animations": [animation.as_dict() for animation in self.animations],
            "not_claiming": [
                "not live image generation",
                "not final desktop pet asset implementation",
            ],
        }


def build_default_asset_pack_manifest() -> dict[str, Any]:
    manifest = AssetPackManifest(
        pack_id="default.pixel_egg.v0",
        display_name="Default Pixel Egg",
        style="pixel-art",
        source_kind="local_placeholder_contract",
        allow_generated_replacement=True,
        animations=[
            AssetAnimationSpec(animation_id="idle", frame_count=3, fps=4, required_states=["egg", "hatching"]),
            AssetAnimationSpec(animation_id="sleep", frame_count=3, fps=3, required_states=["egg"], fallback_animation_id="idle"),
            AssetAnimationSpec(animation_id="happy", frame_count=3, fps=5, required_states=["hatching"], fallback_animation_id="idle"),
            AssetAnimationSpec(animation_id="summon_fairy", frame_count=4, fps=6, required_states=["hatching"], fallback_animation_id="idle"),
        ],
    )
    payload = manifest.as_dict()
    payload["summary"] = {
        "animation_count": len(payload["animations"]),
        "has_idle": any(row["animation_id"] == "idle" for row in payload["animations"]),
        "generated_replacement_requires_permission": True,
    }
    return payload

