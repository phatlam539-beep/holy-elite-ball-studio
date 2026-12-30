# Clip Pipeline — Google Flow → Pixel-Cinema Render Checklist (v4.3 Verified)

## 1. Google Flow Browser Automation — Autonomous Mode (No Public Flow API)
- Login ONLY inside Antigravity's built-in Browser pane (`flow.google.com` does NOT share Chrome/Edge cookies; `accounts.google.com` requires manual user login once).
- **Default: `Flow Agent` ON (Autonomous Mode):** Hand Flow a concise **Episode Creative Brief** so it drafts native prompts and proposes the optimal shot count (**typically `4–5` video clips, soft cap `<= 50` video credits/ep**).
- **Saved Character (`Jay_Anime`):** Load `Jay_Anime` from `Gemini Flow Creations` → `Characters` before generating `ep07+` shots.
- **Keyframes FIRST (`0` credits) + Mandatory `prop_lock` Contact Sheet (v4.3):**
  1. Declare hero prop shape + exact hex colors in `script.json -> prop_lock`.
  2. Generate ALL `Start`/`End` frames (`Nano Banana 3`, `9:16 Stories`, `x1`, `2K`).
  3. **Run `build_qa.py --mode props --plates-dir <plates> --prop-lock episodes/<ep>/script.json`** and visually verify prop color/shape consistency side-by-side **BEFORE spending ANY Veo credits** (regenerate mismatched plates at `0 cr`).
- **Hard Creative Locks (include in every Flow Brief):**
  - `Jay_Anime` lock (dark-brown skin `#6E4229`/`#4A2918`/`#8C5A3B`, cornrows, eyebrow slit, silver chains, cute shoujo-comedy acting, **NO `"pale"`**, **NO extreme cheek-balloon distortion**).
  - Crisp 16-bit SNES pixel art, bold `#12102B` outlines, flat 2–3 tone cel shading, visible square pixels (NO smooth vector/g-pen).
  - **Side-profile anatomy only** for organ/airway/nerve cutaways (`anatomy_view: "side_profile"` — bright coral/orange/amber/lime/cyan, NO dark blood-clot red globs, NO symmetrical frontal onion diagrams).
  - Clean uncluttered upper third (`y: 0–145` on `270x480`), **NO** blurry smoke/fog/mist, **NO** burned-in text/UI, **NO** explicit anatomy.
- **Dynamic `N`-clip Remotion ingest (`ep07+`):** Target snappy **`17.0–20.0s`** (soft default `18.5s` / `444f @ 24fps`), cap single static-angle shots **`<= 3.2s`**, auto-trim trailing freeze tails **`> 0.35s`**.

## 2. Ingest, Trim, Watermark Cleanup & Landmark Grid
- Always extract `4x4` contact sheets (`fps=2,scale=270:480,tile=4x4`) + run `ffprobe` & `volumedetect` before trimming.
- Trim strictly **before** AI smoke/morph/glitch frames AND **trim trailing static tails `> 0.35s`**.
- **Parallel diamond watermark removal (`gwr.mjs`):** do **NOT** pass `--quiet` (use `--json` redirected to log file!).
  `node tools\gemini-watermark-remover\node_modules\@pilio\gemini-watermark-remover\bin\gwr.mjs remove <raw_dir> --out-dir <clean_dir> --overwrite --json`
- **Post-GWR audit:** Check `[1136:1184, 576:624]` outliers and scrub tiny `Veo` corner text at `[1250:1276, 678:718]` (720×1280).
- **Pixelize:** `.\.venv\Scripts\python.exe scripts\pixelize_video.py --input <clean.mp4> --out-dir assets\flow_pixel --width 270 --height 480 --fps 24 --max-colors 64 --bloom`.
- Save exact Shot 1 Frame 0 to `assets/flow_pixel/<ep>_shot1_frame0.png` and mirror to `engine/public/<ep>/`.
- **Mandatory Landmark Coordinate Grid (v4.3):** Run `build_qa.py --mode grid` on pixelized PNG frames to measure exact `(x, y)` mouth/eye/organ coordinates **BEFORE** hardcoding `PixelPillCallout` targets, exhale/wind FX origins, or `face_bbox` exclusion rectangles.

## 3. Audio, Remotion, Validate & Render (PS 5.1, Local Windows X1407CA Defaults)
- **Audio (`build_episode_audio.py` + `midi_synth.py` v4.3):** `48000 Hz` stereo, FluidSynth internal FX disabled (`-R 0 -C 0`), subtractive `2.5–5 kHz` de-harsh EQ + dynamic band tame, snappy comedy-relief cues (no sad-movie ballads), foreground Foley presence **`+3 to +6 dB`**, and built-in **`punchline_drop`** (`0.15–0.20s` bed cut `<= -28 dB` floor -> CC0 `gaan`/`hyoshigi` at `-1f`). Master to **`-14.0 LUFS`**, **`LRA 1.5–3.0 LU`**, **`TP <= -1.5 dBFS`**, **`200–2500 Hz` mid-band `-23.5..-19.5 dBFS`**.
- **Visual hygiene (`validate.py` v4.3 for `ep07+`):** ZERO `@remotion/motion-blur`, ZERO fractional `scale()`, ZERO non-90° `rotate()`, ZERO `WarpTunnelCanvas`, ZERO wavy dashed-line wipes (`whipRibbon`/`stepped_pixel_wave_4px_bands`), `>= 3` distinct `caption_style` values, units on all numeric callouts, `face_bbox` exclusion + safe clamp (`x: 18..224, y: 65..365`), `freezedetect > 0.35s`, `blackdetect`, `silencedetect`, A/V drift `<= 1f`, `TP <= -1.5 dBFS`, `faststart`.
- Typecheck + validate + render + encode (PowerShell 5.1, `;` not `&&`):
  - `.\.venv\Scripts\python.exe scripts\validate.py --ep <ep>`
  - `$env:npm_config_cache = (Resolve-Path ".cache\npm").Path; Push-Location engine; npx.cmd tsc --noEmit; npx.cmd remotion render <CompId> <seq_dir> --sequence --image-format=png --concurrency=2; Pop-Location`
  - `ffmpeg -y -framerate 24 -start_number 0 -i <pat> -i <mix.wav> -vf "scale=1080:1920:flags=neighbor,format=yuv420p" -c:v libx264 -preset medium -crf 14 -pix_fmt yuv420p -c:a aac -b:a 192k -ar 48000 -ac 2 -shortest -movflags +faststart <final.mp4>`
  - `.\.venv\Scripts\python.exe scripts\validate.py --ep <ep> --seq-dir <seq_dir> --mp4 <final.mp4> --cover <cover.png>`
- **QA Sheets:** `build_qa.py --mode keyframes --from-mp4 <final.mp4>` (outputs 4x2 + `_safe_qa.png`) AND `build_qa.py --mode transitions --from-mp4 <final.mp4> --cuts "<c1,c2,...>"`. Verify `LOOP_MAE < 2.0`.

## 4. Science & Pre-Publish Sync Check (v4.3)
- Verify every PMID directly against `pubmed.ncbi.nlm.nih.gov` via `search_web`. Record plain **non-URL** PMIDs in `upload.md`.
- **IG Pinned Comment cap:** **`<= 1,800` characters** (if longer, auto-split into pinned core + source-PMID reply).
- **Mandatory Pre-Publish Human Check:** Confirm `upload.md` copy matches **exact visible action** (e.g., mouth vs nose exhale) AND **zero caption spoils a visual gag** before the reveal lands.
- Deliver QA + honest report (`< 8.0/10`) to `02_outbox_qa\`, final MP4 + exact `1080x1350` `4:5` cover + `upload.md` to `03_finals\`, mirror updated `TRACKER.md` + `04_brain/` docs to Drive, and clean `tmp/`.
