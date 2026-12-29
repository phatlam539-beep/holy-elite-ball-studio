# Holy Elite Ball — Style & Production Lock (v4.2 — True Anime Edition)

Single source of truth for visual identity, pacing, dynamic anime backgrounds, camera grammar, captions, manga SFX, audio mastering, and prompt guardrails. Read this **before** drafting any script, Flow/Nano Banana prompt, or Remotion composition. *(Where v4.2 overrides older v3.x/v4.1 lines in `AGENTS.md`, this file wins. Legacy `ep01`–`ep05` remain locked under their original rules.)*

## 1. Protagonist Lock — `Jay_Anime` (Cute-Anime / Shoujo-Comedy Acting)
- **Skin tone & identity lock:** Young Black man, warm **dark-brown skin** (`#6E4229` mid / `#4A2918` shadow / `#8C5A3B` highlight), neat short cornrow braids, left eyebrow slit, small silver stud earrings, layered silver chains — keep consistent across every Flow clip, Nano Banana anchor plate, and close-up.
- **Hard prompt ban:** NEVER use `"pale"`, `"fair"`, `"light-skinned"`, `"flushed white"`, or `"ghostly pale"` in any Jay prompt. Describe strain/dizziness via **dark-brown sweat sheen, clenched brow, tense neck veins, widened eyes, dark indigo vignette**, or **subtle cool shadow contrast** — never lightening skin tone.
- **Cute-Anime Acting:** Push facial expressions toward super expressive, cute anime-girl / shoujo-comedy acting while keeping Jay's identity intact:
  - Big expressive eyes with crisp **multi-dot hard 2-tone cel catchlights**.
  - Joy/bliss: sparkling crescent/starry eyes (`>w<` / `≧▽≦` vibe), bouncy tilted-head joy, **diagonal rosy-pink blush hatch marks (`///`)** on dark-brown cheeks.
  - Strain/grumpiness/shock: puffed-cheek pouts, squiggly `w` mouth, shimmering teary anime shock eyes.
  - Floating manga pixel emotes: `💢`, `✦`, `♡`, `♪`, `💦`, `!!`.
- **16-Bit SNES Pixel Crispness:** Bold `#12102B` / `#090C14` pixel outlines, flat 2–3 tone cel shading, visible square pixels — **NO** smooth vector or variable g-pen lineart so `pixelize_video.py --max-colors 64` stays razor-sharp.

## 2. Dynamic Japanese Anime Backdrop System (NO Monotonous Dark `#12102B`!)
Ep 05 felt too much like a dark-mode infographic because `#12102B` sat behind everything. **Ep 06+ MUST switch emotional backdrop mood at least 3 times per episode** using `AnimeBackdrop2D.tsx` (pure Canvas 2D, integer pixel-snapped, zero WebGL, zero blur):
- **`sunburstPop`** — Rotating alternating **Festival Gold `#FFD043` / Warm Cream `#FFF9E6`** (or Sakura/Peach) anime rays (*Nichijou* / *Cells at Work!* reveal & hype!).
- **`shoujoSparkle`** — Bright **Sakura Pink `#FF78B7` / Blush `#FFD6EA` / Cream `#FFF9E6`** gradient band + drifting Bayer halftone stars & bokeh (bliss, "aha!", reward beats).
- **`screentoneHalftone`** — Classic **manga diagonal dot halftone** gradient in either bright sky-cyan (`#D6FAFF` / `#3FE8FF`) or indigo-magenta (`#1D1842` / `#FF78B7`) — clean reaction & cutaway ground.
- **`speedStripes`** — Sweeping high-energy diagonal graphic bands in vibrant electric cyan / gold / cream (ATP surge, blood rush, caffeine/creatine hype).
- **`shockLightning`** — High-contrast **Indigo `#12102B` / Vermilion `#FF4D6D` / Electric Cyan `#3FE8FF`** jagged manga lightning bolts + stepped halftone corners (comedic dread, twist, `ガーン!!`).
- **`bioCutaway`** — Rich layered midnight-teal `#0E1F38` / indigo `#1D1842` graded depth field + slow low-contrast `AmbientBioParticles2D` for clean jewel-toned organ cutaways (never flat dead `#12102B` void).
- **Palette Anchors (unchanged core):** Ink `#090C14` · Indigo `#12102B` / `#1D1842` · Teal `#0E1F38` · Sakura `#FF78B7` · Gold `#FFD043` · Cyan `#3FE8FF` · Matcha `#5CF2B0` · Vermilion `#FF4D6D` · Lilac `#B388FF` · Cream Flash `#FFF9E6` · Crisp White `#F5F7FA`.

## 3. Format, Runtime, Camera Grammar & Editing (v4.2 — Canvas 2D Only, NO WebGL)
- **Target runtime (Ep 06+):** **`20–24s`** (recommended **`21–24s`**, i.e., `504–576f @ 24fps`; hard gate `20.0–26.0s` on `ep06+`; legacy `ep01–ep05` remain locked at `15–18s`). Export: `270x480` native -> `4x` nearest-neighbor `1080x1920`, CPU `libx264 -crf 14 -pix_fmt yuv420p`, `48000 Hz` stereo AAC `192k`, `-movflags +faststart`.
- **Frame-0 hook:** Physical action + audible transient inside `0.0–0.5s` — zero dead frames, zero title-card intros.
- **Camera variety (`AnimeCamera2D.tsx` — zero static centered framing!):** Every shot MUST declare an intentional framing or move using **integer pixel crops & offsets only** (NO fractional CSS `scale()`, NO non-90° CSS `rotate()`):
  - `wide` · `medium` · `mcu` (tighter torso/face) · `ecu` (extreme close-up punch-in) · `offCenterL` / `offCenterR` (rule-of-thirds room for giant Katakana SFX) · `panLR` / `panRL` / `tiltUp` / `tiltDown` (stepped integer slide/whip-pan) · `zoomPunch` (damped `+12..0px` crop bounce + `3px -> 1px` integer shake).
- **Banned transition:** **`WarpTunnelCanvas` is RETIRED/BANNED**. Use `AnimeTransitionWipe` (`mangaDiagonal`, `shutterFlash`, `petalBurst`, `whipRibbon`), `PixelImpactFrame` (`1–2f` cream/indigo manga flash + radial *shūchūsen*), and `matchCutLoop` (fast 6f 4x4 Bayer cross-dither to `f000`).
- **Limited-animation timing:** `anticipation -> snappy 2f pop -> crisp hold`. No static holds `> 1.5s`; introduce visible motion, camera change, backdrop flip, or beat change every `1.0–1.5s` max.
- **100% full-bleed artwork:** Zero HUD clocks, zero `DEBT`/`HOUR` bars, zero split-screens, zero bordered dashboard boxes.
- **Scale anchor (Save engine):** Include **1 plain-English, PMID-backed scale-anchor comparison** per episode (`≈`) to drive IG Saves alongside Sends.
- **Seamless loop:** Final shot resolves via 6f Bayer cross-dither directly into `f000` (verify `LOOP_MAE < 2.0`).

## 4. IG Reels `1080x1920` Safe Zones (`270x480` Native) & Callout Pills
- **Top excluded:** `0–220 px` (`y: 0–55`) · **Bottom excluded:** `1500–1920 px` (`y: 375–480`).
- **Right excluded:** `930–1080 px` (`x: 232–270`) · **Left margin:** `0–64 px` (`x: 0–16`).
- **Caption anchor zone (upper third, safe):** `y: 288–560 px` (`y: 72–140` native, cleared inside `x: 18..224, y: 65..145`).
- **Organ callout pills (`PixelPillCallout.tsx`):** High-contrast pill backing + thin white-core leader line anchored strictly at pill edge (never striking through text!), clamped inside **`x: 18..224`**.

## 5. Adaptive Polarity Captions & Giant Manga Katakana SFX
- **Caption font:** `Silkscreen-Bold.ttf`, integer coords only, zero blur.
- **Copy rule:** `3–6` plain-English words/beat — 0% textbook jargon on screen (jargon, variability, medical cautions, and **verified PubMed PMIDs** go strictly in `upload.md` Pinned Comment).
- **Adaptive Polarity (`polarity: "darkBg" | "brightBg"` — `>= 4.5:1` contrast guaranteed!):**
  - On **dark backdrops** (`bioCutaway`, `shockLightning`, dark Flow plates): crisp `#F5F7FA` white text + single saturated accent keyword + 8-dir `#090C14` ink outline + `1px` hard drop shadow (optional subtle borderless top gradient scrim).
  - On **bright backdrops** (`sunburstPop`, `shoujoSparkle`, bright cyan halftone): **bold `#090C14` ink text** inside a crisp angled/flat comic cream-gold pill band (`#FFF9E6` / `#FFD043`) OR heavy 8-dir `#FFF9E6` outer halo + `#090C14` ink core so white text NEVER washes out on bright sunburst rays!
- **Pop-in:** Frame-0 hook stays full `baseSize` (`13px` native); beats **after `f000`** snap across 3 frames via integer `fontSize` squash-stretch (`0.80 -> 1.15 -> 1.0`, zero fractional CSS `scale()`).
- **Giant Manga Katakana SFX (`MangaSfxStamp.tsx` — NO shy `10px` stamps!):**
  - Scale presets (native `270x480` -> `4x` final): `sm` (`14px` -> `56px`), `md` (`20px` -> `80px`), `lg` (`28px` -> `112px`), `titan` (`36px` -> `144px`).
  - **3-layer comic render:** bold `#090C14` ink casing + contrasting mid-rim (`#FFF9E6` or `#FFD043`) + saturated fill + hard pixel drop shadow.
  - **Expressive placement:** stepped diagonal per-glyph stack (`stepX`/`stepY` integer pixels — JoJo/*Nichijou* comic energy with ZERO non-90° CSS `rotate()`!), 2f integer slam-in, optional `±1–2px` tension jitter (`ゴゴゴ`, `ガーン!!`).
  - Use **`offCenterL` / `offCenterR`** camera framing so giant SFX sit confidently beside Jay without obstructing his eyes or the caption!

## 6. Upgraded Audio Pipeline (v4.2 — Polished FluidSynth + Real CC0 Anime SFX)
- **Zero 8-bit chiptune** (retired).
- **FluidSynth Studio Polish (`scripts/midi_synth.py`):**
  - Render from `MuseScore_General.sf2` (MIT) with internal dry metallic reverb/chorus **disabled** (`-o synth.reverb.active=0 -o synth.chorus.active=0`).
  - Post-process with deterministic **studio plate/hall convolution reverb** (FFmpeg `afir`), **de-box EQ** (`260 Hz` `-2.5 dB`, `110 Hz` `+1.2 dB`, `3.2 kHz` `+1.8 dB`, `8.5 kHz` `+1.2 dB`), **gentle stereo widening**, and **subtle analog `tanh` glue saturation** so scores sound like warm anime OSTs instead of flat GM MIDI!
- **Real CC0 Anime SFX (`assets/sfx/anime_cc0/` + `scripts/anime_sfx.py`):**
  - Verified **CC0 1.0 / Public Domain** samples (provenance in `assets/sfx/anime_cc0/LICENSE_CC0.md`) mapped directly to `04_brain/anime_edit_dna.json` `sfx_cue_map` (`don`, `gaan`, `kiran`, `hyoshigi`, `whoosh`, `slash`, `sparkle`, `plop`, `shatter`, `sting`, `pop`), aligned `0f` or `-1f` (`-42 ms` early) to visual cuts, with deterministic procedural fallback.
- **Mastering targets (measured on final MP4, `48000 Hz` stereo AAC `192k`):**
  - Integrated loudness: **`-14.0 LUFS`** (`±0.5 LU`) · **LRA: `1.5–3.0 LU`** · **True Peak: `<= -1.5 dBFS`** (hard fail gate `<= -1.5 dBFS`).
  - Phone-speaker mid-band (`200–2500 Hz`): **`-23.5..-19.5 dBFS` RMS** (target `-21..-22 dBFS`).
  - **Dead-air guard:** No silence dips **`< -35 dB`** outside brief intentional cliff/comedy beats **`<= 0.2s`**. Keep a subtle filtered bed under muffle sections.
- **Device Reminder:** Final color & speaker check on **iPad Pro M5 / iPhone** (never trust X1407CA 45% NTSC screen).

## PART C: LEARNED CORRECTIONS
- Frame-0 hook caption stays at full `baseSize` (`13px` on `270x480`) — apply 3-frame integer squash-stretch only to beats after `f000`.
- Anchor inline organ leader lines strictly at pill outer edge, never crossing text.
- Never hold static `#12102B` dark background across an entire episode — switch bright sunburst/sparkle/halftone backdrops at least 3× in `ep06+` and use `polarity="brightBg"` so contrast stays `>= 4.5:1`.
- Never use shy `10px` Katakana stamps — use `MangaSfxStamp` (`md`/`lg`/`titan`, stepped diagonal glyphs, 3-layer ink/rim/fill).
- Quantize matte dark-outfit Jay portraits with `FASTOCTREE` (`64c`), not `MAXCOVERAGE`.
- Reject `Veo` frames with late grey smoke (`>= 5.0s`) or mid-clip dark triangle flashes (`~2.5s`) via tight trims and `2f` flash cuts; never keep `WarpTunnelCanvas`.
- Keep `ep04`/`ep05` compositions and finals untouched; gate v4.2 runtime/backdrop/camera checks strictly to `ep06+`.
