# Clip Pipeline — Google Flow → Pixel-Cinema Render Checklist (Verified)

## 1. Google Flow Browser Automation — Autonomous Mode (No Public Flow API)
- Login ONLY inside Antigravity's built-in Browser pane (`flow.google.com` does NOT share Chrome/Edge cookies; `accounts.google.com` requires manual user login once).
- **Default: `Flow Agent` ON (Autonomous Mode):** Hand Flow a concise **Episode Creative Brief** so it drafts native prompts and proposes the optimal shot count (**typically `3–5` video clips, soft cap `<= 50` video credits/ep**). *(Fallback: toggle `Flow Agent` OFF only when manually debugging an individual shot.)*
- **Saved Character (`Jay_Anime`):** Update/save the vibrant cute-anime-expression pixel sheet as **`Jay_Anime`** inside `Gemini Flow Creations` → `Characters` **before** generating Ep 04 v4.1 / Ep 05 shots (`+` → `Select project` → `Gemini Flow Creations` → `Characters` → `Jay_Anime` → `Add to prompt`).
- **Keyframes first (`0` credits):** `Mode: Image` → `Nano Banana 3` → `9:16 Stories` → `x1` (`2K` download). Generate and **inspect ALL `Start`/`End` frames visually before spending video credits** (regenerate bad frames at `0 cr`).
- **Hard Creative Locks (include in every Flow Brief):**
  - `Jay_Anime` lock (dark-brown skin `#6E4229`/`#4A2918`/`#8C5A3B`, cornrows, eyebrow slit, silver chains, cute shoujo-comedy acting, **NO `"pale"`**).
  - Crisp 16-bit SNES pixel art, bold `#12102B` outlines, flat 2–3 tone cel shading, visible square pixels (NO smooth vector/g-pen).
  - Vibrant Japanese palette (`#12102B`, `#1D1842`, `#0E1F38`, `#FF78B7`, `#FFD043`, `#3FE8FF`, `#5CF2B0`, `#FF4D6D`, `#B388FF`).
  - Clean uncluttered upper third (`y: 0–145` on `270x480`), **NO** blurry smoke/fog/mist, **NO** burned-in text/UI, **NO** explicit anatomy.
- **Veo 3.1 Lite Credit-Saving Checklist *(cherry-picked from `Square-Zero-Labs`)*:**
  1. Strict handoff order: character sheet (`Jay_Anime`) → approved `Start`/`End` scene stills (`0 cr`) → video prompt (`10 cr/shot`, `Frames`, `9:16`, `720p · 8s`, `x1`).
  2. One dominant physical action + locked camera per shot (avoid stacking 3+ camera moves that cause morphing/smoke).
  3. Name concrete physical verbs + material/foley cues for native audio; never waste credits regenerating when a tight trim or `2f` flash rescues the usable first `4–5s`.
  4. Check `Account details` balance after batch; never batch-regenerate blindly on error.
- **Dynamic `N`-clip Remotion ingest:** Download all `720p Original size` `.mp4` clips to `assets/flow_raw/` and pace `N` (`3–5`) clips dynamically across `15.0s / 360f` @ `24fps`.

## 2. Ingest, Trim & Watermark Cleanup
- Always extract `4x4` contact sheets (`fps=2,scale=270:480,tile=4x4`) + run `ffprobe` & `volumedetect` before trimming.
- Trim strictly **before** AI smoke/morph/glitch frames (e.g., speed-ramp via `setpts=(PTS-STARTPTS)/<mult>,fps=24`, NO `minterpolate`; split around mid-clip glitches with a `2f` white flash).
- **Parallel diamond watermark removal (`gwr.mjs`, repo-relative local Windows X1407CA default):** do **NOT** pass `--quiet` (invalid flag — use `--json` redirected to log file!). Run 4 parallel Node workers (`~1m34s` for `324f` on X1407CA):
  `node tools\gemini-watermark-remover\node_modules\@pilio\gemini-watermark-remover\bin\gwr.mjs remove <raw_dir> --out-dir <clean_dir> --overwrite --json`
- **Post-GWR audit:** Check `[1136:1184, 576:624]` outliers (patch any missed dark-bg diamond from neighbor clean frame / local background median). Scrub tiny `Veo` corner text at `[1250:1276, 678:718]` (720×1280) via local median or adjacent floor-tile copy.
- **Pixelize:** `.\.venv\Scripts\python.exe scripts\pixelize_video.py --input <clean.mp4> --out-dir assets\flow_pixel --width 270 --height 480 --fps 24 --max-colors 64 --bloom` (explicitly pass `--max-colors 64`; `--bloom` alone defaults to `80`).
- Save exact Shot 1 Frame 0 to `assets/flow_pixel/<ep>_shot1_frame0.png` and mirror to `engine/public/<ep>/`.

## 3. Audio, Remotion, Validate & Render (PS 5.1, Local Windows X1407CA Defaults)
- Audio: `48000 Hz` stereo, `synth_audio.py` `58.27 Hz` drone + synced cues + speed-matched trimmed Flow foley (`atrim`, `setpts`, `atempo`). Master via `synth_audio.py` mastering helper to **`-14.0 LUFS`**, **`LRA 1.5–2.5 LU`**, **`TP <= -1.5 dBFS`**, **`200–2500 Hz` mid-band `-21..-22 dBFS`**, `alimiter=limit=0.80:level=false` (keep subtle filtered bed under muffle beats — no dead-air dips `< -35 dB` outside `<= 0.2s` intentional hits).
- **Transition audio rule *(from `iart-ai/soundtrack`)*:** Mark normal cuts with harmony/chord swaps (`+3–5 dB`) rather than jarring `+7–10 dB` volume jumps; reserve sharp drops strictly for intentional comedy/cliff stings.
- `validate.py` hygiene: NO `@remotion/motion-blur`, NO `scale(...)` (use integer `width`/`height` + `left`/`top` crop for punch-ins and integer `fontSize` steps for pop-ins), NO non-90° `rotate(...)`, NO HUD clutter. Final MP4 gate checks `blackdetect`, `silencedetect`, A/V drift `<= 1f`, `TP <= -1.0 dBFS`, and `faststart`.
- Typecheck + validate + render + encode (PowerShell 5.1, `;` not `&&`, run from repo root so repo-relative `.cache\npm` resolves cleanly):
  - `.\.venv\Scripts\python.exe scripts\validate.py --ep <ep>`
  - `$env:npm_config_cache = (Resolve-Path ".cache\npm").Path; Push-Location engine; npx.cmd tsc --noEmit; npx.cmd remotion render <CompId> <seq_dir> --sequence --image-format=png --concurrency=2; Pop-Location`
  - `.\.venv\Scripts\python.exe scripts\validate.py --ep <ep> --seq-dir <seq_dir> --mp4 <final.mp4>`
  - `ffmpeg -y -framerate 24 -start_number 0 -i <pat> -i <mix.wav> -vf "scale=1080:1920:flags=neighbor,format=yuv420p" -c:v libx264 -preset medium -crf 14 -pix_fmt yuv420p -c:a aac -b:a 192k -ar 48000 -ac 2 -shortest -movflags +faststart <final.mp4>` (`-crf 16` only if `>30 MB`).
- QA gate: `build_qa.py --mode keyframes --from-mp4 <final.mp4> --native 270x480 --frames "<8 indices>"` (also generates `_safe_qa.png` with IG UI overlay + caption contrast `WARN` check) + inspect transition strip + check `LOOP_MAE` (`f000` vs last frame) + measure `0.0–1.6s` & full mid-band (`200–2500 Hz`) directly from final MP4.

## 4. Science & Packaging Fixes
- If `pubmed_database` lacks `scripts/pubmed_api.py` or `uv`, verify every PMID directly against `pubmed.ncbi.nlm.nih.gov` via `search_web` (do NOT curl/wget NCBI E-utilities). Record plain **non-URL** PMIDs in `upload.md` Pinned Comment with separated YT `TITLE:` and `DESCRIPTION:`.
- If `image-generator` returns `HTTP 503`, fall back to verified local plates (e.g., `ep03_shot5_brain_eye_plate_v2.png` + `4x` supersampled edits); quantize dark-outfit Jay plates with `FASTOCTREE` (`64c`), not `MAXCOVERAGE` (avoids camo blotching).
- Deliver QA + honest report (`< 8.0/10`) to `02_outbox_qa\`, final MP4 + `4:5` cover (exact **`1080x1350`**, NOT `4x 270x337 = 1080x1348`) + `upload.md` to `03_finals\`, update both `TRACKER.md` files, and delete heavy `tmp/<ep>*` dumps afterward.
