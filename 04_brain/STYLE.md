# Holy Elite Ball — Style & Production Lock (v4.4 — Raw Blunt Comedy, Outfit Rotation & Authentic Anime OST)

Single source of truth for visual identity, per-episode outfit rotation, prop continuity, blunt everyday comedy + real biology anchors, pacing, dynamic anime backgrounds, camera grammar, varied comic captions, manga SFX bounds, side-profile X-ray anatomy, authentic Japanese anime OST mastering, and prompt guardrails. Read this **before** drafting any script, Flow/Nano Banana prompt, or Remotion composition. *(Where v4.4 overrides older v3.x/v4.1/v4.2/v4.3 lines in `AGENTS.md`, this file wins. Legacy `ep01`–`ep06` remain locked under their original rules and must NOT be re-rendered.)*

## 1. Protagonist Lock — `Jay_Anime`, Outfit Rotation (`outfit_lock`) & Prop Continuity (`prop_lock`)
- **Identity Lock != Outfit Lock (v4.4 — `characters/jay_anime_profile.md`):** Preserve Jay's **identity** 100% — young Black man (~22), rich **dark-brown skin** (`#6E4229` mid / `#4A2918` shadow / `#8C5A3B` highlight), neat short cornrow braids with tiny silver beads, left eyebrow slit, small silver stud earrings — while **ROTATING Jay's outfit every episode** to match the setting (e.g., vermilion-red `#E63946` & white soccer kit for Ep 07, gym tank for lifting, streetwear tee for food, loungewear for sleep). Every `format_version >= "4.4"` episode **MUST** declare `outfit_lock` in `script.json` and verify it in `build_qa.py --mode props`.
- **Hard prompt ban:** NEVER use `"pale"`, `"fair"`, `"light-skinned"`, `"flushed white"`, or `"ghostly pale"` (for shock/dread use crisp vertical **blue-indigo forehead doom shadow lines** *over* `#6E4229` skin). NEVER prompt extreme cheek-balloon inflation or baked `✦` sparkles on sleeves/grass.
- **Raw Expressive Anime Acting (*Gintama* / *Grand Blue* / *Nichijou*):** Big expressive eyes with crisp multi-dot hard 2-tone cel catchlights, raw comedic agony grimaces, dot-eye freezes, dizzy `@ @` spirals, shimmering teary shock eyes, crisp sweat drops, floating soul/spirit gags.
- **Hero Prop Continuity Lock (`prop_lock`, Ep 07+):** Every recurring prop (soccer ball diameter + height, food, cup, organ hue) MUST declare exact shape + hex color in `script.json -> prop_lock` and pass a **side-by-side 0-credit Nano Banana contact sheet** (`build_qa.py --mode props`) **BEFORE spending any Veo credits**.
- **16-Bit SNES Pixel Crispness:** Bold `#12102B` / `#090C14` pixel outlines, flat 2–3 tone cel shading, visible square pixels — NO smooth vector or variable g-pen lineart so `pixelize_video.py --max-colors 64` stays razor-sharp.

## 1B. Raw Blunt Comedy & Real Science Anchors (v4.4 Pillar 1)
- **Zero Euphemistic Riddles:** Keep visuals 100% platform-safe (NO nudity, NO explicit genital closeups, NO blood/gore), **BUT** keep on-screen copy blunt, cheeky, everyday, and funny. Plain everyday body words (`BALLS`, `NUT SHOT`, `FART`, `POOP`) are **required** when relevant — never sanitize into confusing riddles like `"LOW HIT"` or `"THEY"`.
- **Mandatory Real Biology Anchors:** Every `v4.4` episode MUST display **`>= 2` punchy real science anchors** via `PixelPillCallout` (e.g., `KIDNEY ORIGIN`, `T10-L1 NERVE`, `SLOW C-FIBERS = 1s LAG`, `REFERRED PAIN`, `VAGUS NAUSEA`).
- **Full-Path Side-Profile X-Ray Anatomy:** For internal mechanisms, show a bold head-to-upper-thigh **side-profile medical-textbook X-ray** (*Cells at Work!* / *Dr. STONE* clarity) depicting the full uninterrupted organ path down to the **real destination** (e.g., golden orbs descending all the way to the bottom pelvic pouch `y ~ 385–415`, never stopping mid-belly!).

## 2. Dynamic Japanese Anime Backdrop System (NO Monotonous Dark `#12102B`!)
**Ep 07+ MUST switch emotional backdrop mood at least 3 times per episode** using `AnimeBackdrop2D.tsx` (pure Canvas 2D, integer pixel-snapped, zero WebGL, zero blur):
- **`sunburstPop`** — Rotating alternating Festival Gold `#FFD043` / Warm Cream `#FFF9E6` rays (*Nichijou* / *Cells at Work!* reveal & hype!).
- **`shoujoSparkle`** — Bright Sakura Pink `#FF78B7` / Blush `#FFD6EA` / Cream `#FFF9E6` + drifting Bayer halftone stars & bokeh.
- **`screentoneHalftone`** — Classic manga diagonal dot halftone gradient (bright sky-cyan `#D6FAFF`/`#3FE8FF` or indigo-magenta `#1D1842`/`#FF78B7`).
- **`speedStripes`** — Sweeping high-energy diagonal graphic bands in electric cyan / gold / cream.
- **`shockLightning`** — High-contrast Indigo `#12102B` / Vermilion `#FF4D6D` / Electric Cyan `#3FE8FF` jagged bolts.
- **`bioCutaway`** — Rich layered midnight-teal `#0E1F38` / indigo `#1D1842` depth field + restrained particles.
- **Side-Profile Anatomy Rule (v4.3 — D05):** Ban ambiguous symmetrical frontal organ diagrams and dark blood-clot-red globs. Mandate clear **side-profile silhouettes** (`anatomy_view: "side_profile"` in `script.json` — recognizable nose, lips, palate, airway) in friendly bright Japanese science-anime colors (coral/orange/amber/lime/cyan) readable in **1 second on mute**.

## 3. Format, Runtime, Camera Grammar & Crisp Anime Transitions (v4.3)
- **Target runtime (Ep 07+):** **`17.0–20.0s`** (soft default **`18.5s`**, i.e., `408–480f @ 24fps`; hard gate `16.0–24.0s` on `ep07+` — 20–24s allowed only when every beat has continuous action/sub-beats). Legacy `ep01–ep05` remain `15–18s`, `ep06` remains locked at `22s`.
- **Single-angle shot cap (v4.3 — D03):** Cap single static-angle shots at **`<= 3.2s`** (unless flagged `shock_hold: true` with animated jitter/emotes). Auto-trim trailing static freeze tails **`> 0.35s`** before final render (`validate.py` checks encoded MP4/seq for trailing freeze tails on `ep07+`).
- **Frame-0 hook:** Physical action + audible transient inside `0.0–0.5s` — zero dead frames, zero title-card intros.
- **Camera variety (`AnimeCamera2D.tsx`, integer pixels only):** `wide`, `medium`, `mcu`, `ecu`, `offCenterL`, `offCenterR`, `panLR`, `panRL`, `tiltUp`, `tiltDown`, `zoomPunch`. ZERO fractional CSS `scale()`, ZERO non-90° CSS `rotate()`.
- **Banned transitions (v4.3 — D08):** **`WarpTunnelCanvas`** AND **wavy rounded dashed-line wipes (`stepped_pixel_wave_4px_bands`)** are RETIRED/BANNED. Use only crisp Japanese anime transitions in `AnimeTransitionWipe.tsx`:
  - **`mangaDiagonalSlash`** — Razor-sharp diagonal katana slash tearing cleanly across the frame (zero waves, zero dashed center lines).
  - **`speedLineSweep`** — Radial ink/speed-line burst sweep.
  - **`panelTear`** — Hard-edged manga panel gutter tear with stepped solid ink borders.
  - **`shutterFlash`** — Crisp 2f warm cream/gold shutter flash + vertical speed-lines.
  - **`petalBurst`** — Sakura-petal & white-gold pixel burst whip-cut.
  - **`matchCutLoop`** — Fast 6f 4x4 Bayer cross-dither directly into `f000` (`LOOP_MAE < 2.0`).
  - *(Legacy `whipRibbon` stays typed only for Ep 06 compatibility and now renders a clean non-wavy diagonal graphic ribbon without white tear lines.)*
- **VFX Clarity & Impact Quality (v4.3 — D06):** Cap ambient particles/lightning to **`<= 20%` opacity/area** behind focal subjects or callouts. Ban soft/blurry paint-dot scatter flashes; enforce hard-edged vector-snapped pixel cream/ink/vermilion impact frames and clean whip-pan streaks without single-frame white tear lines.
- **100% full-bleed artwork:** Zero HUD clocks, zero `DEBT`/`HOUR` bars, zero split-screens, zero bordered dashboard boxes.

## 4. IG Reels `1080x1920` Safe Zones (`270x480` Native), Landmarks & Units
- **Top excluded:** `0–220 px` (`y: 0–55`) · **Bottom excluded:** `1500–1920 px` (`y: 375–480`).
- **Right excluded:** `930–1080 px` (`x: 232–270`) · **Left margin:** `0–64 px` (`x: 0–16`).
- **Safe overlay box:** `x: 18..224`, `y: 65..365` native. Caption upper-third band: `y: 72..140`.
- **No blind anchor coordinates (v4.3 — D04):** NEVER guess mouth, eye, or organ `(x, y)` coordinates. Inspect a coordinate grid sheet (`build_qa.py --mode grid`) generated directly from pixelized PNG frames BEFORE hardcoding `PixelPillCallout` leader targets or exhale/wind FX origins. When a caption claims a physical action (e.g., `"EXHALE TO KILL IT"`), show the **visual state payoff** (e.g., vapor visibly clearing out).
- **Face/Cut-In Exclusion (`face_bbox`, v4.3 — D02):** Declare per-shot `face_bbox` (`[x0, y0, x1, y1]`) or `safe_lane` in `script.json` and pass `excludeBoxes` to `MangaSfxStamp` / `PixelPillCallout` so SFX/stamps/emotes never cover eyes, mouths, tears, active cut-in bands, or clip screen edges.
- **Mandatory Units on Comparison Numbers (v4.3 — D07):** Every comparison number on screen MUST include a plain unit or short meaning word (e.g., **`305 MASS`**, **`99 g/mol`**, **`3X LIGHTER`**). NEVER display bare parenthetical digits like `(305)` or `(99)`.

## 5. Varied Comic Captions (`>= 3` Styles/Ep) & Giant Manga Katakana SFX
- **Caption font:** `Silkscreen-Bold.ttf`, integer coords only, zero blur, `3–6` plain-English words/beat, 0% textbook jargon.
- **Break RPG Dialogue-Box Monotony (v4.3 — D09):** Do NOT lock one rigid cream rectangle across the entire reel! `CinemaCaption.tsx` / `AnimeCaption` provide **5 distinct Japanese comic styles** (all maintaining **`>= 4.5:1`** contrast):
  - **`cleanOutline`** — Borderless bold high-contrast text with crisp 8-dir outline + hard drop shadow (great for hook/reveal/punchline).
  - **`ribbonSlant`** — Stepped angled comic ribbon strip (great for setup/energy beats).
  - **`mangaBox`** — Classic cream/ink manga panel caption box (sparingly, max 1–2 beats).
  - **`spikyShout`** — Jagged pixel burst shout bubble for climax/shock/punchline beats!
  - **`stampBar`** — Bold solid high-contrast horizontal accent strip with crisp ink trim.
  - **Ep 07+ gate:** Every episode MUST use **`>= 3` distinct `caption_style` values** across its beats.
- **Adaptive Polarity (`darkBg` / `brightBg`):** Keep `>= 4.5:1` contrast verified in `*_safe_qa.png`.
- **Pop-in:** Frame-0 hook stays full `baseSize` (`13px` native); beats after `f000` snap via 3f integer `fontSize` squash-stretch (`0.80 -> 1.15 -> 1.0`).
- **Giant Manga Katakana SFX (`MangaSfxStamp.tsx`):** `sm` (`14px`), `md` (`20px`), `lg` (`28px`), `titan` (`36px`), 3-layer ink/rim/fill, stepped diagonal glyphs, 2f slam-in, clamped strictly inside `x: 18..224, y: 65..365` with `excludeBoxes` collision nudging so nothing clips off-edge or overlaps Jay's face.

## 6. Authentic Japanese Anime Comedy OST Pipeline (v4.4 — see `04_brain/ANIME_AUDIO_BIBLE_v4_4.md`)
- **Zero 8-bit chiptune** AND **zero cheesy 90s sitcom / Flash-game GM beds** — **HARD-BANNED GM Programs (`v4.4`):** `29` (Overdriven Guitar), `30` (Distortion Guitar), `36` (Slap Bass 1), `37` (Slap Bass 2), `62` (Synth Brass 1), `63` (Synth Brass 2).
- **Approved SoundFont & Palette:** Prefer **`GeneralUser-GS.sf2`** (permissive v2.0 license; fallback `MuseScore_General.sf2` MIT) using acoustic-orchestral + Japanese comedy presets (pizzicato/staccato/tremolo strings, timpani, tuba/horn, tubular bells, glockenspiel, marimba, woodblock, taiko, shamisen, koto, shakuhachi, bassoon/oboe/clarinet/flute).
- **FluidSynth Studio Polish (`scripts/midi_synth.py`):**
  - Disable dry internal FluidSynth reverb/chorus (`-R 0 -C 0`).
  - **De-harsh `2.5–5 kHz` GM resonance:** Apply gentle subtractive EQ notches (`3.4 kHz` `-2.8 dB`, `4.6 kHz` `-2.0 dB` + warm `180 Hz` `+1.0 dB`, `8.5 kHz` `+0.8 dB`) + soft dynamic `2.5–5 kHz` suppression + deterministic studio plate/hall convolution reverb (`afir`), gentle stereo widening, subtle `tanh` analog glue.
- **Diegetic Foley Presence:** Foreground action Foley (ball thump, anime gasp, sneaker squeak, crunch, exhale) sits **`+3 to +6 dB`** higher relative to the music bed during foreground action windows.
- **Heavy Resonant `GAAAN!!` `punchline_drop` (v4.4):** Clean **`0.15–0.20s`** comedic beat *ma* cut to `<= -28 dB` bed floor immediately followed by **`gaan_resonant_v44`** (**`0.65–0.90s`** low orchestral brass/timpani/tubular-bell shock chord + CC0 `gaan_gong.wav`) synced at **`-1f`** (`-42 ms` early) before looping cleanly.
- **Real CC0 Anime SFX (`assets/sfx/anime_cc0/` + `scripts/anime_sfx.py`):** Verified CC0 1.0 WAVs mapped via `04_brain/anime_edit_dna.json`.
- **Mastering targets (final MP4, `48000 Hz` stereo AAC `192k`):**
  - Integrated loudness: **`-14.0 LUFS`** (`±0.5 LU`) · **LRA: `1.5–3.0 LU`** · **True Peak: `<= -1.5 dBFS`**
  - Phone-speaker mid-band (`200–2500 Hz`): **`-23.5..-19.5 dBFS` RMS** (target `-20.5..-22.0 dBFS`)
  - **Dead-air guard:** No silence dips **`< -35 dB`** outside brief intentional `punchline_drop` / *ma* beats **`<= 0.2s`**.

## 7. Pre-Publish Copy & Sync Checklist (v4.4)
- **Blunt Copy + Real Anchors:** Check zero over-sanitized riddles and `>= 2` real biology anchors on screen.
- **IG Pinned Comment length gate:** **`<= 1,800` characters** (IG rejects comments `> ~2,200` chars). If sources push longer, auto-split into pinned core + source-PMID reply.
- **Copy/Visual Action Sync:** Human-review check that `upload.md` describes the **exact visible action**.
- **No Spoiler Gags:** Never place a caption that spoils a visual punchline before the visual reveal lands.
- **Device Reminder:** Final color & speaker check on **iPad Pro M5 / iPhone** (never trust X1407CA 45% NTSC screen).

## PART C: LEARNED CORRECTIONS
- Separate `Identity Lock` vs per-episode `outfit_lock` (`characters/jay_anime_profile.md`) — never repeat charcoal hoodie across mismatched sports/lifestyle settings.
- Use blunt, funny everyday body words (`BALLS`, `NUT SHOT`, `FART`, `POOP`) with `>= 2` real science anchors — zero euphemistic riddles.
- Show full head-to-upper-thigh side-profile X-ray anatomy all the way to the real destination (`y ~ 385–415`, never stopping mid-belly).
- Ban cheesy GM `29,30,36,37,62,63` presets; use `GeneralUser-GS.sf2` + orchestral/Japanese comedy palette + heavy resonant `0.65–0.90s` `GAAAN!!` shock chord (`04_brain/ANIME_AUDIO_BIBLE_v4_4.md`).
- Lock hero props (`prop_lock`: diameter, height, zero double-balls, zero stray `✦` sparkles) + inspect 0-cr Nano Banana contact sheet (`--mode props`) before Veo spend.
- Measure landmark `(x, y)` coordinates on pixelized PNG grids (`--mode grid`) — never blind-hardcode callout/wind origins.
- Clamp every `MangaSfxStamp` & emote inside `x: 18..224, y: 65..365` with `excludeBoxes` (`face_bbox`) so zero glyphs clip off-edge or cover eyes/mouth.
- Use crisp anime wipes (`mangaDiagonalSlash`, `speedLineSweep`, `panelTear`, `shutterFlash`, `petalBurst`) — ZERO wavy dashed-line wipes and ZERO `WarpTunnelCanvas`.
- Rotate `>= 3` caption styles per episode (incl. `cleanOutline` / `spikyShout`) — no rigid RPG box across the whole reel.
- Keep `ep01`–`ep06` finals and compositions untouched; gate all v4.4 rules strictly to `format_version >= "4.4"`.
