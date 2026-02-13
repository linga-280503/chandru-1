# app.py
from __future__ import annotations
import os, io, zipfile, textwrap
import streamlit as st
from PIL import Image

from story2anime.core import story_to_scenes, render_scenes_to_images

st.set_page_config(page_title="Story → Anime Scenes", layout="wide")

st.title("🎌 AI Story → Anime Scene Generator")
st.caption("Works with Placeholder by default; supports Stability API and AUTOMATIC1111 if available.")

with st.sidebar:
    st.header("⚙️ Settings")
    backend = st.selectbox(
        "Image Backend",
        options=["auto (best available)", "automatic1111", "stability", "placeholder"],
        index=0,
        key="sb_backend"  # ✅ unique key
    )
    width = st.slider("Width", 512, 1024, 768, step=64, key="sb_width")  # ✅
    height = st.slider("Height", 384, 1024, 512, step=64, key="sb_height")  # ✅
    steps = st.slider("Steps", 10, 60, 25, step=1, key="sb_steps")  # ✅
    guidance = st.slider("Guidance (CFG)", 1.0, 14.0, 7.0, step=0.5, key="sb_guidance")  # ✅
    seed = st.number_input("Seed (optional)", min_value=0, value=0, step=1, key="sb_seed")  # ✅
    use_seed = st.checkbox("Lock seed", value=False, key="sb_lock_seed")  # ✅
    target_chars = st.slider("Avg chars per scene", 120, 400, 220, step=10, key="sb_target_chars")  # ✅
    style_boost = st.text_input(
        "Style boost",
        value="cinematic lighting, studio quality, dynamic angle, expressive faces",
        key="sb_style_boost"  # ✅
    )

    st.markdown("**Tip**: For Stability API, set environment var `STABILITY_API_KEY`.")
    st.markdown("**Tip**: For AUTOMATIC1111, keep WebUI running at `http://127.0.0.1:7860`.")

st.subheader("✍️ Paste your story")
sample = ("On a rainy evening, a determined boy runs along the neon-lit streets, "
          "chasing a glimmering firefly that guides him through the city. "
          "He pauses at a bridge, the skyline reflecting on the river below, "
          "and makes a quiet wish as lightning cracks across the horizon.")
story = st.text_area("Story text", value=sample, height=180, key="main_story")  # ✅

colA, colB = st.columns([1,1])
with colA:
    gen_btn = st.button("🚀 Generate Scenes", type="primary", key="btn_generate")  # ✅
with colB:
    clear_btn = st.button("🧹 Clear Output", key="btn_clear")  # ✅

if clear_btn:
    st.session_state.pop("last_summary", None)
    st.toast("Cleared previous run.")

if gen_btn and story.strip():
    st.session_state.pop("last_summary", None)
    st.info("Preparing scenes...")
    scenes = story_to_scenes(story, target_chars_per_scene=target_chars, style_boost=style_boost)
    st.success(f"Split into {len(scenes)} scene(s).")

    st.write("**Prompts preview**")
    for s in scenes:
        with st.expander(f"Scene {s.index}: {s.text[:48]}...", expanded=False):
            st.write("**Keywords:**", ", ".join(s.keywords) if s.keywords else "(none)")
            st.code(textwrap.shorten(s.prompt_positive, 400), language="text")

    st.info("Generating images...")
    preferred = None if backend.startswith("auto") else backend
    summary = render_scenes_to_images(
        scenes,
        width=width, height=height, steps=steps,
        guidance=guidance,
        seed=(seed if use_seed else None),
        preferred_backend=preferred
    )
    st.session_state["last_summary"] = summary
    st.success(f"Done with {summary.total_scenes} scene(s) via **{summary.generator}**.")
    st.toast("Images saved to: " + summary.output_dir)

if "last_summary" in st.session_state:
    summary = st.session_state["last_summary"]
    st.subheader("🖼️ Gallery")
    grid = st.columns(3)
    for i, path in enumerate(summary.images):
        img = Image.open(path)
        with grid[i % 3]:
            st.image(img, caption=os.path.basename(path), use_container_width=True)

    # Zip download
    mem = io.BytesIO()
    with zipfile.ZipFile(mem, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in summary.images:
            zf.write(p, arcname=os.path.basename(p))
        meta_path = os.path.join(summary.output_dir, "storyboard.json")
        if os.path.exists(meta_path):
            zf.write(meta_path, arcname="storyboard.json")
    mem.seek(0)
    st.download_button("⬇️ Download ZIP", data=mem, file_name="anime_scenes.zip", mime="application/zip", key="btn_zip")  # ✅