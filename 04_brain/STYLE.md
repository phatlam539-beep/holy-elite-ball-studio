# Holy Elite Ball — Style & Production Lock (v4.1 — Cute-Anime Acting + Vibrant JP Palette)

Single source of truth for visual identity, pacing, captions, audio, and prompt guardrails. Read this **before** drafting any script, Flow/Nano Banana prompt, or Remotion composition. *(Where v4.1 overrides older v3.x lines in `AGENTS.md`, this file wins.)*

## 1. Protagonist Lock — `Jay_Anime` (Cute-Anime / Shoujo-Comedy Acting)
- **Skin tone & identity lock:** Young Black man, warm **dark-brown skin** (`#6E4229` mid / `#4A2918` shadow / `#8C5A3B` highlight), neat short cornrow braids, left eyebrow slit, small silver stud earrings, layered silver chains — keep consistent across every Flow clip, Nano Banana anchor plate, and close-up.
- **Hard prompt ban:** NEVER use `"pale"`, `"fair"`, `"light-skinned"`, `"flushed white"`, or `"ghostly pale"` in any Jay prompt. Describe strain/dizziness via **dark-brown sweat sheen, clenched brow, tense neck veins, widened eyes, dark indigo vignette**, or **subtle cool shadow contrast** — never lightening skin tone.
- **Cute-Anime Acting (`v4.1`):** Push facial expressions toward super expressive, cute anime-girl / shoujo-comedy acting while keeping Jay's identity intact:
  - Big expressive eyes with crisp **multi-dot hard 2-tone cel catchlights**.
  - Joy/bliss: happy sparkling crescent/starry eyes (`>w<` / `≧▽≦` vibe), bouncy tilted-head joy, **diagonal rosy-pink blush hatch marks (`///`)** on dark-brown cheeks.
  - Strain/grumpiness/shock: puffed-cheek pouts, squiggly `w` mouth, shimmering teary anime shock eyes.
  - Floating manga pixel emotes: `💢`, `✦`, `♡`, `♪`, `💦`, `!!`.
- **16-Bit SNES Pixel Crispness:** Bold `#12102B` / `#090C14` pixel outlines, flat 2–3 tone cel shading, visible square pixels — **NO** smooth vector or variable g-pen lineart so `pixelize_video.py --max-colors 64` stays razor-sharp.
- **Flow Character Reminder:** Save and select the updated vibrant cute-anime pixel **`Jay_Anime`** character sheet inside Flow (`Gemini Flow Creations` -> `Characters`) **before** generating Ep 04 v4.1 / Ep 05 shots.

## 2. Vibrant Japanese Retro Anime Palette (No Dead Monochrome Navy)
Replace muddy/flat black shadows with rich Japanese cel-shaded shadows and saturated accents:
- **Base shadows / voids:** Deep Indigo-Violet `#12102B` · Indigo Mid-Shadow `#1D1842` · Midnight Teal `#0E1F38` (outline ink `#090C14` / `#12102B`).
- **Saturated JP accents:**
  - **Sakura Pink `#FF78B7`** — blush hatches, brain/relief blooms, cute sparks.
  - **Festival Gold `#FFD043`** — hooks, ascension rays, nerve pulses.
  - **Electric Cyan `#3FE8FF`** — cool bliss, sweat/tears, water/calm waves.
  - **Matcha Mint `#5CF2B0`** — fresh energy, healthy ticks, payoff clicks.
  - **Vermilion Coral `#FF4D6D`** — danger, shock impacts, anger vein.
  - **Soft Lilac `#B388FF`** — magical/anime transition accents.
- **Backdrops & Anatomy Cutaways:** Use bright expressive reaction backdrops behind Jay (sakura-gold-cyan sparkle bursts on relief; vivid indigo-magenta-cyan speed lines on panic). Keep anatomy cutaways clean and readable (**NO noisy mecha clutter**): jewel-toned glowing organs over `#12102B` indigo filled with slow low-contrast `AmbientBioParticles2D` (zero dead black voids).

## 3. Format, Pacing & Anime Editing Grammar (v4.1 — Canvas 2D Only, NO WebGL)
- **Target runtime:** **`13–15s`** tight replay loop (`270x480` native @ `24fps` -> `4x` nearest-neighbor `1080x1920`, CPU `libx264 -crf 14 -pix_fmt yuv420p`, `48000 Hz` stereo AAC `192k`, `-movflags +faststart`).
- **Frame-0 hook:** Physical action + audible transient inside `0.0–0.5s` — zero dead frames, zero title-card intros.
- **Banned transition:** **`WarpTunnelCanvas` is RETIRED/BANNED**. Use hard cuts, match cuts, anatomical dive zooms, camera jolts, **diagonal manga-panel wipes / quick shutter flashes** (`AnimeTransitionWipe.tsx`), or Bayer iris loops.
- **Limited-animation timing:** `anticipation -> snappy 2f pop -> crisp hold`. No static holds `> 1.5s`; introduce visible motion or beat change every `1.0–1.5s` max.
- **Impact grammar (integer pixel-snapped):** `1–2f` B/W or vermilion-gold anime impact frames + radial *shūchūsen* (`集中線`) speedlines clipped strictly **below `y=145`** + optional `1–2px` integer micro-shake (`PixelImpactFrame.tsx`).
- **100% full-bleed artwork:** Zero HUD clocks, zero `DEBT`/`HOUR` bars, zero bordered headline boxes, zero split-screens.
- **Scale anchor (Save engine):** Include **1 plain-English, PMID-backed scale-anchor comparison** per episode (e.g., `"PRESSURE ≈ HEAVY SQUAT"` style concrete analogy) to drive IG Saves alongside Sends.
- **Seamless loop:** Final frame resolves cleanly back into `f000` (verify `LOOP_MAE`).

## 4. IG Reels `1080x1920` Safe Zones (`270x480` Native) & Callout Pills
- **Top excluded:** `0–220 px` (`y: 0–55`) · **Bottom excluded:** `1500–1920 px` (`y: 375–480`).
- **Right excluded:** `930–1080 px` (`x: 232–270`) · **Left margin:** `0–64 px` (`x: 0–16`).
- **Caption anchor zone (upper third, safe):** `y: 288–560 px` (`y: 72–140` native, cleared inside `x: 18..224, y: 65..145`).
- **Organ callout pills (`PixelPillCallout.tsx`):** Dark-indigo pill backing (`rgba(18,16,43,0.90)` + `1px` accent rim) + thin white-core leader line, clamped strictly inside **`x: 18..224`** (never let bright glow erase text or push labels into the left/right rail).

## 5. Captions — `Silkscreen-Bold` & Katakana SFX Spec
- **Font:** `Silkscreen-Bold.ttf`, integer coords only, `#090C14` / `#12102B` 4-dir outline + `1px` hard drop shadow (zero blur).
- **Copy rule:** `3–6` plain-English words/beat — 0% textbook jargon on screen (jargon, variability, medical cautions, and **verified PubMed PMIDs** go strictly in `upload.md` Pinned Comment).
- **Pop-in:** Frame-0 hook stays full `baseSize` (`13px` native); beats **after `f000`** snap across 3 frames via integer `fontSize` squash-stretch (`0.80 -> 1.15 -> 1.0`, zero fractional CSS `scale()`).
- **Keyword color coding (max 1 highlighted keyword/beat):** Base `#F5F7FA` · Threat/strain `#FF4D6D` · Biology/nerve `#3FE8FF` or `#FFD043` · Relief/bliss `#FF78B7` or `#5CF2B0` · Anime accent `#B388FF`.
- **Katakana SFX stamps:** Crisp `キラッ`, `ドキドキ`, `ゴゴゴ`, `ふわ〜`, `ガーン`, `ドン!!` tucked inside safe accent zones (`x: 18..224, y: 65..145`), clear of caption letters.

## 6. Emotion-Synced Audio (Ref-Measured v4.1 Mastering Targets)
- **Zero 8-bit chiptune** (retired).
- **Mastering targets (measured on final MP4, `48000 Hz` stereo AAC `192k`):**
  - Integrated loudness: **`-14.0 LUFS`** (`±0.5 LU`) · **LRA: `1.5–2.5 LU`** · **True Peak: `<= -1.5 dBFS`** (hard fail gate `<= -1.0 dBFS`).
  - Phone-speaker mid-band (`200–2500 Hz`): **`-21..-22 dBFS` RMS** (both hook `0.0–1.6s` and body average) via bus compression + `alimiter=limit=0.80:level=false`.
  - **Dead-air guard:** No silence dips **`< -35 dB`** outside brief intentional cliff/comedy beats **`<= 0.2s`**. Keep a subtle filtered bed under muffle sections so playback never drops dead.
- **Cue choreography:** `0.0–0.5s` physical hook transient -> low-pass pressure rumble / heartbeat pulse -> brief silence dip (`<= 0.2s`) -> harmonic chord-swap (`+3–5 dB`, never accidental `+7–10 dB` jump-scare on normal cuts) -> warm exhale + chime release over tamed Flow native foley.
- Always remind Phat to run final color & speaker verification on **iPad Pro M5 / iPhone** (never trust X1407CA 45% NTSC laptop screen).

## PART C: LEARNED CORRECTIONS
- Frame-0 hook caption stays at full `baseSize` (`13px` on `270x480`) — apply 3-frame squash-stretch pop-in (`0.80 -> 1.15 -> 1.0` integer `fontSize`) only to beats after `f000`.
- Anchor inline organ leader lines strictly at label right edge (`lx + len*6.4 + 4`), never `lx`, so colored lines never strike through text.
- Keep Flow captions inside `x: 18–224, y: 65–145` (native), clear of glowing bulb halos / shock-spike crowns / ECG peaks, and clamp impact FX / speedlines strictly **below `y=145`** (or add subtle dark scrim under bright flash captions).
- Enforce panic/shock end frames free of leftover bliss sparkles, with dimmed practical light and dark indigo stepped outer vignette for sudden contrast cuts.
- Quantize matte dark-outfit Jay portraits with `FASTOCTREE` (`64c`), not `MAXCOVERAGE`, to preserve dark outfits/hoodies and crisp silver chains.
- Measure final MP4 `0.0–1.6s` and full-clip mid-band (`200–2500 Hz`) plus `ebur128` using `alimiter=limit=0.80:level=false` (`TP <= -1.5 dBFS`, zero clipping, `-14.0 LUFS` target).
- Reject `Veo` frames with late grey smoke (`>= 5.0s`) or mid-clip dark triangle flashes (`~2.5s`) via tight trims and `2f` white flash cuts; never keep `WarpTunnelCanvas` or static PNG paste seams.
