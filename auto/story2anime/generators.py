# story2anime/generators.py
from __future__ import annotations
import io, base64, os, json
from dataclasses import dataclass
from typing import Optional, Tuple, Dict, Any, List
from PIL import Image, ImageDraw, ImageFont
import requests

@dataclass
class GenConfig:
    width: int = 768
    height: int = 512
    steps: int = 25
    guidance: float = 7.0
    seed: Optional[int] = None

class BaseGenerator:
    name: str = "base"
    def available(self) -> bool: return True
    def generate(self, prompt: str, negative: str, cfg: GenConfig, out_path: str) -> str:
        raise NotImplementedError

class PlaceholderGenerator(BaseGenerator):
    """Always works. Creates a simple poster-like image with prompt text."""
    name = "placeholder"
    def generate(self, prompt: str, negative: str, cfg: GenConfig, out_path: str) -> str:
        img = Image.new("RGB", (cfg.width, cfg.height), (20, 24, 32))
        draw = ImageDraw.Draw(img)
        # Title bar
        draw.rectangle([0, 0, cfg.width, 56], fill=(60, 80, 160))
        draw.text((16, 14), "Anime Scene (Placeholder)", fill="white")
        # Prompt text box
        txt = prompt if len(prompt) < 640 else prompt[:637] + "..."
        draw.text((16, 80), txt, fill=(220, 220, 220))
        img.save(out_path)
        return out_path

class StabilityGenerator(BaseGenerator):
    """Uses Stability AI REST API (text-to-image). Requires STABILITY_API_KEY env var."""
    name = "stability"
    def __init__(self, engine: str = "stable-diffusion-v1-6", api_url: str = "https://api.stability.ai/v1/generation"):
        self.engine = engine
        self.api_url = api_url.rstrip("/")
        self.api_key = os.getenv("STABILITY_API_KEY")

    def available(self) -> bool:
        return bool(self.api_key)

    def generate(self, prompt: str, negative: str, cfg: GenConfig, out_path: str) -> str:
        url = f"{self.api_url}/{self.engine}/text-to-image"
        headers = {"Authorization": f"Bearer {self.api_key}", "Accept": "application/json"}
        data = {
            "text_prompts": [
                {"text": prompt, "weight": 1.0},
                {"text": negative, "weight": -1.0},
            ],
            "cfg_scale": cfg.guidance,
            "height": cfg.height,
            "width": cfg.width,
            "samples": 1,
            "steps": cfg.steps,
            **({"seed": cfg.seed} if cfg.seed is not None else {}),
        }
        resp = requests.post(url, headers=headers, json=data, timeout=120)
        resp.raise_for_status()
        j = resp.json()
        b64 = j["artifacts"][0]["base64"]
        img = Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGB")
        img.save(out_path)
        return out_path

class A1111Generator(BaseGenerator):
    """AUTOMATIC1111 WebUI API (http://127.0.0.1:7860/sdapi/v1/txt2img)."""
    name = "automatic1111"
    def __init__(self, host: str = "http://127.0.0.1:7860"):
        self.host = host.rstrip("/")

    def available(self) -> bool:
        try:
            requests.get(self.host, timeout=1)
            return True
        except Exception:
            return False

    def generate(self, prompt: str, negative: str, cfg: GenConfig, out_path: str) -> str:
        url = f"{self.host}/sdapi/v1/txt2img"
        payload = {
            "prompt": prompt,
            "negative_prompt": negative,
            "steps": cfg.steps,
            "cfg_scale": cfg.guidance,
            "width": cfg.width,
            "height": cfg.height,
            **({"seed": cfg.seed} if cfg.seed is not None else {}),
            "sampler_name": "Euler a"
        }
        r = requests.post(url, json=payload, timeout=180)
        r.raise_for_status()
        b64img = r.json()["images"][0]
        img = Image.open(io.BytesIO(base64.b64decode(b64img))).convert("RGB")
        img.save(out_path)
        return out_path

def pick_generator(preferred: str | None = None) -> BaseGenerator:
    gens: List[BaseGenerator] = [
        # Order of preference if available:
        A1111Generator(),
        StabilityGenerator(),
        PlaceholderGenerator()
    ]
    if preferred:
        for g in gens:
            if g.name == preferred and g.available():
                return g
    for g in gens:
        if g.available():
            return g
    return PlaceholderGenerator()