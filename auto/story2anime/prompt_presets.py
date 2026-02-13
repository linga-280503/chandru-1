# story2anime/prompt_presets.py
from __future__ import annotations
from typing import Dict

BASE_ANIME_STYLE = (
    "anime style, vibrant colors, crisp lineart, dramatic lighting, professional composition, "
    "high detail, 2D illustration, artstation, sakuga, cel shading"
)

NEGATIVE_BASE = (
    "blurry, lowres, low quality, bad anatomy, extra fingers, deformed, watermark, text, logo, "
    "nsfw, jpeg artifacts, noise"
)

def build_prompt(scene_text: str, kw: list[str], style_boost: str = "") -> Dict[str, str]:
    keyword_join = ", ".join(kw[:8]) if kw else ""
    positive = f"{BASE_ANIME_STYLE}, {style_boost.strip()}, {keyword_join}. " \
               f"Scene: {scene_text}".strip().replace("  ", " ")
    return {
        "positive": positive,
        "negative": NEGATIVE_BASE
    }