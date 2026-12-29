# Holy Elite Ball — Anime Editing Patterns & 24fps Timing Cheatsheet (v4.1)

Measured from **13 anime/motion-graphics reference clips** (`0` skipped) + `pUGXEnYegdw` manga SFX breakdown at **24fps**, adapted for **HTML5 Canvas 2D** on native **`270x480 px`** (`4x` nearest-neighbor `1080x1920`). Zero WebGL, zero CSS blur, zero fractional `scale()`/`rotate()`, zero copied art or audio.

Numeric machine-readable presets live in [`04_brain/anime_edit_dna.json`](anime_edit_dna.json).

---

## 1. Core 24fps Timing Numbers (Measured)

| Pattern | Exact Frames @ 24fps | Seconds | Studio Rule (`270x480` Canvas 2D) |
|---|---:|---:|---|
| **Impact / Flash / Invert** | **`1–2f`** (`1f` cream flash + `1f` indigo invert) | `0.04–0.08s` | Full-bleed Canvas 2D behind captions (`zIndex 16 < 26`); NEVER clip horizontally at `y=145`. |
| **Graphic / Invisible-Line Wipe** | **`4–5f`** (`2f` pre-cut + `2–3f` post-cut) | `0.17–0.21s` | ZERO empty `#12102B` void frame; delay incoming caption `2–4f` until wipe edge clears. |
| **Camera Shake Decay** | **`2–4f`** (peak `3px → 1px`) | `0.08–0.17s` | Integer offsets `[-3,2] → [3,-2] → [-2,1] → [1,-1] → [-1,0]` + integer crop punch-in (`+12 → 0px`). |
| **Comedic Shock Hold** | **`18–30f`** *(full anime: `15–49f`)* | `0.75–1.25s` | Snap into shock over `1–2f`, hold pose cleanly, animate floating emotes on twos/fives. |
| **Audio Transient vs Cut** | **`0f` to `-1f`** (`-42 ms` lead) | `0 / -0.04s` | Land *hyoshigi* / *taiko* `DON!` / *tsuzumi* `PON!` on cut (`0f`) or `1f` early (`-1f`) on whip/impact cuts. |
| **Ones vs Twos Cadence** | **`2f` (12fps)** calm · **`1f` (24fps)** bursts | — | Calm/anticipation beats work cleanly on twos; switches, wipes, bursts, and shakes MUST run on ones (`24fps`). |

---

## 2. Transition Presets for Ep 05+

1. **`petal_burst_wipe` (5f across cut, e.g., `f65..f69`):**
   - `f0–f1`: petals & gold 4-point sparkles whip upward (`veil 0.22 → 0.56`).
   - `f2` (cut frame): cream-white `#FFF9E6` peak burst (`0.88`) — zero dark void.
   - `f3–f4`: petals burst outward (`0.48 → 0.16`) revealing next shot; pop next caption at `cut + 4f`.
2. **`shutter_flash` (2f flash + 3f bounce, e.g., `f144..f146`):**
   - `f0`: warm cream-white `#FFF9E6` (`0.82`) + 28 vertical speed-lines (`#FFD043`, `#FFF9E6`, `#3FE8FF`).
   - `f1`: warm gold `#FFD043` (`0.34`) fading speed-lines. **ZERO black horizontal letterbox bars.**
   - Underlying shot settles with integer `top` offsets `[+2, -2, +1, 0]`.
3. **`invisible_line_wipe` (4f right-to-left swipe, e.g., `f224..f227`):**
   - Keep outgoing `PixelPillCallout` labels active right up to the cut frame (zero `0.2s` blink-off gap).
   - Stepped `4px`-band wavy pixel ribbon sweeps right-to-left (`cut` on `f2`), guiding the eye straight to the incoming subject; delay incoming caption `2f`.
4. **`impact_cut` (6f full-bleed manga shock, e.g., `f254..f259`):**
   - `2f` breath-suck in audio (`-2f` to `0f`) → `f0` stark cream `#FFF9E6` + deep-indigo `#12102B` radial *shūchūsen* speed-lines → `f1` inverted indigo `#12102B` + vermilion `#FF4D6D` / cream lines → `f2..f5` decaying cyan/gold shockwave.
   - Pair with 5f damped integer shake (`3px → 1px`) + integer crop punch-in bounce; keep 8-dir outlined `Silkscreen-Bold` caption strictly on top (`zIndex 26`).
5. **`match_cut_loop` (6f Bayer 4×4 cross-dither, e.g., `f324..f329`):**
   - Never use slow black Looney Tunes iris shrinks. Cross-dither `2x2` Bayer blocks directly from final shot frame to `epXX_shot1_frame0.png` across 6 frames (`1/7..6/7`), clear final caption `>= 10f` before `f359`, verify `LOOP_MAE < 2.0`.

---

## 3. Manga SFX & Lospec Color Swatch Notes

- **Katakana SFX (`pUGXEnYegdw`):** `ドン!!` (impact), `ガーン!!` (comedic shock), `ゴゴゴ` (rumble), `ドキッ` (dread), `ピクッ` (flinch), `キラン` (bliss glint), `ジャーン` (reveal), `ドドド` (rush).
- **Accent Swatches (Lospec):**
  - `pollen8`: `#FFE7D6` (cream flash), `#FFE07E` (warm gold), `#EE6A7C` / `#FFA7A5` (sakura), `#72DCBB` / `#34ACBA` (mint/teal).
  - `jyb-juicybits-rejected-ptqh`: high-saturation 16-bit burst reds (`#EE3333`, `#FF7744`), golds (`#FFEE00`, `#FF9900`), and electric blues (`#3366FF`, `#BBBBFF`).
