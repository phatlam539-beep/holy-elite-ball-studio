# Holy Elite Ball — Anime Editing Patterns & 24fps Timing Cheatsheet (v4.2)

Measured from **13 anime/motion-graphics reference clips** (`0` skipped) + `pUGXEnYegdw` manga SFX breakdown at **24fps**, upgraded in **v4.2 (True Anime Edition)** for **20–24s** (`504–576f`) reels with dynamic backgrounds, camera variety, polarity-safe captions, giant stepped Katakana SFX, and CC0 anime audio. All **HTML5 Canvas 2D** on native **`270x480 px`** (`4x` nearest-neighbor `1080x1920`). Zero WebGL, zero CSS blur, zero fractional `scale()`/`rotate()`.

Numeric machine-readable presets live in [`04_brain/anime_edit_dna.json`](anime_edit_dna.json).

---

## 1. Core 24fps Timing Numbers (v4.2)

| Pattern | Exact Frames @ 24fps | Seconds | Studio Rule (`270x480` Canvas 2D) |
|---|---:|---:|---|
| **Episode Runtime (Ep 06+)** | **`504–576f`** | **`21–24s`** | Hard gate `20.0–26.0s` on `ep06+`; `ep01–ep05` remain locked. |
| **Impact / Flash / Invert** | **`1–2f`** | `0.04–0.08s` | Full-bleed Canvas 2D behind captions & giant SFX (`zIndex 16 < 24 < 26`). |
| **Graphic / Invisible-Line Wipe** | **`4–5f`** | `0.17–0.21s` | ZERO empty `#12102B` void frame; delay incoming caption `2–4f` until wipe clears. |
| **Camera Shake Decay** | **`2–4f`** | `0.08–0.17s` | Integer offsets `[-3,2] → [3,-2] → [-2,1] → [1,-1] → [-1,0]` + crop punch-in (`+12 → 0px`). |
| **Comedic Shock Hold** | **`20–36f`** | `0.83–1.50s` | Snap in over `1–2f`, hold pose, jitter giant `ガーン!!` / emotes. |
| **Audio Transient vs Cut** | **`0f` to `-1f`** | `0 / -0.04s` | Driven by `sfx_cue_map` in `anime_edit_dna.json` + real CC0 WAVs (`assets/sfx/anime_cc0/`). |

---

## 2. Dynamic Backdrop + Camera Grammar (Ep 06+)

- **Rotate ≥ 3 backdrop moods per episode** (`AnimeBackdrop2D.tsx`):
  - Bright pop beats: `sunburstPop` (gold/cream rays), `shoujoSparkle` (sakura/peach bokeh), `screentoneHalftone` (bright cyan manga dots), `speedStripes` (action rush).
  - Contrast/tension beats: `shockLightning` (indigo/vermilion/cyan bolts), `bioCutaway` (graded midnight-teal/indigo + particles).
- **Camera framing (`AnimeCamera2D.tsx`, integer pixels only):**
  - Mix `wide`, `medium`, `mcu`, `ecu`, `offCenterL`/`offCenterR` (clears a dedicated comic lane for giant SFX!), `panLR`/`panRL`/`tiltUp`/`tiltDown`, and `zoomPunch`.
- **Polarity-safe captions (`CinemaCaption.tsx` / `AnimeCaption`):**
  - `polarity="darkBg"` -> crisp white text + 8-dir `#090C14` outline.
  - `polarity="brightBg"` -> bold `#090C14` ink text on crisp cream-gold `#FFF9E6`/`#FFD043` comic ribbon OR white outer halo — keeps **`>= 4.5:1`** contrast over sunbursts!
- **Giant stepped manga SFX (`MangaSfxStamp.tsx`):**
  - `md` (`20px`), `lg` (`28px`), `titan` (`36px`) native (`80–144px` final).
  - 3-layer ink/rim/fill, stepped diagonal glyphs (`stepX`/`stepY` integer pixels — zero CSS `rotate()`), 2f slam-in, optional `±1–2px` jitter.

---

## 3. Transition Presets & DNA-Synced CC0 SFX

| Preset | Frames | Paired CC0 Key (`anime_sfx.py`) | Audio Offset |
|---|---:|---|---:|
| `impact_cut` | `6f` | `don` (`don_impact.wav` + `don_punch.wav`) | `-1f` |
| `shutter_flash` | `2f + 3f bounce` | `slash` (`whoosh_slash.wav`) | `-1f` |
| `invisible_line_wipe` | `4f` | `whoosh` (`whoosh_swish.wav`) | `-1f` |
| `petal_burst_wipe` | `5f` | `sparkle` (`magic_sparkle.wav`) | `0f` |
| `shock_hold` | `20–36f` | `gaan` (`gaan_gong.wav` + `don_impact.wav`) | `-1f` |
| `match_cut_loop` | `6f Bayer 4x4` | `hyoshigi` (`hyoshigi_wood.wav` + `hyoshigi_slam.wav`) | `0f` |
