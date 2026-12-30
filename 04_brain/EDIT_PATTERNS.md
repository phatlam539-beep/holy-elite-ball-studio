# Holy Elite Ball — Anime Editing Patterns & 24fps Timing Cheatsheet (v4.3)

Measured from **13 anime/motion-graphics reference clips** (`0` skipped) + `pUGXEnYegdw` manga SFX breakdown at **24fps**, upgraded in **v4.3 (Sharp Anime Post-Mortem Edition)** for snappy **`17.0–20.0s`** (`408–480f`, soft default `18.5s`) reels with crisp non-wavy transitions, varied comic captions, face-safe SFX bounds, side-profile anatomy, and de-harshed FluidSynth + punchline-drop audio. All **HTML5 Canvas 2D** on native **`270x480 px`** (`4x` nearest-neighbor `1080x1920`). Zero WebGL, zero CSS blur, zero fractional `scale()`/`rotate()`.

Numeric machine-readable presets live in [`04_brain/anime_edit_dna.json`](anime_edit_dna.json).

---

## 1. Core 24fps Timing Numbers (v4.3)

| Pattern | Exact Frames @ 24fps | Seconds | Studio Rule (`270x480` Canvas 2D) |
|---|---:|---:|---|
| **Episode Runtime (Ep 07+)** | **`408–480f`** | **`17.0–20.0s`** | Soft default `18.5s` (`444f`); `20–24s` only if every beat has continuous action. |
| **Max Single-Angle Shot** | **`<= 77f`** | **`<= 3.2s`** | Unless `shock_hold: true` with active jitter/emotes. |
| **Max Trailing Freeze Tail** | **`<= 8f`** | **`<= 0.35s`** | Auto-trimmed pre-render; flagged by `validate.py` on `ep07+`. |
| **Impact / Flash / Invert** | **`1–2f`** | `0.04–0.08s` | Crisp hard-edged vector-snapped pixel flash (NO blurry paint-dot scatter). |
| **Crisp Anime Wipe** | **`4–5f`** | `0.17–0.21s` | ZERO wavy dashed lines; ZERO empty void; ZERO single-frame white tear lines. |
| **Camera Shake Decay** | **`2–4f`** | `0.08–0.17s` | Integer offsets `[-3,2] → [3,-2] → [-2,1] → [1,-1] → [-1,0]` + crop punch-in. |
| **Punchline Mute Drop** | **`4–5f`** | `0.15–0.20s` | Bed drops to `<= -28 dB` floor, then CC0 `gaan`/`hyoshigi` hits at `-1f`. |
| **Audio Transient vs Cut** | **`0f` to `-1f`** | `0 / -0.04s` | Driven by `sfx_cue_map` in `anime_edit_dna.json` + real CC0 WAVs. |

---

## 2. Dynamic Backdrop, Side-Profile Anatomy & Caption Variety (Ep 07+)

- **Rotate `>= 3` backdrop moods per episode** (`AnimeBackdrop2D.tsx`): `sunburstPop`, `shoujoSparkle`, `screentoneHalftone`, `speedStripes`, `shockLightning`, `bioCutaway`.
- **Anatomy cutaways:** ALWAYS **`side_profile`** silhouette (nose, lips, palate, airway) in bright Japanese science-anime hues (coral/orange/amber/lime/cyan) — ban symmetrical frontal onion diagrams and dark blood-clot-red globs.
- **Rotate `>= 3` caption styles per episode** (`CinemaCaption.tsx` / `AnimeCaption`): `cleanOutline`, `ribbonSlant`, `mangaBox`, `spikyShout`, `stampBar` — keep **`>= 4.5:1`** contrast!
- **Units on numbers:** Every comparison number requires a plain unit/meaning word (`305 MASS`, `99 g/mol`, `3X LIGHTER`) — never bare `(305)`.
- **VFX density ceiling:** Ambient particles/lightning capped at `<= 20%` opacity/area behind active focal subjects or callouts.
- **Safe-lane + `face_bbox` exclusion:** Clamp `MangaSfxStamp` & emotes inside `x: 18..224, y: 65..365` with zero overlap against `face_bbox` or active cut-in bands.

---

## 3. Transition Presets & DNA-Synced CC0 SFX (Zero Wavy Wipes!)

| Preset (`AnimeTransitionWipe`) | Frames | Paired CC0 Key (`anime_sfx.py`) | Audio Offset |
|---|---:|---|---:|
| `mangaDiagonalSlash` | `4–5f` | `slash` (`whoosh_slash.wav`) | `-1f` |
| `speedLineSweep` | `4–5f` | `whoosh` (`whoosh_swish.wav`) | `-1f` |
| `panelTear` | `5f` | `shatter` / `don` | `-1f` |
| `shutterFlash` | `2f + 3f bounce` | `slash` (`whoosh_slash.wav`) | `0f` |
| `petalBurst` | `5f` | `sparkle` (`magic_sparkle.wav`) | `-1f` |
| `punchline_drop` | `4–5f` bed mute | `gaan` / `hyoshigi` | `-1f` |
| `matchCutLoop` | `6f Bayer 4x4` | `hyoshigi` (`hyoshigi_wood.wav`) | `0f` |

> **DEPRECATED / BANNED:** `WarpTunnelCanvas` and wavy rounded dashed-line wipes (`stepped_pixel_wave_4px_bands`). Legacy `whipRibbon` stays typed strictly for Ep 06 compatibility and now renders a clean flat diagonal ribbon with zero wave/dashed lines.
