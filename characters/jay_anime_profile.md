# Jay_Anime — Character Identity & Per-Episode Outfit Lock (v4.4)

> **Core Rule:** **Identity Lock != Outfit Lock.**
> Never force the exact same charcoal hoodie across unrelated scenes (e.g., soccer pitch, shower, gym, sushi bar). Keep Jay's **identity** 100% locked so viewers recognize him in 0.2s, while **rotating his outfit every episode** to match the setting and make the IG profile grid visually rich.

## 1. Permanent Identity Lock (NEVER Change)
- **Flow Character Name:** `Jay_Anime` (loaded from Flow Characters / `ep05-own-fart-smell-good`).
- **Age & Build:** Adult young Black man (~22 years old, lean athletic build).
- **Skin Tone (STRICT):** Rich **dark-brown skin**:
  - Mid: `#6E4229`
  - Shadow: `#4A2918`
  - Highlight: `#8C5A3B`
  - **Doom / Shock FX Rule:** NEVER lighten/turn skin pale or white! For dread/agony, layer crisp vertical anime **blue-indigo forehead doom shadow lines** (`#1D2B4A` / `#12102B`) *over* `#6E4229` skin.
- **Hair & Face:** Neat short cornrow braids with tiny silver beads, distinct **left eyebrow slit**, small silver stud earrings, expressive big anime eyes with crisp hard 2-tone cel catchlights (dot eyes, shimmering teary shock eyes, `><` squeezed agony eyes, dizzy `@ @` spirals).
- **Art Style Lock:** 16-bit SNES pixel art, bold `#090C14` pixel outlines, flat 2–3 tone cel shading, visible square pixels. NO smooth vector/g-pen, NO photorealism, NO 3D, NO extreme cheek-balloon distortion.

## 2. Per-Episode Outfit Rotation (`script.json -> outfit_lock`)
Every `format_version >= "4.4"` episode **MUST** declare `outfit_lock` (and verify it visually inside `build_qa.py --mode props` BEFORE Veo spend):

| Episode Context | Outfit Preset | Colors / Details |
|---|---|---|
| **Soccer / Field Sports (Ep 07 v4.4)** | `soccer_kit_vermilion_07` | Vibrant **vermilion-red `#E63946` & crisp white `#FFF9E6` soccer jersey** with dark navy `#12182B` collar trim, matching dark navy athletic shorts, white crew socks, clean sneakers. *(Teammates in cobalt-blue `#2563EB` & white so Jay pops!)* **NO hoodie.** |
| **Gym / Lifting / Sweat** | `gym_tank_teal` | Dark teal or slate fitted athletic tank top, charcoal training shorts, white crew socks, subtle silver chain. |
| **Food / Kitchen / Street** | `streetwear_tee_cream` | Oversized warm-cream or mustard graphic-free streetwear tee + olive/indigo overshirt or utility vest. |
| **Sleep / Bedtime / Morning** | `lounge_tee_navy` | Soft relaxed heather-navy sleep tee + plaid/gray lounge shorts. |
| **Bathroom / Cold / Shower** | `casual_henley_sage` | Sage-green waffle henley or clean striped towel/tee depending on scene safety. |

## 3. Forbidden Prompt Words (All Jay Keyframes & Veo Clips)
`pale`, `fair`, `light-skinned`, `whitewashed`, `flushed white`, `ghostly pale`, `photorealistic`, `3D`, `smoke`, `fog`, `mist`, `blood`, `gore`, `nudity`, `explicit genitals`, `text`, `letters`, `UI`, `watermark`, `stray sparkles on grass`, `stray sleeve sparkles`.
*(And add episode-specific anti-carryover words, e.g., `"NO hoodie"`, `"NO sweatshirt"` when Jay is wearing a soccer jersey!)*
