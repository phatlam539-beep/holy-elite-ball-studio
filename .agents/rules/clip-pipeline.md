# Clip Pipeline — Google Flow → Pixel-Cinema Render Checklist (Verified)

## 1. Google Flow Browser Automation (No Public Flow API)
- Login ONLY inside Antigravity's built-in Browser pane (`flow.google.com` does NOT share Chrome/Edge cookies; `accounts.google.com` requires manual user login once).
- Inside project: click `Close` on right panel + toggle **`Flow Agent` OFF** to reveal direct manual prompt bar.
- **Saved Character (`Jay`):** click `+` → `Select project` → `Gemini Flow Creations` → `Characters` → `Jay` → `Add to prompt`.
- **Keyframes first (`0` credits):** `Mode: Image` → `Nano Banana 3` → `9:16 Stories` → `x1` (`2K` download). Generate all `Start` frames, attach each `Start` frame from current project `Images` tab to generate its matching `End` frame. Inspect ALL frames visually before spending video credits (regenerate bad frames at `0 cr`).
- **Videos (`10 cr/shot`):** `Mode: Video` → `Video type: Frames` → `9:16` → `Veo 3.1 - Lite` (`720p · 8s`, no shorter option) → `x1`. Plug `Start` + `End` frames → paste motion/audio prompt → download `720p Original size` `.mp4` to `assets/flow_raw/`.
- **Credit sanity check:** Re-check `Account details` balance after batch (`4` shots = `40 cr`). Never batch-regenerate blindly on error.

## 2. Ingest, Trim & Watermark Cleanup
- Always extract `4x4` contact sheets (`fps=2,scale=270:480,tile=4x4`) + run `ffprobe` & `volumedetect` before trimming.
- Trim strictly **before** AI smoke/morph/glitch frames (e.g., speed-ramp via `setpts=(PTS-STARTPTS)/<mult>,fps=24`, NO `minterpolate`; split around mid-clip glitches with a `2f` white flash).
- **Parallel diamond watermark removal (`gwr.mjs`, repo-relative local Windows X1407CA default):** do **NOT** pass `--quiet` (invalid flag — use `--json` redirected to log file!). Run 4 parallel Node workers (`~1m34s` for `324f` on X1407CA):
  `node tools\gemini-watermark-remover\node_modules\@pilio\gemini-watermark-remover\bin\gwr.mjs remove <raw_dir> --out-dir <clean_dir> --overwrite --json`
- **Post-GWR audit:** Check `[1136:1184, 576:624]` outliers (patch any missed dark-bg diamond from neighbor clean frame / local background median). Scrub tiny `Veo` corner text at `[1250:1276, 678:718]` (720×1280) via local median or adjacent floor-tile copy.
- **Pixelize:** `.\.venv\Scripts\python.exe scripts\pixelize_video.py --input <clean.mp4> --out-dir assets\flow_pixel --width 270 --height 480 --fps 24 --max-colors 64 --bloom` (explicitly pass `--max-colors 64`; `--bloom` alone defaults to `80`).
- Save exact Shot 1 Frame 0 to `assets/flow_pixel/<ep>_shot1_frame0.png` and mirror to `engine/public/<ep>/`.

## 3. Audio, Remotion, Validate & Render (PS 5.1, Local Windows X1407CA Defaults)
- Audio: `48000 Hz` stereo, `synth_audio.py` `58.27 Hz` drone + synced cues + speed-matched trimmed Flow foley (`atrim`, `setpts`, `atempo`). Run final `alimiter=limit=0.88:level=false` so bandpass transient overshoot stays `< -0.5 dBFS`.
- `validate.py` hygiene: NO `@remotion/motion-blur`, NO `scale(...)` (use integer `width`/`height` + `left`/`top` crop for punch-ins and integer `fontSize` steps for pop-ins), NO non-90° `rotate(...)`, NO HUD clutter.
- Typecheck + validate + render + encode (PowerShell 5.1, `;` not `&&`, run from repo root so repo-relative `.cache\npm` resolves cleanly):
  - `.\.venv\Scripts\python.exe scripts\validate.py --ep <ep>`
  - `$env:npm_config_cache = (Resolve-Path ".cache\npm").Path; Push-Location engine; npx.cmd tsc --noEmit; npx.cmd remotion render <CompId> <seq_dir> --sequence --image-format=png --concurrency=2; Pop-Location`
  - `.\.venv\Scripts\python.exe scripts\validate.py --ep <ep> --seq-dir <seq_dir>`
  - `ffmpeg -y -framerate 24 -start_number 0 -i <pat> -i <mix.wav> -vf "scale=1080:1920:flags=neighbor,format=yuv420p" -c:v libx264 -preset medium -crf 14 -pix_fmt yuv420p -c:a aac -b:a 192k -ar 48000 -ac 2 -shortest -movflags +faststart <final.mp4>` (`-crf 16` only if `>30 MB`).
- QA gate: `build_qa.py --mode keyframes --from-mp4 <final.mp4> --native 270x480 --frames "<8 indices>"` + inspect transition strip + check `LOOP_MAE` (`f000` vs last frame) + measure `0.0–1.6s` mid-band (`200–2500 Hz`) RMS/peak directly from final MP4.

## 4. Science & Packaging Fixes
- If `pubmed_database` lacks `scripts/pubmed_api.py` or `uv`, verify every PMID directly against `pubmed.ncbi.nlm.nih.gov` via `search_web` (do NOT curl/wget NCBI E-utilities). Record plain **non-URL** PMIDs in `upload.md` Pinned Comment with separated YT `TITLE:` and `DESCRIPTION:`.
- If `image-generator` returns `HTTP 503`, fall back to verified local plates (e.g., `ep03_shot5_brain_eye_plate_v2.png` + `4x` supersampled edits); quantize dark-outfit Jay plates with `FASTOCTREE` (`64c`), not `MAXCOVERAGE` (avoids camo blotching).
- Deliver QA + honest report (`< 8.0/10`) to `02_outbox_qa\`, final MP4 + `4:5` cover (`1080x1350`) + `upload.md` to `03_finals\`, update both `TRACKER.md` files, and delete heavy `tmp/<ep>*` dumps afterward.
