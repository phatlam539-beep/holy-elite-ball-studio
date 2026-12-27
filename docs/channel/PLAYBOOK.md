> [LEGACY / ARCHIVED — DO NOT USE FOR NEW EPISODES; see 04_brain/STYLE.md v4.1]

# Holy Elite Ball — Winning Format Playbook (v2.2)

Channel: **Holy Elite Ball** (English 16-bit Science & Fitness Shorts/Reels)  
Handles: IG `@holyeliteball.bio` | YT `@holyeliteball` | TikTok (cross-post)

---

## 1. Brand & True Native 16-Bit SNES/GBA Visual Spec

- **True Native Virtual Canvas (`180x320` -> `6x` Nearest Upscale to `1080x1920`)**:
  - All new episodes (Ep 02+) compose natively on a `180x320` pixel grid (exact 1/6 of `1080x1920`) and upscale once in the final FFmpeg encode via `scale=1080:1920:flags=neighbor`.
  - Every sprite, background, particle, and letter shares the exact same `6x6` screen pixel block — smooth anime art and mixels are physically impossible.
- **Asset Target Grids (native 1:1 pixels inside `180x320`, saved with `pixelize.py --scale 1`)**:
  - Full cutaway / scene background: `180x320` (max `24–32` flat colors, crisp pixel dithering, zero blur).
  - Character sprite: `64x64` to `80x80` (2–3 simple animation frames for real motion: idle/action/impact).
  - Cellular objects / icons / particles: `16x16` to `40x40` (max `16` colors, thick `1px` `#090C14` outline).
- **Primary Font**: `Press Start 2P` (`assets/fonts/PressStart2P-Regular.ttf`) rendered strictly at integer `8px` (`48px` final) or `16px` (`96px` final) with `-webkit-font-smoothing: none` and crisp `1px` solid `#090C14` pixel outline. **NO rectangular black debug boxes around headlines!**
- **Locked 8-Color HUD & Brand Palette**:
  - `#090C14` — Deep Ink / Outline / Void BG
  - `#131D33` — HUD Panel Slate
  - `#00F0FF` — Electric Cyan (primary data / highlight)
  - `#FFD700` — Arcade Gold (payoff / energy / tracker)
  - `#D97706` — Amber Accent (secondary warning / warm metal)
  - `#FFF3A1` — Peak Highlight Cream
  - `#FF4D4D` — Alert Red (danger / myth / overload)
  - `#E2E8F0` — Crisp HUD White
- **Anatomical Cutaway Exception**: Warm, high-contrast anatomical cutaway colors (tissue, vessels, receptors, brain/muscle interiors) are permitted inside X-Ray zones, provided they stay flat-shaded and strictly pixel-locked.

---

## 2. Mobile-First Safe Zones

### Native `180x320` Canvas (`1080x1920` after 6x nearest upscale, `30 fps`)
- **Top `0–15%` (`y: 0–48px`)**: Empty (reserved for IG/YT status bar & search UI).
- **Progress Tracker (`y: 50–64px`)**: Pinned strictly inside this horizontal band (and centered inside dark channel when applicable).
- **Active Safe Box**:
  - `box_top >= 0.15` (`y >= 48px`)
  - `box_bottom <= 0.76` (`y < 243px` — bottom `77px` / `24%` clear)
  - `box_left >= 0.05` (`x >= 9px`)
  - `box_right <= 0.86` (`x < 155px` — right `25px` / `14%` clear)

### 4:5 Cover (`180x225` -> `6x` Nearest Upscale to `1080x1350`)
- Compose natively at `180x225` and upscale exact `6x` nearest-neighbor to `1080x1350` (superseding older direct-1080p cover scaling).
- Hero sprite + title centered conservatively inside the inner `1:1` crop so it survives `1:1`, `3:4`, and `4:5` IG profile grid crops cleanly.
- **ZERO** QA overlay lines baked into raw `cover_<ep>.png` files.

---

## 3. 4-Beat Closed-Loop Structure (`18–20s` Target)

1. **`0.0–2.5s` Trigger**:
   - Center-frame high-contrast physical character action immediately at Frame 0 (zero fade-in, zero black screen).
   - Impact SFX fires at `t = 0.0s` **BEFORE** background music enters (`music_delay_ms` ~600–800ms).
2. **`2.5–4.5s` X-Ray Zoom**:
   - Hard cut or rapid pixel zoom into a bright, high-contrast anatomical cross-section.
3. **`4.5s–85%` Time-Lapse Engine**:
   - Progress Tracker jumps every `1.5–2.5s` (e.g., `HOUR 1` -> `HOUR 3` -> `HOUR 5`).
   - Visual action changes every `1.0–1.5s` (never stay static `> 2.0s`).
4. **Last `2–3s` Satisfying Resolution & Loop**:
   - Cut back to the character + deliver **one sharp, shareable mental model** (social currency — NOT a textbook correction or PowerPoint checklist).
   - End on a visual/audio state that loops seamlessly back to `0.0s`.

---

## 4. Typography & Audio Rules

- **Mobile-First Scale**: `~1.4–1.5x` larger than Ep 01 so every label is readable in `0.3s` on a phone screen.
- **Label Density**: `1–3` plain words per label (hard cap: 5 words; 1 closing payoff line `is_payoff: true` allowed up to 6 words) paired with a coded `Pixel-arrow` pointing directly to the visual target.
- **Chemistry Cap**: Max `1–2` chemical names shown visually on screen. Put deeper biochemistry, mechanism nuance, and medical qualifiers in the **Pinned Comment**.
- **Music & SFX Mix**:
  - Chiptune beat (`110–130 BPM`) ducked to `-12dB` to `-15dB`, delayed after the Frame-0 impact SFX so gamified foley SFX pop clearly.
  - All WAV SFX generated at `48000 Hz`, 16-bit PCM.

---

## 5. Platform Upload Checklists & Cadence

- **Posting Cadence**: Every `2–3` days at `20:00–22:00` or `06:30–08:00` VN time (ICT / UTC+7).
- **Upload Pack**: Auto-generated per episode at `episodes/<ep>/upload.md`.

### #1 Instagram Reels (`@holyeliteball.bio`)
- Account: Creator, Public.
- Settings: **Upload at highest quality ON**, **Auto-captions OFF**, **AI info label OFF**.
- Audio: Rename original audio to `Holy Elite Ball — <Episode Topic>`.
- Cover: Upload clean `cover_<ep>.png` (`1080x1350`).
- Post-publish: Immediately drop & pin the **Pinned Comment** (deep mechanism + medical qualifiers).

### #2 YouTube Shorts (`@holyeliteball`)
- File: Clean original `1080x1920` H.264 MP4 (`<ep>_final.mp4`).
- Language: English (United States).
- Title: Keyword-first (`<= 60` chars), punchy curiosity hook.
- Category: **Science & Technology**.
- Audience: **Not made for kids**.
- Post-publish: Immediately drop & pin the **Pinned Comment**.

### #3 TikTok (Cross-post)
- Single final cut cross-post (`<ep>_final.mp4`), native sound intact, short hook caption + 3–5 niche hashtags, pin science comment.
