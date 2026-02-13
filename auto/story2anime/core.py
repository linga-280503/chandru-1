# story2anime/core.py
from __future__ import annotations
import os
from dataclasses import dataclass, asdict
from typing import List, Dict, Any, Optional
from tqdm import tqdm

from .utils import ensure_dir, chunk_into_scenes, top_keywords, now_ts, write_json, seed_everything
from .prompt_presets import build_prompt
from .generators import GenConfig, pick_generator

@dataclass
class SceneItem:
    index: int
    text: str
    keywords: List[str]
    prompt_positive: str
    prompt_negative: str
    image_path: Optional[str] = None

@dataclass
class RunSummary:
    story_title: str
    total_scenes: int
    generator: str
    output_dir: str
    images: List[str]

def story_to_scenes(
    story_text: str,
    target_chars_per_scene: int = 220,
    style_boost: str = "",
) -> List[SceneItem]:
    raw_scenes = chunk_into_scenes(story_text, target_chars=target_chars_per_scene)
    scenes: List[SceneItem] = []
    for i, s in enumerate(raw_scenes, start=1):
        kws = top_keywords(s, k=8)
        pr = build_prompt(s, kws, style_boost=style_boost)
        scenes.append(SceneItem(
            index=i,
            text=s,
            keywords=kws,
            prompt_positive=pr["positive"],
            prompt_negative=pr["negative"],
        ))
    return scenes

def render_scenes_to_images(
    scenes: List[SceneItem],
    out_root: str = "output",
    width: int = 768,
    height: int = 512,
    steps: int = 25,
    guidance: float = 7.0,
    seed: Optional[int] = None,
    preferred_backend: Optional[str] = None,
) -> RunSummary:
    ensure_dir(out_root)
    tag = now_ts()
    out_dir = os.path.join(out_root, f"run_{tag}")
    ensure_dir(out_dir)
    seed_everything(seed)

    gen = pick_generator(preferred_backend)
    cfg = GenConfig(width=width, height=height, steps=steps, guidance=guidance, seed=seed)

    images: List[str] = []
    for sc in tqdm(scenes, desc=f"Generating ({gen.name})"):
        fname = f"{sc.index:02d}_{sc.text[:24].strip().replace(' ', '_')}.png"
        path = os.path.join(out_dir, fname)
        path = gen.generate(sc.prompt_positive, sc.prompt_negative, cfg, path)
        sc.image_path = path
        images.append(path)

    # Persist metadata
    meta = {
        "generator": gen.name,
        "config": asdict(cfg),
        "scenes": [asdict(s) for s in scenes],
    }
    write_json(os.path.join(out_dir, "storyboard.json"), meta)

    return RunSummary(
        story_title=scenes[0].text[:40] if scenes else "Untitled",
        total_scenes=len(scenes),
        generator=gen.name,
        output_dir=out_dir,
        images=images
    )