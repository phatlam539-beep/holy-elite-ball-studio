#!/usr/bin/env python3
"""Build Ep 07 v4.4 (`ep07-low-hit-stomach`) 17.000s (48000 Hz stereo) Authentic Anime Comedy OST.

Follows `04_brain/ANIME_AUDIO_BIBLE_v4_4.md`:
  - Uses `GeneralUser-GS.sf2` (primary v4.4) via FluidSynth v2.6.4 (-R 0 -C 0 + IR polish + 2.5-5 kHz de-harsh).
  - ZERO banned GM presets (`29, 30, 36, 37, 62, 63`) — enforced by `strict_v44=True`!
  - Orchestral + Japanese comedy palette: Pizzicato Strings, Tremolo Strings, String Ensemble,
    Timpani, Tuba, Trombone, French Horn, Tubular Bells, Glockenspiel, Marimba, Woodblock, Taiko,
    Shamisen, Koto, Shakuhachi, Bassoon, Oboe, Clarinet, Flute, Acoustic/Fingered Bass.
  - Deliberate comedic silence *ma* (`13.15-13.33s` <= -28 dB) -> heavy resonant `0.85s`
    `GAAAN!!` orchestral/tubular-bell shock chord + CC0 `gaan_gong.wav` at `-1f` (`13.288s`).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import mido
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import anime_sfx as asfx
import build_episode_audio as bea
import midi_synth as ms
import synth_audio as sa

ROOT = Path(__file__).resolve().parent.parent
DURATION_S = 17.0
FPS = 24
SR = sa.SR
BPM = 160.0
TPB = 480
BEAT = 60.0 / BPM        # 0.375s
EIGHTH = BEAT * 0.5      # 0.1875s
SIXTEENTH = BEAT * 0.25  # 0.09375s

NOTE = {
    "D2": 38, "Eb2": 39, "E2": 40, "F2": 41, "F#2": 42, "G2": 43, "A2": 45, "Bb2": 46, "B2": 47,
    "C3": 48, "C#3": 49, "D3": 50, "Eb3": 51, "E3": 52, "F3": 53, "F#3": 54, "G3": 55, "A3": 57, "Bb3": 58, "B3": 59,
    "C4": 60, "C#4": 61, "D4": 62, "Eb4": 63, "E4": 64, "F4": 65, "F#4": 66, "G4": 67, "A4": 69, "Bb4": 70, "B4": 71,
    "C5": 72, "C#5": 73, "D5": 74, "Eb5": 75, "E5": 76, "F5": 77, "F#5": 78, "G5": 79, "A5": 81, "Bb5": 82, "B5": 83,
    "C6": 84, "D6": 86, "Eb6": 87, "E6": 88, "G6": 91,
}

KICK = 36
SNARE = 38
HH_CLOSED = 42
CRASH = 49
RIM = 37


class MidiBuilder:
    def __init__(self, bpm: float = BPM, tpb: int = TPB) -> None:
        self.bpm = bpm
        self.tpb = tpb
        self.events: list[tuple[int, int, mido.Message]] = []
        self._seq = 0

    def _sec_to_tick(self, sec: float) -> int:
        return max(0, int(round(sec * (self.bpm / 60.0) * self.tpb)))

    def _add(self, sec: float, msg: mido.Message, prio: int = 10) -> None:
        self._seq += 1
        self.events.append((self._sec_to_tick(sec), prio * 100000 + self._seq, msg))

    def program(self, ch: int, prog: int, sec: float = 0.0) -> None:
        self._add(sec, mido.Message("program_change", channel=ch, program=prog, time=0), prio=1)

    def cc(self, ch: int, control: int, value: int, sec: float = 0.0) -> None:
        self._add(sec, mido.Message("control_change", channel=ch, control=control, value=max(0, min(127, value)), time=0), prio=2)

    def note(self, ch: int, pitch: int, start_s: float, dur_s: float, vel: int = 100) -> None:
        self._add(start_s, mido.Message("note_on", channel=ch, note=max(0, min(127, int(pitch))), velocity=max(1, min(127, int(vel))), time=0), prio=5)
        self._add(start_s + max(0.02, dur_s), mido.Message("note_off", channel=ch, note=max(0, min(127, int(pitch))), velocity=0, time=0), prio=4)

    def chord(self, ch: int, pitches: list[int], start_s: float, dur_s: float, vel: int = 96, strum_s: float = 0.0) -> None:
        for i, p in enumerate(pitches):
            self.note(ch, p, start_s + i * strum_s, max(0.04, dur_s - i * strum_s), vel)

    def write(self, path: Path) -> Path:
        mid = mido.MidiFile(ticks_per_beat=self.tpb)
        trk = mido.MidiTrack()
        mid.tracks.append(trk)
        trk.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(self.bpm), time=0))
        self.events.sort(key=lambda x: (x[0], x[1]))
        prev_tick = 0
        for tick, _, msg in self.events:
            trk.append(msg.copy(time=max(0, tick - prev_tick)))
            prev_tick = tick
        end_tick = self._sec_to_tick(DURATION_S + 0.5)
        trk.append(mido.MetaMessage("end_of_track", time=max(0, end_tick - prev_tick)))
        path.parent.mkdir(parents=True, exist_ok=True)
        mid.save(str(path))
        return path


def compose_ep07_v44_midi(out_midi: Path, cuts: dict[str, float]) -> Path:
    """Original 17.000s Japanese Anime Comedy / Science OST (Nichijou x Kaguya-sama x Cells at Work! grammar)."""
    mb = MidiBuilder(bpm=BPM, tpb=TPB)

    # STRICT v4.4 APPROVED ORCHESTRAL + JAPANESE PALETTE (ZERO 29, 30, 36, 37, 62, 63!)
    mb.program(0, 45, 0.0)    # Pizzicato Strings (playful comedy!)
    mb.program(1, 48, 0.0)    # String Ensemble 1 (dramatic Kaguya-sama swell / urgency)
    mb.program(2, 43, 0.0)    # Contrabass (warm orchestral low end — NO slap bass!)
    mb.program(3, 47, 0.0)    # Timpani (massive comedic doom hits)
    mb.program(4, 58, 0.0)    # Tuba (low orchestral doom bass!)
    mb.program(5, 107, 0.0)   # Koto (Japanese science cutaway arpeggio)
    mb.program(6, 106, 0.0)   # Shamisen (deadpan Japanese comic plink!)
    mb.program(7, 9, 0.0)     # Glockenspiel (Cells at Work! crisp curiosity sparkle)
    mb.program(8, 70, 0.0)    # Bassoon (sneaky Nichijou/Saiki K. comedy woodwind)
    mb.program(10, 116, 0.0)  # Taiko Drum
    mb.program(11, 115, 0.0)  # Woodblock / hyoshigi pulse
    mb.program(12, 14, 0.0)   # Tubular Bells (doom chime!)
    mb.program(13, 60, 0.0)   # French Horn (dramatic orchestral stab)
    mb.program(14, 73, 0.0)   # Flute (airy relief & curiosity bounce)

    for ch, pan, vol in (
        (0, 48, 110), (1, 76, 102), (2, 64, 112), (3, 64, 118),
        (4, 56, 104), (5, 42, 104), (6, 86, 108), (7, 74, 96),
        (8, 40, 106), (9, 64, 88),  (10, 64, 116), (11, 78, 104),
        (12, 60, 110), (13, 72, 100), (14, 52, 92),
    ):
        mb.cc(ch, 10, pan, 0.0)
        mb.cc(ch, 7, vol, 0.0)
        mb.cc(ch, 91, 0, 0.0)  # Internal reverb OFF -> handled by v4.4 convolution IR
        mb.cc(ch, 93, 0, 0.0)

    b2 = cuts["b2"]        # 1.833s
    b3 = cuts["b3"]        # 4.833s
    b4 = cuts["b4"]        # 8.000s
    b5 = cuts["b5"]        # 11.167s
    b6 = cuts["b6"]        # 14.333s
    drop_hit = cuts["drop_hit"]  # 13.330s

    # ==================================================================
    # BEAT 1 (0.000 - 1.833s): Punchy low hollow thump + CLEAN deadpan *ma* (ZERO clicking ticks 0.2-1.7s!)
    # ==================================================================
    mb.note(3, NOTE["D2"], 0.02, 0.34, 126)   # Deep hollow timpani thump
    mb.note(10, NOTE["D2"], 0.02, 0.32, 124)  # Taiko body punch
    # Clean quiet comedic freeze with soft warm low bassoon/contrabass hush (zero woodblock clicks!)
    mb.note(2, NOTE["D2"], 0.28, 1.05, 62)
    mb.note(8, NOTE["D3"], 0.90, 0.35, 72)
    # Single clean shamisen "plink?" question right before Beat 2's strings crash!
    mb.note(6, NOTE["D5"], 1.38, 0.22, 108)
    mb.note(0, NOTE["G4"], 1.46, 0.20, 92)

    # ==================================================================
    # BEAT 2 (1.833 - 4.833s): MASSIVE Kaguya-sama / Gintama orchestral shock!
    # ==================================================================
    mb.program(1, 44, b2 - 0.04)  # Tremolo Strings dread!
    mb.note(3, NOTE["D2"], b2, 0.55, 126)
    mb.note(10, NOTE["D3"], b2, 0.55, 126)
    mb.note(12, NOTE["D4"], b2, 0.95, 118)  # Tubular bell toll!
    mb.chord(13, [NOTE["D3"], NOTE["Eb3"], NOTE["A3"]], b2, 0.65, 116)  # Dark French horn cluster
    mb.chord(4, [NOTE["D2"], NOTE["A2"]], b2, 0.70, 114)
    mb.note(9, CRASH, b2, 0.85, 112)

    # Rapid dramatic staccato string urgency (Japanese In-Sen: D-Eb-G-A-C)
    mb.program(1, 48, b2 + 0.45)
    b2_seq = [
        ("D4", "D5"), ("Eb4", "Eb5"), ("G4", "G5"), ("A4", "A5"),
        ("G4", "G5"), ("Eb4", "Eb5"), ("D4", "D5"), ("C4", "C5"),
        ("D4", "D5"), ("Eb4", "Eb5"), ("A4", "A5"), ("Bb4", "Bb5"),
        ("A4", "A5"), ("G4", "G5"), ("Eb4", "Eb5"), ("D4", "D5"),
    ]
    for i, (lo, hi) in enumerate(b2_seq):
        ts = b2 + 0.28 + i * SIXTEENTH * 1.6
        if ts >= b3 - 0.14:
            break
        mb.note(1, NOTE[lo], ts, 0.11, 108 if i % 2 == 0 else 92)
        mb.note(0, NOTE[hi], ts, 0.10, 106)
        mb.note(2, NOTE["D2" if i < 8 else "Eb2"], ts, 0.13, 106)
        if i % 2 == 0:
            mb.note(3, NOTE["D3" if (i // 2) % 2 == 0 else "A2"], ts, 0.14, 108)
    mb.note(11, NOTE["A5"], b3 - 0.12, 0.06, 116)

    # ==================================================================
    # BEAT 3 (4.833 - 8.000s): Cells at Work! science-curiosity descending motif
    # ==================================================================
    mb.note(11, NOTE["D6"], b3, 0.06, 104)
    # Descending Yo pentatonic arpeggio matching golden orbs gliding DOWN from kidneys!
    desc = ["G6", "E6", "D6", "B5", "A5", "G5", "E5", "D5", "B4", "A4", "G4", "E4", "D4", "E4", "G4", "A4"]
    t_cur, i = b3 + 0.04, 0
    while t_cur < b4 - 0.10:
        nm = desc[i % len(desc)]
        mb.note(5, NOTE[nm] - 12 if NOTE[nm] >= 79 else NOTE[nm], t_cur, 0.20, 102)
        mb.note(7, NOTE[nm], t_cur, 0.16, 86 if i % 2 == 0 else 72)
        mb.note(0, NOTE[nm] - 12 if NOTE[nm] >= 72 else NOTE[nm], t_cur + SIXTEENTH, 0.11, 98)
        if i % 4 == 0:
            root = ["G2", "E2", "C3", "D3"][(i // 4) % 4]
            mb.note(2, NOTE[root], t_cur, 0.55, 104)
            mb.note(8, NOTE[root] + 12, t_cur + EIGHTH, 0.20, 90)
        if i % 2 == 0:
            mb.note(11, NOTE["A5" if i % 4 == 0 else "D6"], t_cur, 0.05, 86)
        if i % 4 == 2:
            mb.note(14, NOTE[nm] - 12 if NOTE[nm] >= 84 else NOTE[nm], t_cur, 0.24, 82)
        t_cur += EIGHTH
        i += 1

    # ==================================================================
    # BEAT 4 (8.000 - 11.167s): Rising staccato string ostinato (pain shoots UP T10-L1!)
    # ==================================================================
    asc = ["D4", "E4", "G4", "A4", "B4", "D5", "E5", "G5", "A5", "B5", "D6", "Eb6", "D6", "E6", "G6"]
    t_cur, i = b4, 0
    while t_cur < b5 - 0.12:
        nm = asc[min(len(asc) - 1, i)]
        mb.note(1, NOTE[nm] - 12 if NOTE[nm] >= 76 else NOTE[nm], t_cur, 0.12, 98 + min(22, i * 2))
        mb.note(0, NOTE[nm] - 12 if NOTE[nm] >= 79 else NOTE[nm], t_cur, 0.10, 104)
        mb.note(5, NOTE[nm], t_cur + SIXTEENTH, 0.11, 96)
        if i % 2 == 0:
            mb.note(2, NOTE["A2" if i < 8 else "D3"], t_cur, 0.16, 108)
            mb.note(3, NOTE["A2" if i < 8 else "D3"], t_cur, 0.14, 104 + min(18, i))
        if i == 7:
            # Stomach alarm French horn + tubular bell ping!
            mb.chord(13, [NOTE["D4"], NOTE["Eb4"], NOTE["A4"]], t_cur, 0.36, 110)
            mb.note(12, NOTE["A4"], t_cur, 0.55, 106)
        if i >= 12:
            mb.note(1, NOTE["D5" if i % 2 == 0 else "Eb5"], t_cur, 0.10, 112)
        t_cur += EIGHTH
        i += 1
    mb.note(11, NOTE["B5"], b5 - 0.08, 0.06, 114)

    # ==================================================================
    # BEAT 5 (11.167 - 14.333s): Tight escalating comedic tension (11.3-13.0s) -> *ma* -> resonant 0.85s GAAAN!!
    # ==================================================================
    mb.note(9, CRASH, b5, 0.58, 94)
    # Tight chromatic/dominant rising tension lead-in (snappy staccato pizz + bassoon + timpani crescendo!)
    tension_steps = [
        (11.24, "G4", 88), (11.42, "A4", 90), (11.60, "B4", 94), (11.78, "C5", 98),
        (11.96, "C#5", 102), (12.14, "D5", 106), (12.32, "Eb5", 110), (12.48, "E5", 114),
        (12.64, "F5", 116), (12.78, "F#5", 120), (12.92, "G5", 122), (13.02, "A5", 124),
    ]
    for idx, (ts, nm, vel) in enumerate(tension_steps):
        if ts >= drop_hit - 0.22:
            break
        mb.note(0, NOTE[nm], ts, 0.11, vel)
        mb.note(8, NOTE[nm] - 12, ts, 0.12, max(82, vel - 6))
        mb.note(1, NOTE[nm] - 12, ts, 0.12, max(80, vel - 10))
        if idx % 2 == 0:
            mb.note(2, NOTE["G2" if idx < 6 else "D2"], ts, 0.15, vel - 4)
            mb.note(3, NOTE["G2" if idx < 6 else "D3"], ts, 0.13, vel)
        if idx >= 8:
            mb.note(14, NOTE[nm], ts, 0.10, vel - 8)
            mb.note(10, NOTE["D3"], ts, 0.11, vel)

    # NOTE: 13.15-13.33s intentionally silent *ma*! Resonant 0.85s GAAAN!! fires in apply_punchline_drop()
    # Post-GAAAN dry comedic woodwind/pizzicato recovery right into Beat 6
    mb.note(8, NOTE["D3"], 14.08, 0.18, 92)
    mb.note(0, NOTE["G4"], 14.12, 0.15, 96)

    # ==================================================================
    # BEAT 6 (14.333 - 17.000s): Relief koto/flute/pizzicato -> sudden loop whoosh!
    # ==================================================================
    b6_mel = [
        (b6 + 0.04, "G4"), (b6 + 0.24, "A4"), (b6 + 0.44, "B4"), (b6 + 0.64, "D5"),
        (b6 + 0.84, "G5"), (b6 + 1.04, "E5"), (b6 + 1.24, "D5"), (b6 + 1.44, "B4"),
        (b6 + 1.64, "D5"), (b6 + 1.84, "E5"), (b6 + 2.04, "G5"),
    ]
    for idx, (ts, nm) in enumerate(b6_mel):
        mb.note(5, NOTE[nm], ts, 0.18, 100)
        mb.note(14, NOTE[nm], ts, 0.20, 86)
        mb.note(0, NOTE[nm] - 12 if NOTE[nm] >= 72 else NOTE[nm], ts, 0.13, 94)
        if idx % 2 == 0:
            mb.note(2, NOTE["G2" if idx < 6 else "D2"], ts, 0.30, 96)
    # Final tense timpani roll cutoff right before 0.04s soccer-ball thump!
    mb.note(3, NOTE["D3"], 16.68, 0.14, 104)
    mb.note(11, NOTE["D6"], 16.84, 0.06, 112)

    return mb.write(out_midi)


def _synth_soccer_thump(dur_s: float = 0.28) -> np.ndarray:
    """Punchy deep hollow leather soccer-ball thump at 0.04s (zero sharp click ticks)."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    f = 58.0 + 165.0 * np.exp(-t * 32.0)
    body = np.sin(2.0 * np.pi * np.cumsum(f / SR)) * np.exp(-t * 14.5) * 0.98
    harm = 0.34 * np.sin(2.0 * np.pi * 124.0 * t) * np.exp(-t * 24.0)
    rng = np.random.default_rng(744)
    slap = sa._bp(rng.standard_normal(n), 210.0, 1450.0) * np.exp(-t * 42.0) * 0.36
    mono = body + harm + slap
    return np.column_stack([mono, mono])


def _synth_incoming_whoosh(dur_s: float = 0.72) -> np.ndarray:
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur_s
    rng = np.random.default_rng(749)
    air = sa._bp(rng.standard_normal((n, 2)), 460.0, 3200.0, order=2)
    env = (u ** 1.9) * np.minimum(1.0, (1.0 - u) * 14.0 + 0.15)
    return air * env[:, None] * 0.78


def measure_audio(path: Path) -> tuple[str, float, float, float, float, list[str]]:
    eb = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-vn", "-f", "null", "-"],
        capture_output=True, text=True, check=False,
    ).stderr
    i_lufs = re.findall(r"I:\s*(-?[0-9.]+)\s*LUFS", eb)
    lra = re.findall(r"LRA:\s*([0-9.]+)\s*LU", eb)
    tp = re.findall(r"Peak:\s*(-?[0-9.]+)\s*dBFS", eb)
    summary = f"I={i_lufs[-1] if i_lufs else 'N/A'} LUFS | LRA={lra[-1] if lra else 'N/A'} LU | TP={tp[-1] if tp else 'N/A'} dBFS"

    rs = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "silencedetect=noise=-35dB:d=0.25", "-vn", "-f", "null", "-"],
        capture_output=True, text=True, check=False,
    ).stderr
    sils = re.findall(r"silence_end:\s*([0-9.]+)\s*\|\s*silence_duration:\s*([0-9.]+)", rs)
    sil_notes = [f"end={e}s({d}s)" for e, d in sils]

    data, sr = sf.read(str(path), always_2d=True)
    mono = np.mean(data, axis=1)
    sos = butter(4, [200.0 / (sr * 0.5), 2500.0 / (sr * 0.5)], btype="band", output="sos")
    mid = sosfilt(sos, mono)

    def db(x: float) -> float:
        return 20.0 * np.log10(max(float(x), 1e-12))

    h = mid[: int(1.6 * sr)]
    return (
        summary,
        db(np.sqrt(np.mean(h ** 2))),
        db(np.max(np.abs(h))),
        db(np.sqrt(np.mean(mid ** 2))),
        db(np.max(np.abs(mid))),
        sil_notes,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Build & master Ep 07 v4.4 Authentic Anime Comedy OST.")
    parser.add_argument("--out", default=str(ROOT / "tmp" / "ep07_v44_audio" / "ep07_v44_final_mix.wav"))
    parser.add_argument("--foley-config", default="", help="JSON list of {file, filter} for trimmed Flow clips")
    parser.add_argument("--mid-lift-db", type=float, default=-1.5)
    parser.add_argument("--sub-trim-db", type=float, default=3.0)
    parser.add_argument("--target-lufs", type=float, default=-14.0)
    parser.add_argument("--target-lra", type=float, default=2.2)
    parser.add_argument("--tp-db", type=float, default=-1.5)
    parser.add_argument("--limiter-limit", type=float, default=0.80)
    parser.add_argument("--synth-only", action="store_true")
    args = parser.parse_args()

    out_mix = Path(args.out)
    work = out_mix.parent
    work.mkdir(parents=True, exist_ok=True)

    cuts = {
        "b2": 1.833,
        "b3": 4.833,
        "b4": 8.000,
        "b5": 11.167,
        "b6": 14.333,
        "drop_hit": 13.330,
    }

    # 1. Compose & render STRICT v4.4 orchestral + Japanese comedy MIDI (GeneralUser-GS.sf2 preferred!)
    midi_path = work / "ep07_v44_anime_comedy.mid"
    fs_wav = work / "ep07_v44_fluidsynth.wav"
    compose_ep07_v44_midi(midi_path, cuts)
    # Double-check zero banned presets
    banned = ms.check_midi_banned_programs(midi_path)
    if banned:
        raise RuntimeError(f"v4.4 BANNED PRESET LEAK: {banned}")
    sf_used = ms.find_soundfont()
    print(f"OK  SOUNDFONT_V44: {sf_used.name} | BANNED_GM_HITS: 0")

    ms.render_midi_to_wav(midi_path, fs_wav, sr=SR, gain=0.90, reverb=False, chorus=False, polish=True, wet_mix=0.25, strict_v44=True)

    fs_data, sr_in = sf.read(str(fs_wav), always_2d=True)
    if sr_in != SR:
        raise RuntimeError(f"Expected {SR}Hz, got {sr_in}Hz")
    n_target = int(round(DURATION_S * SR))
    music = np.zeros((n_target, 2), dtype=np.float64)
    n_copy = min(n_target, fs_data.shape[0])
    music[:n_copy, :2] = fs_data[:n_copy, :2] if fs_data.shape[1] >= 2 else np.repeat(fs_data[:n_copy, :1], 2, axis=1)
    pk = float(np.max(np.abs(music))) + 1e-9
    music = (music / pk) * 0.86

    # Dramatic Anime Comedy Dynamic Arc (hits LRA 1.6-2.8 LU & bright 0-1.6s phone hook!)
    music[0 : int(cuts["b2"] * SR)] *= 1.02
    music[int(cuts["b2"] * SR) : int(cuts["b3"] * SR)] *= 1.32
    music[int(cuts["b3"] * SR) : int(cuts["b4"] * SR)] *= 0.88
    music[int(cuts["b4"] * SR) : int(cuts["b5"] * SR)] *= 1.12
    music[int(cuts["b5"] * SR) : int(cuts["drop_hit"] * SR)] *= 1.08
    music[int(cuts["b6"] * SR) :] *= 0.78

    # 2. Layer real CC0 anime SFX + punchier hollow soccer thump (zero sharp pop click at 0.04s!) + loop whoosh
    sfx_buf = np.zeros((n_target, 2), dtype=np.float64)
    sa._place(sfx_buf, _synth_soccer_thump(0.28), 0.04, gain=1.68)
    sa._place(sfx_buf, _synth_incoming_whoosh(0.68), 16.28, gain=0.88)

    sfx_plan = [
        ("don",      cuts["b2"],   0.0,  0.00),  # 1 SEC LATER stomach agony slam!
        ("slash",    cuts["b3"],  -1.8,  0.18),  # mangaDiagonalSlash into X-ray
        ("plop",     5.40,        -2.5,  0.08),  # kidney orbs drop
        ("whoosh",   cuts["b4"],  -1.6, -0.18),  # speedLineSweep
        ("sting",    9.20,        -1.5,  0.00),  # pain bolt hits stomach alarm
        ("hyoshigi", cuts["b5"],  -1.5,  0.12),  # panelTear into free-kick wall
        ("kiran",    14.55,       -3.5,  0.10),  # shaky relief thumbs-up
        ("whoosh",   16.30,       -1.8,  0.22),  # low incoming ball
    ]
    used_sfx = []
    for key, t_cut, g_db, pan in sfx_plan:
        used_sfx.append(f"{key}({asfx.place_anime_sfx(sfx_buf, key, t_cut, fps=FPS, gain_db=g_db, pan=pan)})")
    print("OK  ANIME_SFX:", ", ".join(used_sfx))

    t_all = np.arange(n_target, dtype=np.float64) / SR
    sub_anchor = np.sin(2.0 * np.pi * 73.42 * t_all) * 0.045  # D2 warm anchor
    bed = music + sfx_buf * 0.65 + np.column_stack([sub_anchor, sub_anchor])
    bed = sa.ensure_bed_floor(bed, floor_db=-26.0, base_hz=73.42, seed=744)

    # 3. v4.4 punchline_drop: 0.18s *ma* (13.15-13.33s) -> heavy resonant 0.85s GAAAN!! orchestral/bell chord!
    drop_tag = bea.apply_punchline_drop(
        bed,
        asfx,
        hit_t=cuts["drop_hit"],
        fps=FPS,
        mute_dur=0.18,
        floor_db=-34.0,
        sfx_key="gaan_resonant_v44",
        gain_db=0.5,
        lead_frames=-1,
        root_hz=73.42,
        tail_s=0.85,
    )
    print(f"OK  PUNCHLINE_DROP_V44: gaan_resonant_v44@{cuts['drop_hit']:.3f}s mute=0.18s ({drop_tag})")

    synth_wav = work / "ep07_v44_synth_bed.wav"
    sf.write(str(synth_wav), sa.soft_limit(bed), SR, subtype="PCM_16")

    # 4. Foreground Flow Foley (+3 to +6 dB presence relative to bed)
    foley_paths: list[Path] = []
    if not args.synth_only and args.foley_config and Path(args.foley_config).is_file():
        items = json.loads(Path(args.foley_config).read_text(encoding="utf-8"))
        for idx, item in enumerate(items):
            src = Path(item["file"])
            if not src.is_absolute():
                src = ROOT / src
            if not src.exists():
                print(f"WARN: foley missing: {src}")
                continue
            out_w = work / f"foley_{idx}.wav"
            r = subprocess.run([
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(src), "-af", str(item["filter"]),
                "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(out_w),
            ], capture_output=True, text=True, check=False)
            if r.returncode == 0 and out_w.is_file():
                foley_paths.append(out_w)

    pre_master = work / "ep07_v44_pre_master.wav"
    if foley_paths:
        sa.mix_with_flow_audio(synth_wav, foley_paths, pre_master, drone_db=0.0)
        print(f"OK  FLOW_FOLEY: blended {len(foley_paths)} stream(s) (+foreground presence)")
    else:
        pre_master.write_bytes(synth_wav.read_bytes())

    sa.master_audio(
        pre_master,
        out_mix,
        target_lufs=args.target_lufs,
        target_lra=args.target_lra,
        tp_db=args.tp_db,
        limiter_limit=args.limiter_limit,
        mid_lift_db=args.mid_lift_db,
        sub_trim_db=args.sub_trim_db,
    )

    # Post-master precision comedic *ma* dip [13.150, 13.288] -> <= -29 dBFS before heavy GAAAN!! slams at -1f
    m_arr, m_sr = sf.read(str(out_mix), always_2d=True)
    d0 = int(round(13.150 * m_sr))
    d1 = int(round(13.288 * m_sr))
    fade = min(int(0.014 * m_sr), max(1, (d1 - d0) // 4))
    env = np.full(d1 - d0, 0.20, dtype=np.float64)
    env[:fade] = np.linspace(1.0, 0.20, fade)
    env[-fade:] = np.linspace(0.20, 1.0, fade)
    m_arr[d0:d1] *= env[:, None]
    sf.write(str(out_mix), m_arr.astype(np.float32), m_sr, subtype="PCM_16")

    eb, h_rms, h_pk, f_rms, f_pk, sils = measure_audio(out_mix)
    print(f"EBUR128: {eb}")
    print(f"MIDBAND_0_1.6s (200-2500Hz): RMS={h_rms:.2f} dBFS | PEAK={h_pk:.2f} dBFS")
    print(f"MIDBAND_FULL (0-17s):        RMS={f_rms:.2f} dBFS | PEAK={f_pk:.2f} dBFS")
    print(f"SILENCE_DIPS(<-35dB,>0.25s): {sils if sils else 'NONE'}")

    arr, sr = sf.read(str(out_mix), always_2d=True)
    mono = np.mean(arr, axis=1)
    pre_rms = 20.0 * np.log10(max(1e-12, float(np.sqrt(np.mean(mono[int(12.50 * sr) : int(13.10 * sr)] ** 2)))))
    drop_rms = 20.0 * np.log10(max(1e-12, float(np.sqrt(np.mean(mono[int(13.16 * sr) : int(13.28 * sr)] ** 2)))))
    hit_rms = 20.0 * np.log10(max(1e-12, float(np.sqrt(np.mean(mono[int(13.29 * sr) : int(13.85 * sr)] ** 2)))))
    tail_rms = 20.0 * np.log10(max(1e-12, float(np.sqrt(np.mean(mono[int(13.85 * sr) : int(14.10 * sr)] ** 2)))))
    print(f"GAAAN_RESONANT_CHECK: pre={pre_rms:.2f} -> ma_dip={drop_rms:.2f} -> hit_0.56s={hit_rms:.2f} -> tail_0.80s={tail_rms:.2f} dBFS (dip={drop_rms - pre_rms:.2f} dB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
