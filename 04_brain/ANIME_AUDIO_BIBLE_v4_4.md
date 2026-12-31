# Holy Elite Ball — Anime Comedy & Science OST Bible (v4.4)

> **Purpose:** Single source of truth for music composition, instrument selection, harmonic phrasing, comedic silence (*ma*), and shock-chord design for **Ep 07 v4.4+**. Created after Ep 07 v4.3 post-mortem flagged 90s American sitcom slap-bass, Flash-game GM Overdrive Guitar, Synth Brass, and a thin short `gaan` tap.

## 1. Hard-Banned GM Presets (Enforced in `midi_synth.py` & `validate.py`)
Never use these presets from `MuseScore_General.sf2` / `GeneralUser-GS.sf2` as beds or leads under `format_version >= "4.4"`:
- **`29` Overdriven Guitar** (thin/fizzy GM guitar)
- **`30` Distortion Guitar** (metallic/harsh 2.5–5 kHz buzz)
- **`36` Slap Bass 1** (90s American sitcom funk cliché)
- **`37` Slap Bass 2** (90s sitcom cliché)
- **`62` Synth Brass 1** (cheap Flash-game horn stab)
- **`63` Synth Brass 2** (cheap Flash-game horn stab)

*(Legacy Ep 01–06 tracks remain frozen and untouched.)*

## 2. SoundFont Registry (Gitignored Binaries)
- **Primary (`v4.4+`):** `GeneralUser-GS.sf2` (~30 MB, Roland GS/GM, **GeneralUser GS License v2.0** — free private/commercial music rendering; license saved in `tools/audio/soundfonts/GeneralUser_GS_LICENSE.txt` and `.licenses/generaluser_gs_LICENSE.txt`). Noticeably warmer orchestral strings, woodwinds, timpani, tubular bells, and acoustic plucks than default MuseScore GM guitars.
- **Fallback:** `MuseScore_General.sf2` (`0.2`, MIT License — `205.6 MB`) ONLY when using strictly approved acoustic-orchestral + Japanese presets (never banned programs above).
- **Renderer:** Portable FluidSynth `v2.6.4` (`tools/fluidsynth/`), **`-R 0 -C 0`** (internal dry FX disabled -> v4.3/v4.4 convolution IR reverb + subtractive `2.5–5 kHz` de-harsh EQ + dynamic band tame + subtle `tanh` glue).

## 3. Approved Japanese Anime Comedy / Science Palette
Inspired by the **instrumentation grammar & comedic timing** *(zero copied melodies)* of *Nichijou*, *Kaguya-sama*, *Gintama*, *Cells at Work!*, and *Saiki K.*:

| Dramatic Role | GM Program(s) | Typical Use |
|---|---|---|
| **Playful Mischief / False Calm** | `45` Pizzicato Strings, `106` Shamisen, `70` Bassoon, `68` Oboe, `71` Clarinet, `115` Woodblock | Deadpan pause, awkward freeze, sneaky setup (*Nichijou* / *Saiki K.*) |
| **Science Curiosity / Anatomy Cutaway** | `9` Glockenspiel, `12` Marimba, `107` Koto, `46` Harp, `73` Flute, `45` Pizzicato | Clean step-by-step X-ray reveal (*Cells at Work!* / *Dr. STONE*) |
| **Dramatic Comedy Agony / Doom** | `47` Timpani, `58` Tuba, `57` Trombone, `60` French Horn, `48`/`49` String Ensemble, `44` Tremolo Strings, `14` Tubular Bells, `116` Taiko Drum | Over-the-top *Kaguya-sama* / *Gintama* betrayal over trivial everyday pain |
| **Low Warm Anchor (Sub)** | `32` Acoustic Bass, `33` Fingered Electric Bass, `43` Contrabass | Grounded low-end without slap-bass funkiness |
| **Breath / Relief Pivot** | `77` Shakuhachi, `46` Harp, `73` Flute, `11` Vibraphone | Brief comedic sigh right before the loop interruption |

## 4. Harmonic Language & Comedic Timing (*Ma*)
- **Scales:**
  - **Yo pentatonic** (`G–A–B–D–E` / `D–E–G–A–B`) — bright daylight comedy, science aha moments.
  - **In-Sen / Hirajoshi** (`D–Eb–G–A–C` / `E–F–A–B–C`) — Japanese shock, boss tension, doom glares.
  - **Royal Road (*Ōdō shinkō*)** (`IVmaj7 – V7 – iii7 – vi`) — triumphant anime hype / fake relief.
- **Deliberate Comedic Silence (*Ma*):**
  - Cut bed down to **`<= -28 dB`** for **`0.15–0.20s`** (strictly `< 0.25s` so `silencedetect` never flags dead air!) right before a reveal or punchline!
  - Immediately slam the transient **`-1f`** (`-42 ms` early @ `24fps`) before the visual expression snap.
- **Heavy Resonant `GAAAN!!` Shock Chord (`0.65–0.90s`):**
  - Never use a short dry tap! Layer:
    1. Low orchestral minor-2nd/tritone shock chord (Tuba/Trombone/Low Strings + Timpani hit)
    2. **Tubular Bell (`14`)** metallic toll harmonic (`~0.75–0.85s` decay)
    3. Verified CC0 **`assets/sfx/anime_cc0/gaan_gong.wav`** (`1.415s` trimmed cleanly to `0.85–1.0s` tail) + crisp `hyoshigi_wood` crack
  - Built into `scripts/midi_synth.py -> synth_resonant_gaan_chord()` and `scripts/build_episode_audio.py -> apply_punchline_drop(..., sfx_key="gaan_resonant_v44")`.

## 5. Final Mastering Targets (Direct MP4, `48000 Hz` Stereo AAC `192k`)
- Integrated loudness: **`-14.0 LUFS`** (`±0.5 LU`)
- Loudness Range (`LRA`): **`1.5–3.0 LU`**
- True Peak: **`<= -1.5 dBFS`**
- Phone-speaker mid-band (`200–2500 Hz` RMS): **`-23.5..-19.5 dBFS`** (sweet spot `-20.5..-22.0 dBFS`)
- Foreground Foley (ball thump, anime gasp, sneaker squeak, gulp, crunch): **`+3 to +6 dB`** relative to bed.
- Zero accidental silence dips `< -35 dB` outside intentional `0.15–0.20s` *ma*.
