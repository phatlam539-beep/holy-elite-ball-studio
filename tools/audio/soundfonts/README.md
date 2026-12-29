# Local GM SoundFonts (Gitignored Binaries)

Large `.sf2` / `.sf3` SoundFont binaries are intentionally excluded from Git via `.gitignore`.

## Installed SoundFont
- **File:** `MuseScore_General.sf2`
- **Version:** `0.2` (13 May 2020, adapted by S. Christian Collins from FluidR3 by Frank Wen)
- **Size:** `205.6 MB` (`215,614,036 bytes`)
- **License:** **MIT License** (see `MuseScore_General_License.md` — permits royalty-free audio rendering and commercial monetization)
- **Official Download:** `https://ftp.osuosl.org/pub/musescore/soundfont/MuseScore_General/MuseScore_General.sf2`
- **Renderer:** Portable FluidSynth `v2.6.4` (`tools/fluidsynth/`, gitignored) invoked via `scripts/midi_synth.py` (`fluidsynth -n -i -q -T wav -F <out> -r 48000 <sf2> <midi>`).
