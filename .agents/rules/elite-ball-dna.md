# Elite Ball Knowledge — Workspace DNA (v4.1)

> **SINGLE SOURCE OF TRUTH:** All visual identity, palette, pacing, typography, safe zones, and audio mastering rules live exclusively in `04_brain/STYLE.md` (**v4.1**). Execution pipeline lives in `.agents/rules/clip-pipeline.md`.

1. **Denylist**: Never install or run `Superpowers`, `Graphify`, `OmniRoute`, `Orca`, `google/skills`, Whisper/ASR, local LLM/PyTorch TTS weights, `earshot`, full `remotion`/`three.js` monorepos, or `hyperframes` `slideshow`.
2. **Zero-Bloat & Environment**: Keep installs minimal (`--no-cache-dir`, explicit `encoding="utf-8"`). Local Windows X1407CA defaults: `.\.venv\Scripts\python.exe`, `npm_config_cache=C:\elite-ball-projects\.cache\npm`, no `&&`, `npm.cmd`/`npx.cmd`. Linux CI uses `.github/workflows/render-episode.yml`.
3. **Engine & Visual Spec**: Strictly follow `04_brain/STYLE.md` (v4.1) — Remotion (`engine/`, HTML5 Canvas 2D only, NO WebGL, NO `WarpTunnelCanvas`) + FFmpeg CPU `libx264` (`270x480` @ `24fps` -> `4x` nearest-neighbor `1080x1920`).
4. **Audio & Safe Zones**: Strictly follow `04_brain/STYLE.md` (v4.1) — no voiceover by default, master via `scripts/synth_audio.py --preset master`, keep captions/pills inside IG safe zones.
5. **QA Gate**: Lock `script.json` (`/grill`), run `scripts/validate.py` + `scripts/build_qa.py` (`4x2` + `_safe_qa.png`) directly from final MP4 before shipping.

