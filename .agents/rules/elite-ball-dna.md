# Elite Ball Knowledge — Workspace DNA

> **ACTIVE SPEC OVERRIDE (2026-12-27, v4.1):** Standard active resolution rule is **`04_brain/STYLE.md` (v4.1) & `AGENTS.md`**: native **`270x480` -> `4x` nearest-neighbor (`1080x1920`, `24fps`) via Remotion (`engine/`, Canvas 2D only, NO WebGL) + FFmpeg CPU `libx264`**. Older `360x640` (`studio-engine\`) and `180x320` (`6x` @ `30fps`) rules below are **SUPERSEDED** — kept for reference only.

1. **Denylist**: Never install or run `Superpowers`, `Graphify`, `OmniRoute`, `Orca`, `google/skills`, Whisper/ASR, local LLM/PyTorch TTS weights, `earshot`, full `remotion`/`three.js` monorepos, or `hyperframes` `slideshow`.
2. **Zero-Bloat & PS 5.1**: `.venv\Scripts\python.exe -m pip install --no-cache-dir`, `npm_config_cache=C:\elite-ball-projects\.cache\npm`, no `&&`, always `npm.cmd`/`npx.cmd`, explicit `encoding="utf-8"`.
3. **Engine & Palette *(legacy `360x640` / `180x320` superseded — use `04_brain/STYLE.md` v4.1 `270x480` @ `24fps` -> `4x` neighbor & Vibrant JP Palette `#12102B`)* **: Dual-Resolution 3D Toon-Pixel (`studio-engine\`, `360x640` -> `NearestFilter` -> `1080x1920`, `30 fps`). Legacy palette: `#0A0E1A`, `#131B2E`, `#F8FAFC`, `#94A3B8`, `#FFD23F`, `#38BDF8`, `#22C55E`, `#EF4444`, ink `#090C14`.
4. **Audio & Safe Zones**: NO voiceover by default (`-14.0 LUFS`, `LRA 1.5–2.5 LU`, `TP <= -1.5 dBFS`, `200–2500 Hz` mid-band `-21..-22 dBFS`). IG safe zone: top `0–220`, bottom `1500–1920`, right `930–1080`, left `0–64` px (`1080x1920`).
5. **QA Gate**: Lock `script.json` (`grill-me`), run Browser QA + keyframe Critique pass on LookDev / Scene 1 before full MP4 renders.
