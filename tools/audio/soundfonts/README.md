# Local GM SoundFonts (Gitignored Binaries)

Large `.sf2` / `.sf3` SoundFont binaries are intentionally excluded from Git via `.gitignore`.

## Installed SoundFonts
1. **`GeneralUser-GS.sf2`** *(v4.4 PRIMARY — preferred by `scripts/midi_synth.py`)*
   - **Size:** `~30.8 MB` (`32,319,396 bytes`)
   - **Creator:** S. Christian Collins (`mrbumpy409/GeneralUser-GS`)
   - **License:** **GeneralUser GS License v2.0** (free private/commercial music rendering; see `GeneralUser_GS_LICENSE.txt` and `.licenses/generaluser_gs_LICENSE.txt`)
   - **Official Download:** `https://raw.githubusercontent.com/mrbumpy409/GeneralUser-GS/main/GeneralUser-GS.sf2`
   - **Role:** Primary orchestral + Japanese comedy OST SoundFont under `04_brain/ANIME_AUDIO_BIBLE_v4_4.md`.

2. **`MuseScore_General.sf2`** *(MIT Fallback)*
   - **Version:** `0.2` (13 May 2020, adapted by S. Christian Collins from FluidR3 by Frank Wen)
   - **Size:** `205.6 MB` (`215,614,036 bytes`)
   - **License:** **MIT License** (`MuseScore_General_License.md`)
   - **Official Download:** `https://ftp.osuosl.org/pub/musescore/soundfont/MuseScore_General/MuseScore_General.sf2`

- **Renderer:** Portable FluidSynth `v2.6.4` (`tools/fluidsynth/`, gitignored) invoked via `scripts/midi_synth.py` (`fluidsynth -n -i -q -T wav -F <out> -r 48000 -R 0 -C 0 <sf2> <midi>` + v4.3/v4.4 de-harsh EQ + IR reverb + dynamic 2.5–5 kHz suppression + `tanh` glue).
