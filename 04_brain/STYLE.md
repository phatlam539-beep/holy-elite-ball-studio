# Holy Elite Ball — Style & Production Lock (v3.3)

Single source of truth for visual identity, pacing, captions, audio, and prompt guardrails. Read this **before** drafting any script, Flow/Nano Banana prompt, or Remotion composition. *(Where v3.3 overrides older v3.0 lines in `AGENTS.md`, this file wins.)*

## 1. Protagonist Lock — Jay
- **Skin tone lock:** Warm **dark-brown skin** (`#6E4229` mid / `#4A2918` shadow / `#8C5A3B` highlight) — keep consistent across every Flow clip, Nano Banana anchor plate, and close-up.
- **Hard prompt ban:** NEVER use `"pale"`, `"fair"`, `"light-skinned"`, `"flushed white"`, or `"ghostly pale"` in any Jay prompt. Describe strain/dizziness via **dark-brown sweat sheen, clenched brow, tense neck veins, widened eyes, dark vignette**, or **subtle cool shadow contrast** — never lightening skin tone.

## 2. Format, Pacing & Motion Rules (v3.3)
- **Target runtime:** **`13–15s`** tight replay loop (`270x480` native @ `24fps` -> `4x` nearest-neighbor `1080x1920`, `libx264 -crf 14 -pix_fmt yuv420p`, `48000 Hz` stereo AAC `192k`, `-movflags +faststart`).
- **Frame-0 hook:** Physical action + audible transient inside the first `0.0–0.5s` — zero dead frames, zero title-card intros.
- **Banned transition:** **`WarpTunnelCanvas` is RETIRED/BANNED** in new v3.3+ episodes. Use hard cuts, match cuts, anatomical dive zooms, camera jolts, or iris/blink transitions instead.
- **No static holds > `1.5s`:** Every shot must carry continuous visible motion (Flow I2V, breathing/shiver cycle, particle flow, pulse wave, or camera pan/zoom). Cut or introduce a kinetic beat change every `1.0–1.5s` max.
- **100% full-bleed artwork:** Zero HUD, zero clocks, zero `DEBT`/`HOUR` bars, zero arrows, zero bordered boxes, zero split-screens.
- **Seamless loop:** Final frame resolves cleanly back into `f000` (check `LOOP_MAE`).

## 3. IG Reels `1080x1920` Safe Zones (and `270x480` Native Equivalents)
Keep **all captions and critical focal elements** out of platform UI overlays:
- **Top excluded:** `0–220 px` (`y: 0–55` on `270x480`) — Reels header / status bar.
- **Bottom excluded:** `1500–1920 px` (`y: 375–480` on `270x480`) — caption, audio ticker, progress bar.
- **Right excluded:** `930–1080 px` (`x: 232–270` on `270x480`) — like/comment/share rail.
- **Left margin:** `0–64 px` (`x: 0–16` on `270x480`).
- **Caption anchor zone (upper third, safe):** `y: 288–560 px` (`y: 72–140` on `270x480`), centered with horizontal padding clear of right rail.

## 4. Captions — `Silkscreen-Bold` Kinetic Spec
- **Font:** `Silkscreen-Bold.ttf` (`assets/fonts/Silkscreen-Bold.ttf`), integer coordinates only, dark outline + `1px` hard drop shadow (zero blur).
- **Copy rule:** `3–6` plain-English words per beat — 0% textbook jargon on screen (jargon, physiology caveats, and **verified PubMed PMIDs** go strictly in `upload.md` Pinned Comment).
- **Pop-in animation:** **`1.4x` punch pop-in** snapped across `2–3` frames (`1.4 -> 1.0`, integer scale/size step — zero mushy easing or fractional sub-pixel blur on pixel layers).
- **Keyword color coding:**
  - Base text: Crisp off-white (`#F5F7FA`)
  - Threat / strain / drop / pain / dizziness: Warm coral-red (`#FF4D5A`)
  - Biology / nerve / organ / signal: Electric cyan (`#3FE0FF`) or amber-gold (`#FFC857`)
  - Relief / payoff / mechanism click: Mint-emerald (`#4EF0A5`)
- Limit to **1 highlighted keyword** per caption beat so the eye locks immediately.

## 5. Emotion-Synced Audio
- **Zero 8-bit chiptune** (retired).
- **Bed:** Cinematic ambient sub-bass drone (`55–65 Hz`) + subtle pad at `-14 dB` glue bed, dynamically ducked around hook hits and relief moments.
- **Sync cues to physical emotion:**
  - `0.0–0.5s` hook: physical transient / impact foley before the bed swells.
  - Rising strain / drop: low-pass pressure rumble, tight heartbeat pulse, rising tension harmonic.
  - Cliff / black-out moment: brief silence gap (`150–300 ms`) or muffled underwater filter drop.
  - Relief / realization: exhale wash + warm maj9/chime release blended over tamed Flow native foley (`48000 Hz` stereo).
- Always remind Phat to run final color & speaker verification on **iPad Pro M5 / iPhone** (never trust X1407CA 45% NTSC laptop screen).

## PART C: LEARNED CORRECTIONS
- Frame-0 hook caption stays at full `baseSize` (`13px` on `270x480`) — apply 3-frame squash-stretch pop-in (`0.80 -> 1.15 -> 1.0` integer `fontSize`) only to beats after `f000`.
- Anchor inline organ leader lines strictly at label right edge (`lx + len*6.4 + 4`), never `lx`, so colored lines never strike through text.
- Keep Flow captions inside `x: 14–228, y: 65–145` (native) and clear of glowing bulb halos / shock-spike crowns / ECG peaks.
- Enforce panic/shock end frames free of leftover bliss sparkles, with dimmed practical light and dark stepped outer vignette for sudden contrast cuts.
- Quantize matte dark-outfit Jay portraits with `FASTOCTREE` (`64c`), not `MAXCOVERAGE`, to preserve dark outfits/hoodies and crisp silver chains.
- Measure final MP4 `0.0–1.6s` mid-band (`200–2500 Hz`) with `alimiter=limit=0.88:level=false` so phone-speaker hooks punch without clipping (`PEAK < -0.5 dBFS`).
- Reject `Veo` frames with late grey smoke (`>= 5.0s`) or mid-clip dark triangle flashes (`~2.5s`) via tight trims and `2f` white flash cuts; never keep `WarpTunnelCanvas` or static PNG paste seams.
