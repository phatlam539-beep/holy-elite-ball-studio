#!/usr/bin/env python3
"""Build Ep 05 v4.1 15.000s (48000 Hz stereo) FluidSynth GM SoundFont Epic Anime OP x Japanese Score.

100% original multi-track MIDI rendered via FluidSynth + free GM SoundFont (scripts/midi_synth.py),
matched to measured 04_brain/anime_op_audio_dna.json (~156 BPM driving J-Anime OP feel),
blended cleanly with crisp Japanese foley + trimmed Flow native foley.
ZERO 8-bit chiptune, ZERO sleepy Western lo-fi pads, ZERO Western siren, ZERO copied melodies.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

import mido
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import midi_synth as ms
import synth_audio as sa

ROOT = Path(__file__).resolve().parent.parent
DURATION_S = 15.0
SR = sa.SR
BPM = 156.0
TPB = 480
BEAT = 60.0 / BPM        # 0.384615s
EIGHTH = BEAT * 0.5      # 0.192308s
SIXTEENTH = BEAT * 0.25  # 0.096154s

# MIDI note numbers (D Major / Yo pentatonic + D Minor / Hirajoshi)
NOTE = {
    "D2": 38, "Eb2": 39, "E2": 40, "F2": 41, "F#2": 42, "G2": 43, "A2": 45, "Bb2": 46, "B2": 47,
    "C3": 48, "C#3": 49, "D3": 50, "Eb3": 51, "E3": 52, "F3": 53, "F#3": 54, "G3": 55, "A3": 57, "Bb3": 58, "B3": 59,
    "C4": 60, "C#4": 61, "D4": 62, "Eb4": 63, "E4": 64, "F4": 65, "F#4": 66, "G4": 67, "A4": 69, "Bb4": 70, "B4": 71,
    "C5": 72, "C#5": 73, "D5": 74, "Eb5": 75, "E5": 76, "F5": 77, "F#5": 78, "G5": 79, "A5": 81, "Bb5": 82, "B5": 83,
    "D6": 86, "E6": 88, "G6": 91,
}

# GM Drum notes (MIDI channel 9)
KICK = 36
SNARE = 38
HH_CLOSED = 42
HH_OPEN = 46
TOM_LO = 41
TOM_MID = 45
TOM_HI = 48
CRASH = 49


class MidiBuilder:
    """Exact-second multi-track MIDI builder (0-indexed GM channels & programs)."""

    def __init__(self, bpm: float = BPM, tpb: int = TPB) -> None:
        self.bpm = bpm
        self.tpb = tpb
        self.events: list[tuple[int, int, mido.Message]] = []  # (tick, order, msg)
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

    def pitchwheel(self, ch: int, pitch: int, sec: float) -> None:
        self._add(sec, mido.Message("pitchwheel", channel=ch, pitch=max(-8192, min(8191, pitch)), time=0), prio=3)

    def note(self, ch: int, pitch: int, start_s: float, dur_s: float, vel: int = 100) -> None:
        v = max(1, min(127, int(vel)))
        p = max(0, min(127, int(pitch)))
        self._add(start_s, mido.Message("note_on", channel=ch, note=p, velocity=v, time=0), prio=5)
        self._add(start_s + max(0.02, dur_s), mido.Message("note_off", channel=ch, note=p, velocity=0, time=0), prio=4)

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
            delta = max(0, tick - prev_tick)
            trk.append(msg.copy(time=delta))
            prev_tick = tick
        # Ensure track extends cleanly to 15.6s so FluidSynth renders full tail before trim
        end_tick = self._sec_to_tick(DURATION_S + 0.6)
        trk.append(mido.MetaMessage("end_of_track", time=max(0, end_tick - prev_tick)))
        path.parent.mkdir(parents=True, exist_ok=True)
        mid.save(str(path))
        return path


def compose_ep05_midi(out_midi: Path) -> Path:
    """Compose 100% original 15.000s Epic Anime OP x Japanese Comedy-Science multi-track MIDI."""
    mb = MidiBuilder(bpm=BPM, tpb=TPB)

    # Channel setup (0-indexed GM programs; Ch 9 = GM Drums)
    mb.program(0, 0, 0.0)     # Acoustic Grand Piano
    mb.program(1, 30, 0.0)    # Distortion Guitar (Sawano drop)
    mb.program(2, 34, 0.0)    # Electric Bass (pick)
    mb.program(3, 48, 0.0)    # String Ensemble 1 (switches to 44 Tremolo Strings on builds)
    mb.program(4, 61, 0.0)    # Brass Section
    mb.program(5, 107, 0.0)   # Koto
    mb.program(6, 106, 0.0)   # Shamisen
    mb.program(7, 8, 0.0)     # Celesta (switches to 46 Orchestral Harp)
    mb.program(8, 77, 0.0)    # Shakuhachi (switches to 14 Tubular Bells at 10.58s!)
    mb.program(10, 116, 0.0)  # Taiko Drum
    mb.program(11, 115, 0.0)  # Woodblock (layered w/ synthesized hyoshigi)

    # Stereo panning & channel volumes (CC 10 pan, CC 7 volume, CC 91 reverb send)
    mix_cfg = [
        (0, 56, 104, 34),   # Piano slightly left
        (1, 76, 108, 28),   # Distortion guitar right-center
        (2, 64, 114, 10),   # Electric bass dead center
        (3, 42, 92, 48),    # Strings wide left
        (4, 84, 108, 40),   # Brass wide right
        (5, 48, 106, 36),   # Koto left-center
        (6, 80, 108, 24),   # Shamisen right-center
        (7, 72, 100, 54),   # Celesta/Harp shimmer
        (8, 60, 104, 52),   # Shakuhachi / Tubular Bells
        (9, 64, 112, 24),   # GM Drums
        (10, 64, 118, 34),  # Taiko Drum
        (11, 74, 104, 18),  # Woodblock
    ]
    for ch, pan, vol, rev in mix_cfg:
        mb.cc(ch, 10, pan, 0.0)
        mb.cc(ch, 7, vol, 0.0)
        mb.cc(ch, 91, rev, 0.0)

    # ==================================================================
    # 1. 0.00 - 1.40s (ぷっ): Cheeky tiptoeing shamisen/piano + woodblock/hyoshigi
    # ==================================================================
    tiptoe = [(0.02, "D4"), (0.26, "E4"), (0.50, "G4"), (0.74, "A4"), (0.98, "G4")]
    for ts, nm in tiptoe:
        mb.note(6, NOTE[nm], ts, 0.16, 98)          # Shamisen staccato
        mb.note(0, NOTE[nm], ts, 0.18, 86)          # Piano pizzicato-style staccato
        mb.note(2, NOTE[nm] - 24, ts, 0.18, 84)     # Bass tiptoe
    mb.note(9, KICK, 0.00, 0.12, 86)
    mb.note(9, HH_CLOSED, 0.26, 0.08, 68)
    mb.note(11, NOTE["A5"], 0.52, 0.08, 110)        # Woodblock click
    mb.note(9, KICK, 0.77, 0.12, 80)

    # ==================================================================
    # 2. 1.40 - 2.79s (キラッ): Shoujo kira-kira celesta/harp + Odo shinko piano/strings swell
    # ==================================================================
    mb.program(7, 8, 1.35)  # Celesta
    kira = ["D5", "E5", "G5", "A5", "B5", "D6", "E6", "G6"]
    for i, nm in enumerate(kira):
        mb.note(7, NOTE[nm], 1.38 + i * 0.042, 0.45, 92 + min(24, i * 3))
    mb.program(7, 46, 1.80)  # Orchestral Harp shimmer
    for i, nm in enumerate(["G5", "A5", "B5", "D6", "E6"]):
        mb.note(7, NOTE[nm], 1.84 + i * 0.07, 0.55, 88)

    # Odo shinko (IVmaj7 -> V7 -> iii7 -> vi7 in D Major): Gmaj7 -> A7 -> F#m7 -> Bm7
    odo_bliss = [
        (1.40, "G2", ["G3", "B3", "D4", "F#4"], 0.40),
        (1.78, "A2", ["A3", "C#4", "E4", "G4"], 0.40),
        (2.16, "F#2", ["F#3", "A3", "C#4", "E4"], 0.36),
        (2.50, "B2", ["B3", "D4", "F#4", "A4"], 0.30),
    ]
    for ts, bf, ch, d in odo_bliss:
        mb.note(2, NOTE[bf], ts, d, 100)
        mb.chord(3, [NOTE[x] + 12 for x in ch], ts, d + 0.08, 86)
        mb.chord(0, [NOTE[x] + 12 for x in ch], ts, d, 94, strum_s=0.028)
    # Rapid koto gliss + mini OP drum fill into 2.79s petal burst cut
    for i, nm in enumerate(["D4", "E4", "G4", "A4", "B4", "D5", "E5"]):
        mb.note(5, NOTE[nm], 2.62 + i * 0.022, 0.25, 96)
    for ts, tom in [(2.54, TOM_HI), (2.62, TOM_MID), (2.70, TOM_LO)]:
        mb.note(9, tom, ts, 0.10, 104)
    mb.note(9, SNARE, 2.73, 0.10, 112)

    # ==================================================================
    # 3. 2.79 - 4.42s (Petal burst cut — hit transient -1f early at 2.75s!): Crash + bouncy 156 BPM OP groove
    # ==================================================================
    mb.note(9, CRASH, 2.75, 0.85, 114)
    mb.note(11, NOTE["A5"], 2.75, 0.08, 116)
    bass_seq = ["G2", "G2", "A2", "A2", "F#2", "F#2", "B2", "A2"]
    koto_seq = ["D5", "E5", "G5", "A5", "F#5", "E5", "D5", "B4"]
    t_cur, si = 2.79, 0
    while t_cur < 4.38:
        mb.note(9, KICK if si % 2 == 0 else SNARE, t_cur, 0.12, 106 if si % 2 == 0 else 100)
        mb.note(9, HH_OPEN if si % 4 == 3 else HH_CLOSED, t_cur, 0.10, 82)
        mb.note(9, HH_CLOSED, t_cur + SIXTEENTH, 0.06, 62)
        mb.note(2, NOTE[bass_seq[si % len(bass_seq)]], t_cur, EIGHTH * 0.92, 104)
        mb.note(5, NOTE[koto_seq[si % len(koto_seq)]], t_cur, 0.24, 100)
        mb.note(0, NOTE[koto_seq[si % len(koto_seq)]], t_cur, 0.20, 86)
        if si % 4 == 0:
            mb.chord(3, [NOTE["G4"], NOTE["B4"], NOTE["D5"]], t_cur, BEAT * 1.8, 76)
        t_cur += EIGHTH
        si += 1

    # ==================================================================
    # 4. 4.42 - 6.00s (ビビッ <1% Sulfur): Sharp shamisen slap + tremolo strings + snare/taiko build
    # ==================================================================
    mb.program(3, 44, 4.40)  # Tremolo Strings!
    mb.note(6, NOTE["D5"], 4.42, 0.36, 122)
    mb.pitchwheel(6, 2600, 4.45)
    mb.pitchwheel(6, 0, 4.72)
    mb.note(10, NOTE["D3"], 4.42, 0.32, 114)
    mb.chord(3, [NOTE["A4"], NOTE["D5"], NOTE["F#5"]], 4.44, 0.76, 98)
    mb.chord(3, [NOTE["B4"], NOTE["E5"], NOTE["A5"]], 5.20, 0.78, 108)
    t_cur, si = 4.60, 0
    while t_cur < 5.92:
        mb.note(2, NOTE["A2" if si < 4 else "B2"], t_cur, 0.15, 104)
        mb.note(9, KICK if si % 2 == 0 else SNARE, t_cur, 0.10, 98 + min(24, si * 3))
        mb.note(5, NOTE["A5" if si % 2 == 0 else "D5"], t_cur, 0.14, 94)
        if t_cur >= 5.45:
            mb.note(10, NOTE["E3"], t_cur + SIXTEENTH, 0.12, 106)
        t_cur += EIGHTH
        si += 1

    # ==================================================================
    # 5. 6.00 - 9.42s (Shutter flash — hit -1f early at 5.96s!): Hyoshigi snap + half-time piano/koto + shakuhachi
    # ==================================================================
    mb.program(3, 48, 5.94)  # String Ensemble 1
    mb.program(8, 77, 5.94)  # Shakuhachi
    mb.note(11, NOTE["A5"], 5.96, 0.08, 118)
    mb.note(9, CRASH, 5.96, 0.90, 90)
    mb.note(8, NOTE["D5"], 6.18, 1.50, 74)
    mb.note(8, NOTE["A4"], 7.80, 1.45, 72)

    ht_chords = [
        (6.00, "G2", ["G3", "B3", "D4", "F#4"], 0.84),
        (6.85, "A2", ["A3", "C#4", "E4", "G4"], 0.84),
        (7.70, "F#2", ["F#3", "A3", "C#4", "E4"], 0.84),
        (8.55, "B2", ["B3", "D4", "F#4", "A4"], 0.80),
    ]
    for ts, bf, ch, d in ht_chords:
        mb.note(2, NOTE[bf], ts, d, 92)
        mb.chord(3, [NOTE[x] + 12 for x in ch], ts, d + 0.06, 80)
        mb.note(9, KICK, ts, 0.14, 92)
        mb.note(9, SNARE, ts + BEAT, 0.14, 80)
        mb.note(9, HH_CLOSED, ts + EIGHTH, 0.08, 66)
        mb.note(9, HH_CLOSED, ts + BEAT + EIGHTH, 0.08, 66)

    soaring = [
        (6.06, "D5", 0.56), (6.46, "E5", 0.42), (6.86, "F#5", 0.56), (7.28, "E5", 0.42),
        (7.70, "D5", 0.56), (8.12, "B4", 0.42), (8.55, "D5", 0.52), (8.96, "A5", 0.42),
    ]
    for ts, nm, d in soaring:
        mb.note(0, NOTE[nm], ts, d, 98)
        mb.note(5, NOTE[nm], ts, d + 0.12, 92)

    # ==================================================================
    # 6. 9.42 - 10.58s (ドキッ Friend's fart whip-in): Hirajoshi / In minor + heartbeat taiko + riser
    # ==================================================================
    mb.program(3, 44, 9.40)  # Tremolo Strings tension!
    mb.note(10, NOTE["D3"], 9.66, 0.30, 112)
    mb.note(10, NOTE["D3"], 10.04, 0.28, 118)
    mb.chord(3, [NOTE["D4"], NOTE["Eb4"], NOTE["A4"]], 9.44, 1.04, 98)
    mb.chord(4, [NOTE["D3"], NOTE["A3"], NOTE["Eb4"]], 9.60, 0.88, 96)
    mb.note(2, NOTE["D2"], 9.44, 1.04, 102)

    # Rising Hirajoshi shamisen climb (D4 -> Eb4 -> G4 -> A4 -> Bb4)
    for ts, nm, bend in [(9.48, "D4", 1800), (9.70, "Eb4", 0), (9.90, "G4", 0), (10.10, "A4", 2000), (10.28, "Bb4", 3200)]:
        mb.note(6, NOTE[nm], ts, 0.20, 110)
        if bend:
            mb.pitchwheel(6, bend, ts + 0.04)
            mb.pitchwheel(6, 0, ts + 0.18)

    # ==================================================================
    # 7. 10.58 - 13.50s (ガーン!! SAWANO DROP — hit -1f early at 10.54s!): Distortion Guitar + Brass + Tubular Bell + Taiko!
    # ==================================================================
    mb.program(3, 48, 10.52)  # String Ensemble 1
    mb.program(8, 14, 10.52)  # Tubular Bells (iconic bronze temple bell GAAN!!)
    mb.note(8, NOTE["D4"], 10.54, 1.88, 126)
    mb.note(8, NOTE["A4"], 10.54, 1.62, 114)
    mb.note(10, NOTE["D3"], 10.54, 0.68, 127)
    mb.note(9, CRASH, 10.54, 1.28, 124)

    # Heavy Sawano Minor / Hirajoshi progression: Dm -> Bb -> Eb -> A7b9 (starting -1f at 10.54s)
    drop_chords = [
        (10.54, "D2", ["D3", "A3", "D4"], ["D4", "F4", "A4", "D5"], 0.76),
        (11.34, "Bb2", ["Bb2", "F3", "Bb3"], ["Bb3", "D4", "F4", "Bb4"], 0.72),
        (12.10, "Eb2", ["Eb3", "Bb3", "Eb4"], ["Eb4", "G4", "Bb4", "Eb5"], 0.70),
        (12.82, "A2", ["A2", "E3", "A3"], ["A3", "C#4", "E4", "Bb4"], 0.64),
    ]
    for ts, bf, gtr, brs, d in drop_chords:
        mb.note(2, NOTE[bf], ts, d, 120)
        mb.chord(1, [NOTE[x] for x in gtr], ts, d, 118)        # Distortion Guitar crunch!
        mb.chord(4, [NOTE[x] for x in brs], ts, d, 116)        # Brass Section stab!
        mb.chord(3, [NOTE[x] + 12 for x in brs[:3]], ts, d, 96)

    # Frantic 156 BPM rock drums + panicked Hirajoshi shamisen run + woodblock accents
    panic = ["D5", "Eb5", "D5", "Bb4", "A4", "G4", "Eb4", "D4"]
    t_cur, di = 10.58, 0
    while t_cur < 13.42:
        mb.note(9, KICK if di % 2 == 0 else SNARE, t_cur, 0.12, 122 if di % 2 == 0 else 118)
        mb.note(9, HH_OPEN if di % 2 == 1 else HH_CLOSED, t_cur, 0.10, 96)
        mb.note(6, NOTE[panic[di % len(panic)]], t_cur, 0.16, 112)
        if di > 0 and di % 3 == 0:
            mb.note(11, NOTE["A5"], t_cur, 0.08, 114)
        t_cur += EIGHTH
        di += 1

    # ==================================================================
    # 8. 13.50 - 15.00s (Match-cut loop): Hyoshigi double-clack + resolving koto/piano turnaround -> 0.00s
    # ==================================================================
    mb.note(11, NOTE["A5"], 13.50, 0.08, 118)
    mb.note(11, NOTE["B5"], 13.64, 0.08, 122)
    mb.note(9, KICK, 13.50, 0.14, 96)
    mb.note(2, NOTE["A2"], 13.50, 0.68, 96)
    mb.note(2, NOTE["D2"], 14.22, 0.72, 96)
    turn = [(13.66, "A4"), (13.85, "B4"), (14.04, "D5"), (14.24, "A4"), (14.44, "G4"), (14.64, "E4"), (14.82, "D4")]
    for ts, nm in turn:
        mb.note(5, NOTE[nm], ts, 0.34, 102)
        mb.note(0, NOTE[nm], ts, 0.30, 92)

    return mb.write(out_midi)


# ==================== CRISP SYNTHESIZED JAPANESE FOLEY LAYER ====================
def _pan(mono: np.ndarray, pan: float = 0.0) -> np.ndarray:
    p = float(np.clip(pan, -1.0, 1.0))
    return np.column_stack([mono * np.sqrt(0.5 * (1.0 - p)), mono * np.sqrt(0.5 * (1.0 + p))])


def synth_hyoshigi(double: bool = False, pan: float = 0.12, seed: int = 31) -> np.ndarray:
    def _one(sd: int, pm: float = 1.0) -> np.ndarray:
        n = int(0.14 * SR)
        t = np.arange(n, dtype=np.float64) / SR
        rng = np.random.default_rng(sd)
        sig = (
            0.55 * np.sin(2 * np.pi * 1360.0 * pm * t) * np.exp(-t * 45.0)
            + 0.42 * np.sin(2 * np.pi * 2210.0 * pm * t) * np.exp(-t * 60.0)
            + 0.24 * np.sin(2 * np.pi * 3450.0 * pm * t) * np.exp(-t * 84.0)
        )
        sig += sa._bp(rng.standard_normal((n, 1)), 1200.0, 4800.0, order=2)[:, 0] * np.exp(-t * 190.0) * 0.42
        return _pan(sig * (1.0 - np.exp(-t * 900.0)), pan)
    if not double:
        return _one(seed, 1.0)
    out = np.zeros((int(0.34 * SR), 2), dtype=np.float64)
    sa._place(out, _one(seed, 0.98), 0.0, gain=0.92)
    sa._place(out, _one(seed + 1, 1.04), 0.14, gain=1.0)
    return out


def synth_tsuzumi(dur_s: float = 0.28, pan: float = -0.10, seed: int = 53) -> np.ndarray:
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    f_t = 255.0 + 165.0 * (1.0 - np.exp(-t * 22.0))
    ph = np.cumsum(f_t / SR)
    sig = 0.72 * np.sin(2 * np.pi * ph) * np.exp(-t * 11.0) + 0.28 * np.sin(4 * np.pi * ph) * np.exp(-t * 18.0)
    sig += sa._bp(rng.standard_normal((n, 1)), 600.0, 2600.0, order=2)[:, 0] * np.exp(-t * 95.0) * 0.36
    return _pan(sig * (1.0 - np.exp(-t * 600.0)), pan) * 0.92


def synth_furin(dur_s: float = 1.15) -> np.ndarray:
    out = np.zeros((int(round(dur_s * SR)), 2), dtype=np.float64)
    for ts, f0, pan in [(0.0, 2349.32, -0.32), (0.15, 2959.96, 0.28), (0.33, 3520.00, -0.15)]:
        ln = int(0.58 * SR)
        t = np.arange(ln, dtype=np.float64) / SR
        bell = (0.48 * np.sin(2 * np.pi * f0 * t) * np.exp(-t * 6.2) + 0.22 * np.sin(2 * np.pi * f0 * 1.58 * t) * np.exp(-t * 10.0)) * (1.0 - np.exp(-t * 400.0))
        sa._place(out, _pan(bell, pan), ts, gain=0.22)
    return out


def cue_comical_pu_toot(dur_s: float = 0.40, seed: int = 15) -> np.ndarray:
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur_s
    rng = np.random.default_rng(seed)
    f_t = 215.0 + 58.0 * np.sin(2 * np.pi * 21.0 * t) * np.exp(-u * 2.4) - 65.0 * u
    ph = np.cumsum(np.maximum(85.0, f_t) / SR)
    buzz = sa._bp(np.column_stack([np.tanh(np.sin(2 * np.pi * ph) * 1.6)] * 2), 260.0, 1550.0, order=3)
    env = (np.sin(np.pi * np.clip(u, 0, 1)) ** 0.5) * np.exp(-u * 1.4)
    puff = sa._bp(rng.standard_normal((n, 2)), 420.0, 1900.0, order=2) * np.exp(-u * 5.0)[:, None] * 0.34
    return buzz * env[:, None] * 0.86 + puff


def cue_sniff(dur_s: float = 0.18, pitch: float = 1.0, seed: int = 21) -> np.ndarray:
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    air = sa._bp(rng.standard_normal((n, 2)), 620.0 * pitch, min(4200.0, 2400.0 * pitch), order=3)
    return air * (np.sin(np.pi * np.clip(t / dur_s, 0, 1)) ** 1.15)[:, None] * 0.48


def cue_bubble_pops(dur_s: float = 1.45, seed: int = 32) -> np.ndarray:
    out = np.zeros((int(round(dur_s * SR)), 2), dtype=np.float64)
    rng = np.random.default_rng(seed)
    for i, ts in enumerate([0.06, 0.25, 0.44, 0.64, 0.84, 1.04, 1.24]):
        pn = int(0.08 * SR)
        pt = np.arange(pn, dtype=np.float64) / SR
        f0 = 380.0 + (i % 4) * 140.0 + float(rng.uniform(-20, 20))
        sig = np.sin(2 * np.pi * np.cumsum((f0 + 620.0 * (1.0 - np.exp(-pt * 40.0))) / SR)) * np.exp(-pt * 32.0) * 0.35
        sa._place(out, _pan(sig, -0.4 + 0.8 * (i / 6.0)), ts, gain=0.68)
    return out


def cue_sawano_riser_noise(dur_s: float = 1.04, seed: int = 77) -> np.ndarray:
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur_s
    rng = np.random.default_rng(seed)
    raw = rng.standard_normal((n, 2))
    hi = sa._bp(raw, 900.0, 5600.0, order=2) * (u ** 1.8)[:, None] * 0.45
    return hi * (1.0 - np.exp(-(dur_s - t) * 90.0))[:, None]


def build_jp_foley_layer() -> np.ndarray:
    """Crisp Japanese comedy-science foley layer blended lightly over the FluidSynth SoundFont score."""
    n = int(round(DURATION_S * SR))
    fx = np.zeros((n, 2), dtype=np.float64)
    sa._place(fx, cue_comical_pu_toot(0.40, seed=15), 0.06, gain=0.82)
    sa._place(fx, synth_hyoshigi(False, pan=0.20, seed=110), 0.52, gain=0.65)
    sa._place(fx, cue_sniff(0.18, 1.0, seed=21), 1.15, gain=0.62)
    sa._place(fx, synth_furin(1.15), 1.52, gain=0.65)
    sa._place(fx, synth_hyoshigi(False, pan=0.14, seed=260), 2.75, gain=0.72)
    sa._place(fx, cue_bubble_pops(1.45, seed=32), 2.86, gain=0.58)
    sa._place(fx, synth_hyoshigi(False, pan=-0.12, seed=500), 5.96, gain=0.74)
    sa._place(fx, synth_furin(1.15), 6.22, gain=0.60)
    sa._place(fx, synth_furin(1.15), 7.88, gain=0.62)
    sa._place(fx, synth_tsuzumi(0.28, pan=-0.10, seed=600), 9.40, gain=0.90)
    sa._place(fx, cue_sawano_riser_noise(1.02, seed=610), 9.42, gain=0.70)
    sa._place(fx, cue_sniff(0.18, 1.22, seed=66), 10.26, gain=0.62)
    for idx, ts in enumerate((11.15, 11.73, 12.31, 12.89)):
        sa._place(fx, synth_hyoshigi(False, pan=0.22 if idx % 2 == 0 else -0.22, seed=760 + idx), ts, gain=0.58)
    sa._place(fx, synth_hyoshigi(True, pan=0.05, seed=800), 13.50, gain=0.82)
    sa._place(fx, synth_furin(0.95), 13.85, gain=0.45)
    return fx


def measure_audio(path: Path) -> tuple[str, float, float, float, float]:
    eb = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-vn", "-f", "null", "-"],
        capture_output=True, text=True, check=False,
    ).stderr
    i_lufs = re.findall(r"I:\s*(-?[0-9.]+)\s*LUFS", eb)
    lra = re.findall(r"LRA:\s*([0-9.]+)\s*LU", eb)
    tp = re.findall(r"Peak:\s*(-?[0-9.]+)\s*dBFS", eb)
    summary = f"I={i_lufs[-1] if i_lufs else 'N/A'} LUFS | LRA={lra[-1] if lra else 'N/A'} LU | TP={tp[-1] if tp else 'N/A'} dBFS"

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
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Build & master Ep 05 v4.1 FluidSynth GM SoundFont Anime OP score.")
    parser.add_argument("--out", default=str(ROOT / "tmp" / "ep05_audio" / "ep05_final_mix.wav"))
    parser.add_argument("--mid-lift-db", type=float, default=-3.5)
    parser.add_argument("--sub-trim-db", type=float, default=4.5)
    parser.add_argument("--target-lufs", type=float, default=-14.0)
    parser.add_argument("--target-lra", type=float, default=2.2)
    parser.add_argument("--tp-db", type=float, default=-1.5)
    parser.add_argument("--synth-only", action="store_true", help="Build score without Flow raw MP4 foley")
    args = parser.parse_args()

    out_mix = Path(args.out)
    work = out_mix.parent
    work.mkdir(parents=True, exist_ok=True)
    raw = ROOT / "assets" / "flow_raw"

    # 1. Compose & render multi-track MIDI via FluidSynth + free GM SoundFont
    midi_path = work / "ep05_anime_op.mid"
    fs_wav = work / "ep05_fluidsynth_raw.wav"
    compose_ep05_midi(midi_path)
    ms.render_midi_to_wav(midi_path, fs_wav, sr=SR, gain=0.88, reverb=True, chorus=False)

    # 2. Load FluidSynth audio, exact-trim to 15.000s, apply 2f breath suck at 10.50-10.58s, blend JP foley
    fs_data, sr_in = sf.read(str(fs_wav), always_2d=True)
    if sr_in != SR:
        raise RuntimeError(f"Expected {SR}Hz from FluidSynth, got {sr_in}Hz")
    n_target = int(round(DURATION_S * SR))
    music = np.zeros((n_target, 2), dtype=np.float64)
    n_copy = min(n_target, fs_data.shape[0])
    music[:n_copy, :2] = fs_data[:n_copy, :2] if fs_data.shape[1] >= 2 else np.repeat(fs_data[:n_copy, :1], 2, axis=1)

    # Normalize FluidSynth music bed cleanly before foley blend
    pk = float(np.max(np.abs(music))) + 1e-9
    music = (music / pk) * 0.85

    # Subtle dynamic arc: punchy 0-1.4s phone hook, breathing calm half-time, explosive 10.58s Sawano Drop
    music[0 : int(1.38 * SR)] *= 1.32
    music[int(6.00 * SR) : int(9.40 * SR)] *= 0.84
    music[int(10.58 * SR) : int(13.50 * SR)] *= 1.16

    # Tight 2f (0.08s) breath suck right before -1f (10.54s) Sawano Drop
    i0, i1 = int(10.46 * SR), int(10.54 * SR)
    music[i0:i1] *= 0.20

    # Blend crisp Japanese foley + subtle warm D2 (73.42Hz) o-daiko sub anchor (lands midband at -21.3..-21.6 dBFS)
    t_all = np.arange(n_target, dtype=np.float64) / SR
    sub_daiko = np.sin(2 * np.pi * 73.42 * t_all) * 0.08
    bed = music + build_jp_foley_layer() * 0.45 + np.column_stack([sub_daiko, sub_daiko])
    bed = sa.ensure_bed_floor(bed, floor_db=-26.0, base_hz=73.42, seed=55)

    synth_wav = work / "ep05_synth_bed.wav"
    sf.write(str(synth_wav), sa.soft_limit(bed), SR, subtype="PCM_16")

    # 3. Blend subtle speed-matched trimmed Flow native foley
    foley_paths: list[Path] = []
    if not args.synth_only:
        foley_specs = [
            ("f1", raw / "ep05_shot1_jay_own_scent_bliss.mp4",
             "atrim=0.00:4.65,asetpts=PTS-STARTPTS,atempo=1.6657,highpass=f=180,lowpass=f=3400,volume=-12dB,afade=t=out:st=2.55:d=0.24,apad=pad_dur=13,atrim=0:15.000"),
            ("f2", raw / "ep05_shot2_99_vs_1_percent_gas.mp4",
             "atrim=1.30:6.50,asetpts=PTS-STARTPTS,atempo=1.6208,highpass=f=160,lowpass=f=3200,volume=-13dB,afade=t=in:st=0:d=0.06,afade=t=out:st=2.95:d=0.25,adelay=2792|2792,apad=pad_dur=10,atrim=0:15.000"),
            ("f3", raw / "ep05_shot3_brain_familiar_filter.mp4",
             "atrim=0.00:5.80,asetpts=PTS-STARTPTS,atempo=1.6976,highpass=f=160,lowpass=f=3000,volume=-13dB,afade=t=in:st=0:d=0.06,afade=t=out:st=3.15:d=0.25,adelay=6000|6000,apad=pad_dur=7,atrim=0:15.000"),
            ("f4b", raw / "ep05_shot4_friend_fart_anime_shock.mp4",
             "atrim=1.85:6.15,asetpts=PTS-STARTPTS,atempo=1.4743,highpass=f=150,lowpass=f=3200,volume=-12dB,afade=t=in:st=0:d=0.04,afade=t=out:st=2.65:d=0.25,adelay=10583|10583,apad=pad_dur=3,atrim=0:15.000"),
        ]
        for tag, src, af in foley_specs:
            if not src.exists():
                continue
            out_w = work / f"{tag}.wav"
            subprocess.run([
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(src), "-af", af, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(out_w),
            ], check=True)
            foley_paths.append(out_w)

    pre_master = work / "ep05_pre_master.wav"
    if foley_paths:
        sa.mix_with_flow_audio(synth_wav, foley_paths, pre_master, drone_db=0.0)
    else:
        pre_master.write_bytes(synth_wav.read_bytes())

    sa.master_audio(
        pre_master,
        out_mix,
        target_lufs=args.target_lufs,
        target_lra=args.target_lra,
        tp_db=args.tp_db,
        limiter_limit=0.80,
        mid_lift_db=args.mid_lift_db,
        sub_trim_db=args.sub_trim_db,
    )

    eb, h_rms, h_pk, f_rms, f_pk = measure_audio(out_mix)
    print(f"EBUR128: {eb}")
    print(f"MIDBAND_0_1.6s (200-2500Hz): RMS={h_rms:.2f} dBFS | PEAK={h_pk:.2f} dBFS")
    print(f"MIDBAND_FULL (0-15s):        RMS={f_rms:.2f} dBFS | PEAK={f_pk:.2f} dBFS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
