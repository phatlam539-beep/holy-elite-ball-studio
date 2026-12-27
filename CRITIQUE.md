> [LEGACY / ARCHIVED — DO NOT USE FOR NEW EPISODES; see 04_brain/STYLE.md v4.1]

# Elite Ball Knowledge — Pre-Export Critique Checklist

Run this mandatory checklist before any final MP4 render or iPad Pro M5 Remotion export:

1. **Pixel-Art Upscale Integrity**
   - Logical canvas is strictly `270x480`, upscaled `4x` via `Image.Resampling.NEAREST` to `1080x1920` (no blurry bilinear/bicubic upscaling).
2. **Non-Overlapping Vertical Y Bands (`1080x1920`)**
   - Top safe zone `y = 0–140`: completely clear.
   - HUD / visual callout zone `y = 160–1180`: pixel hero + `Segoe UI Black` HUD elements only.
   - Subtitle zone `y = 1220–1540` (`Alignment = 2`, `MarginV = 380`, `MarginL = MarginR = 140`): max 1–2 lines, no overlap with HUD.
   - Bottom safe zone `y = 1600–1920`: clear; right `140px` kept clear for platform UI icons.
3. **Audio & Normalization**
   - Output is `44100 Hz`, `2` channels (`pcm_s16le` WAV), normalized toward `-16 LUFS` target, peak strictly below `-1 dBFS`.
   - No clipped word attacks or tails (`silenceremove` applied only to leading/trailing silence on clips `>= 2.5s`).
4. **Kinetic Subtitles (`.ass`)**
   - UTF-8 encoded `.ass` with `PlayResX = 1080`, `PlayResY = 1920`, strictly monotonic non-overlapping timestamps.
   - Verified ASS Style (`&H00BBGGRR`) and Inline (`&HBBGGRR&`) BGR hex conversions (zero raw `#RRGGBB` in ASS).
   - `fontselect` in FFmpeg (`-v verbose`) confirms `Segoe UI Black` is selected by `libass` (no silent fallback to `Arial`).
5. **Render & Format**
   - Story-driven 5-act pacing ("But... Therefore..."), zero HyperFrames `slideshow` clichés.
   - Final MP4 is `1080x1920`, `30 fps`, H.264 (`libx264`), `yuv420p`, FFmpeg exit code `0`.
