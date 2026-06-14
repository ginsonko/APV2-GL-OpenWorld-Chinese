from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Any

from .asset_pack_contract import AssetAnimationSpec


SHARED_ACTION_MODULE = [
    AssetAnimationSpec(animation_id="idle", frame_count=3, fps=4, required_states=["egg", "hatched"]),
    AssetAnimationSpec(animation_id="sleep", frame_count=3, fps=3, required_states=["hatched"], fallback_animation_id="idle"),
    AssetAnimationSpec(animation_id="happy", frame_count=3, fps=5, required_states=["hatched"], fallback_animation_id="idle"),
    AssetAnimationSpec(animation_id="summon_fairy", frame_count=4, fps=6, required_states=["hatched"], fallback_animation_id="idle"),
]


@dataclass(frozen=True)
class AssetArchetype:
    archetype_id: str
    category: str
    display_name: str
    rarity: str
    weight: int
    base_prompt: str
    action_module_id: str = "shared.pixel.pet.basic.v0"
    tags: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "archetype_id": self.archetype_id,
            "category": self.category,
            "display_name": self.display_name,
            "rarity": self.rarity,
            "weight": self.weight,
            "base_prompt": self.base_prompt,
            "action_module_id": self.action_module_id,
            "tags": list(self.tags),
        }


class GLAssetCatalog:
    """Local default asset catalog for hatching and future image-generation prompts."""

    def __init__(self, archetypes: list[AssetArchetype] | None = None) -> None:
        self._archetypes = archetypes or build_default_archetypes()

    def export_catalog(self) -> dict[str, Any]:
        rows = [item.as_dict() for item in self._archetypes]
        total_weight = sum(item.weight for item in self._archetypes)
        return {
            "schema_id": "gl_asset_catalog/v0",
            "route": "GL_TaskBuilder",
            "catalog_id": "default.pixel_pet_catalog.v0",
            "shared_action_module": {
                "module_id": "shared.pixel.pet.basic.v0",
                "animations": [animation.as_dict() for animation in SHARED_ACTION_MODULE],
                "consistency_rule": "All archetypes share the same animation ids, frame counts, canvas size, pixel style, and timing.",
            },
            "archetypes": rows,
            "summary": {
                "archetype_count": len(rows),
                "category_count": len({row["category"] for row in rows}),
                "total_weight": total_weight,
                "rarity_weights": _rarity_weight_summary(rows),
                "has_human_child": any(row["category"] == "human_child" for row in rows),
                "has_animal": any(row["category"] == "animal" for row in rows),
                "has_fantasy": any(row["category"] == "fantasy" for row in rows),
                "has_easter_plant": any(row["category"] == "easter_plant" for row in rows),
            },
            "not_claiming": [
                "not live image generation",
                "not final asset file bundle",
                "not proof of visual perception",
            ],
        }

    def hatch(self, seed: str) -> dict[str, Any]:
        if not self._archetypes:
            raise ValueError("asset catalog is empty")
        total_weight = sum(item.weight for item in self._archetypes)
        bucket = int(hashlib.sha256(seed.encode("utf-8")).hexdigest(), 16) % total_weight
        running = 0
        selected = self._archetypes[-1]
        for item in self._archetypes:
            running += item.weight
            if bucket < running:
                selected = item
                break
        return {
            "schema_id": "gl_asset_hatch_result/v0",
            "seed": seed,
            "bucket": bucket,
            "total_weight": total_weight,
            "selected_archetype": selected.as_dict(),
            "shared_action_module_id": selected.action_module_id,
            "not_claiming": ["not random cryptographic draw", "not live asset generation"],
        }

    def build_generation_request(
        self,
        *,
        request_id: str,
        selected_archetype_id: str,
        change_intent: str,
        user_hint: str,
        source_animation_ids: list[str] | None = None,
    ) -> dict[str, Any]:
        archetype = self._get(selected_archetype_id)
        animation_ids = list(source_animation_ids or [animation.animation_id for animation in SHARED_ACTION_MODULE])
        return {
            "schema_id": "gl_asset_generation_request/v0",
            "request_id": request_id,
            "provider_family": "image2-compatible",
            "provider_enabled": False,
            "selected_archetype": archetype.as_dict(),
            "change_intent": change_intent,
            "user_hint": user_hint,
            "source_animation_ids": animation_ids,
            "generation_constraints": [
                "replace only character appearance or accessory",
                "keep canvas size identical",
                "keep pixel-art style identical",
                "keep action pose, timing, frame count, and relative scale identical",
                "do not change background transparency rules",
                "return one generated strip or frame set for each source animation id",
            ],
            "prompt_template": (
                "Using the source pixel animation frames as strict pose/style references, "
                "keep action, canvas, scale, frame count, and timing identical. "
                f"Apply this appearance/accessory change: {change_intent}. User hint: {user_hint}. "
                f"Base character concept: {archetype.base_prompt}."
            ),
            "requires_permission_id": "image_generation",
            "not_claiming": [
                "not live image generation",
                "not automatic asset replacement",
                "not quality guarantee",
            ],
        }

    def _get(self, archetype_id: str) -> AssetArchetype:
        for item in self._archetypes:
            if item.archetype_id == archetype_id:
                return item
        raise KeyError(f"unknown archetype_id: {archetype_id}")


def build_default_archetypes() -> list[AssetArchetype]:
    return [
        AssetArchetype(
            archetype_id="human.little_girl.v0",
            category="human_child",
            display_name="Little Girl",
            rarity="common",
            weight=28,
            base_prompt="a cute little girl desktop pet, pixel-art, warm and lively",
            tags=["daughter", "human", "cute"],
        ),
        AssetArchetype(
            archetype_id="human.little_boy.v0",
            category="human_child",
            display_name="Little Boy",
            rarity="common",
            weight=24,
            base_prompt="a cute little boy desktop pet, pixel-art, bright and curious",
            tags=["son", "human", "cute"],
        ),
        AssetArchetype(
            archetype_id="animal.kitten.v0",
            category="animal",
            display_name="Kitten",
            rarity="common",
            weight=18,
            base_prompt="a small kitten desktop pet, pixel-art, soft and playful",
            tags=["cat", "animal"],
        ),
        AssetArchetype(
            archetype_id="animal.puppy.v0",
            category="animal",
            display_name="Puppy",
            rarity="common",
            weight=14,
            base_prompt="a small puppy desktop pet, pixel-art, loyal and cheerful",
            tags=["dog", "animal"],
        ),
        AssetArchetype(
            archetype_id="animal.bird.v0",
            category="animal",
            display_name="Little Bird",
            rarity="common",
            weight=8,
            base_prompt="a tiny bird desktop pet, pixel-art, light and chirpy",
            tags=["bird", "animal"],
        ),
        AssetArchetype(
            archetype_id="fantasy.little_dragon.v0",
            category="fantasy",
            display_name="Little Dragon",
            rarity="rare",
            weight=3,
            base_prompt="a tiny fantasy dragon desktop pet, pixel-art, harmless and magical",
            tags=["dragon", "fantasy"],
        ),
        AssetArchetype(
            archetype_id="fantasy.angel_girl.v0",
            category="fantasy",
            display_name="Angel Girl",
            rarity="rare",
            weight=2,
            base_prompt="a little girl with tiny angel wings and halo, pixel-art, gentle fantasy style",
            tags=["angel", "fantasy", "girl"],
        ),
        AssetArchetype(
            archetype_id="fantasy.devil_girl.v0",
            category="fantasy",
            display_name="Devil Girl",
            rarity="rare",
            weight=2,
            base_prompt="a little girl with tiny devil horns and tail, pixel-art, mischievous but cute",
            tags=["devil", "fantasy", "girl"],
        ),
        AssetArchetype(
            archetype_id="plant.rainbow_sapling.v0",
            category="easter_plant",
            display_name="Rainbow Sapling",
            rarity="easter",
            weight=1,
            base_prompt="a tiny sapling desktop pet with rainbow-colored leaves, pixel-art, secret easter egg",
            tags=["plant", "easter"],
        ),
        AssetArchetype(
            archetype_id="plant.little_flower.v0",
            category="easter_plant",
            display_name="Little Flower",
            rarity="easter",
            weight=1,
            base_prompt="a tiny flower desktop pet, pixel-art, secret easter egg",
            tags=["plant", "flower", "easter"],
        ),
    ]


def _rarity_weight_summary(rows: list[dict[str, Any]]) -> dict[str, int]:
    result: dict[str, int] = {}
    for row in rows:
        rarity = str(row["rarity"])
        result[rarity] = result.get(rarity, 0) + int(row["weight"])
    return dict(sorted(result.items()))

