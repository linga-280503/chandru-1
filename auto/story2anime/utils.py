# story2anime/utils.py
from __future__ import annotations
import os, re, json, math, textwrap, time, random
from typing import List, Dict, Any

STOPWORDS = set("""
a an the and or but if then than when while to from for in on at by with of as into about
is are was were be been being have has had do does did can could may might shall should will would
i you he she it we they me him her us them my your his her its our their this that these those
""".split())

def ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)

def slugify(s: str, max_len: int = 48) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s.strip().lower()).strip("-")
    return s[:max_len] or "scene"

def simple_sentence_split(text: str) -> List[str]:
    # Lightweight splitter that respects common abbreviations.
    text = re.sub(r"\s+", " ", text).strip()
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z\"'“(])", text) if text else []
    # Merge too short fragments
    merged = []
    buf = ""
    for p in parts:
        if len(p) < 40:
            buf = (buf + " " + p).strip()
        else:
            if buf:
                merged.append(buf)
                buf = ""
            merged.append(p.strip())
    if buf:
        merged.append(buf)
    return [p for p in merged if p]

def chunk_into_scenes(text: str, target_chars: int = 220) -> List[str]:
    """Group sentences into ~target_chars chunks."""
    sents = simple_sentence_split(text)
    scenes, cur = [], ""
    for s in sents:
        if len(cur) + len(s) + 1 <= target_chars or not cur:
            cur = (cur + " " + s).strip()
        else:
            scenes.append(cur)
            cur = s
    if cur:
        scenes.append(cur)
    return scenes

def top_keywords(text: str, k: int = 8) -> List[str]:
    words = re.findall(r"[A-Za-z']+", text.lower())
    freq: Dict[str, int] = {}
    for w in words:
        if w in STOPWORDS or len(w) <= 2:
            continue
        freq[w] = freq.get(w, 0) + 1
    return [w for w, _ in sorted(freq.items(), key=lambda x: (-x[1], x[0]))[:k]]

def now_ts() -> str:
    return time.strftime("%Y%m%d-%H%M%S")

def write_json(path: str, data: Any) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def seed_everything(seed: int | None):
    if seed is None:
        return
    random.seed(seed)
    try:
        import numpy as np
        np.random.seed(seed)
    except Exception:
        pass