# Elite Ball Knowledge — Workspace DNA

> **ACTIVE SPEC OVERRIDE (2026-12-23):** Standard active resolution rule is **`AGENTS.md`**: native **`180x320` -> `6x` nearest-neighbor (`1080x1920`, `30fps`) via Remotion (`engine/`) + FFmpeg `libx264`**. Older `360x640` (`studio-engine\`) / `270x480` rules below are **SUPERSEDED** — kept for reference only.

1. **Denylist**: Never install or run `Superpowers`, `Graphify`, `OmniRoute`, `Orca`, `google/skills`, Whisper/ASR, local LLM/PyTorch TTS weights, full `remotion`/`three.js` monorepos, or `hyperframes` `slideshow`.
2. **Zero-Bloat & PS 5.1**: `.venv\Scripts\python.exe -m pip install --no-cache-dir`, `npm_config_cache=C:\elite-ball-projects\.cache\npm`, no `&&`, always `npm.cmd`/`npx.cmd`, explicit `encoding="utf-8"`.
3. **Engine & Palette *(superseded `360x640` — follow `AGENTS.md` `180x320` -> `6x` neighbor)* **: Dual-Resolution 3D Toon-Pixel (`studio-engine\`, `360x640` -> `NearestFilter` -> `1080x1920`, `30 fps`). Palette: `#0A0E1A`, `#131B2E`, `#F8FAFC`, `#94A3B8`, `#FFD23F`, `#38BDF8`, `#22C55E`, `#EF4444`, ink `#090C14`.
4. **Audio & Safe Zones**: NO voiceover by default (music + SFX + HUD). Top `0-130`, bottom `1580-1920`, right `140px` clear.
5. **QA Gate**: Lock `script.json` (`grill-me`), run Browser QA + keyframe Critique pass on LookDev / Scene 1 before full MP4 renders.
