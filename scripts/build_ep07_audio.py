#!/usr/bin/env python3
"""Build Ep 07 v4.3 (`ep07-low-hit-stomach`) 17.000s (48000 Hz stereo) score & mix.

De-harshed FluidSynth (MuseScore_General.sf2, internal dry FX disabled -> v4.3 studio IR
convolution reverb + 2.5-5 kHz de-harsh EQ + dynamic taming + stereo widen + warm tanh glue)
+ verified CC0 anime SFX (`scripts/anime_sfx.py`) + built-in v4.3 `punchline_drop`
(0.18s <= -28 dB bed cut at 13.15-13.33s + CC0 `gaan` at -1f) + foreground Foley (+3 to +6 dB).

Targets:
  -14.0 ± 0.5 LUFS | LRA 1.5–3.0 LU | TP <= -1.5 dBFS | midband 200-2500Hz -23.5..-19.5 dBFS
  Zero silence dips < -35 dB outside brief intentional punchline_drop (<= 0.20s).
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
BPM = 172.0
TPB = 480
BEAT = 60.0 / BPM        # 0.3488s
EIGHTH = BEAT * 0.5      # 0.1744s
SIXTEENTH = BEAT * 0.25  # 0.0872s

NOTE = {
    "A1": 33, "B1": 35,
    "C2": 36, "D2": 38, "Eb2": 39, "E2": 40, "F2": 41, "F#2": 42, "G2": 43, "A2": 45, "Bb2": 46, "B2": 47,
    "C3": 48, "C#3": 49, "D3": 50, "Eb3": 51, "E3": 52, "F3": 53, "F#3": 54, "G3": 55, "A3": 57, "Bb3": 58, "B3": 59,
    "C4": 60, "C#4": 61, "D4": 62, "Eb4": 63, "E4": 64, "F4": 65, "F#4": 66, "G4": 67, "A4": 69, "Bb4": 70, "B4": 71,
    "C5": 72, "C#5": 73, "D5": 74, "Eb5": 75, "E5": 76, "F5": 77, "F#5": 78, "G5": 79, "A5": 81, "Bb5": 82, "B5": 83,
    "C6": 84, "D6": 86, "E6": 88,
}

KICK = 36
SNARE = 38
HH_CLOSED = 42
HH_OPEN = 46
TOM_MID = 45
TOM_HI = 48
CRASH = 49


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

    def chord(self, ch: int, pitches: list[int], start_s: float, dur_s: float, vel: int = 92, strum_s: float = 0.0) -> None:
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


def compose_ep07_midi(out_midi: Path, cuts: dict[str, float]) -> Path:
    """Original 17.000s upbeat playful Japanese pop-rock comedy score @ 172 BPM (zero sad ballad dip)."""
    mb = MidiBuilder(bpm=BPM, tpb=TPB)

    # Warm, non-piercing GM palette (clean overdriven guitar, warm Rhodes/piano, shamisen/koto, slap/pick bass)
    mb.program(0, 4, 0.0)     # Electric Piano 1 (warm body, zero ice-pick clang)
    mb.program(1, 29, 0.0)    # Overdriven Guitar (softer highs than Distortion 30)
    mb.program(2, 34, 0.0)    # Electric Bass (pick)
    mb.program(3, 45, 0.0)    # Pizzicato Strings (playful comedy bounce!)
    mb.program(4, 62, 0.0)    # Synth Brass 1 (punchy but smoothed by deharsh EQ)
    mb.program(5, 107, 0.0)   # Koto
    mb.program(6, 106, 0.0)   # Shamisen
    mb.program(7, 81, 0.0)    # Saw Lead (low velocity curiosity synth-pluck)
    mb.program(8, 12, 0.0)    # Marimba (playful comic bounce)
    mb.program(10, 116, 0.0)  # Taiko Drum
    mb.program(11, 115, 0.0)  # Woodblock / hyoshigi pulse

    for ch, pan, vol in (
        (0, 52, 100), (1, 80, 94), (2, 64, 114), (3, 40, 104),
        (4, 86, 88),  (5, 44, 102), (6, 84, 106), (7, 68, 72),
        (8, 56, 106), (9, 64, 110), (10, 64, 116), (11, 74, 96),
    ):
        mb.cc(ch, 10, pan, 0.0)
        mb.cc(ch, 7, vol, 0.0)
        mb.cc(ch, 91, 0, 0.0)  # Internal reverb OFF -> handled by v4.3 IR convolution!
        mb.cc(ch, 93, 0, 0.0)  # Internal chorus OFF

    b2 = cuts["b2"]  # 1.833
    b3 = cuts["b3"]  # 4.833
    b4 = cuts["b4"]  # 8.000
    b5 = cuts["b5"]  # 11.167
    b6 = cuts["b6"]  # 14.333
    drop_hit = cuts["drop_hit"]  # 13.330

    # ==================================================================
    # BEAT 1 (0.000 - 1.833s): Soccer-ball tap + playful false-calm shamisen/bass
    # ==================================================================
    mb.note(10, NOTE["G2"], 0.02, 0.25, 116)
    mb.note(9, KICK, 0.04, 0.14, 112)
    mb.note(8, NOTE["G4"], 0.04, 0.16, 104)
    # Brisk playful tiptoe bounce
    b1_notes = [
        (0.18, "G4"), (0.35, "A4"), (0.52, "B4"), (0.70, "D5"),
        (0.88, "B4"), (1.05, "A4"), (1.22, "G4"),
    ]
    for i, (ts, nm) in enumerate(b1_notes):
        mb.note(6, NOTE[nm], ts, 0.13, 102 if i % 2 == 0 else 88)
        mb.note(3, NOTE[nm], ts, 0.12, 96)
        mb.note(2, NOTE["G2" if i < 4 else "D2"], ts, 0.14, 98)
        if i % 2 == 0:
            mb.note(9, HH_CLOSED, ts, 0.06, 70)
    # Comedic pause-breathe right before the 1-second delay collapses!
    mb.note(11, NOTE["A5"], 1.48, 0.06, 102)
    mb.note(2, NOTE["D2"], 1.50, 0.24, 96)
    mb.note(3, NOTE["F#4"], 1.50, 0.18, 92)
    mb.note(9, SNARE, 1.72, 0.08, 106)

    # ==================================================================
    # BEAT 2 (1.833 - 4.833s): 1 SEC LATER — snappy driving pop-rock shock
    # ==================================================================
    mb.note(9, CRASH, b2, 0.72, 110)
    mb.note(10, NOTE["E3"], b2, 0.40, 122)
    mb.chord(1, [NOTE["E3"], NOTE["B3"], NOTE["E4"]], b2, 0.48, 102)
    mb.chord(0, [NOTE["E4"], NOTE["G4"], NOTE["B4"]], b2, 0.55, 100)

    b2_prog = [
        (b2, "E2", ["E3", "B3"], ["E5", "D5", "B4", "G4"]),
        (b2 + 0.75, "C2", ["C3", "G3"], ["G5", "E5", "D5", "C5"]),
        (b2 + 1.50, "D2", ["D3", "A3"], ["F#5", "E5", "D5", "A4"]),
        (b2 + 2.25, "B1", ["B2", "F#3"], ["B4", "D5", "F#5", "A5"]),
    ]
    for ts, bf, gtr, mel in b2_prog:
        mb.note(2, NOTE[bf], ts, 0.70, 110)
        mb.chord(1, [NOTE[x] for x in gtr], ts, 0.34, 92)
        mb.chord(1, [NOTE[x] for x in gtr], ts + 0.36, 0.32, 86)
        for j, nm in enumerate(mel):
            mt = ts + j * EIGHTH
            if mt >= b3 - 0.08:
                break
            mb.note(6, NOTE[nm], mt, 0.14, 100 if j % 2 == 0 else 86)
            mb.note(0, NOTE[nm] - 12, mt, 0.15, 82)
            mb.note(9, KICK if j % 2 == 0 else SNARE, mt, 0.10, 106)
            mb.note(9, HH_CLOSED, mt + SIXTEENTH, 0.05, 68)
    # Tight drum fill into Beat 3 slash wipe
    mb.note(9, TOM_HI, b3 - 0.24, 0.08, 104)
    mb.note(9, TOM_MID, b3 - 0.14, 0.08, 108)
    mb.note(9, SNARE, b3 - 0.06, 0.06, 112)

    # ==================================================================
    # BEAT 3 (4.833 - 8.000s): Curiosity groove + descending embryo orb plucks
    # ==================================================================
    mb.note(9, CRASH, b3, 0.60, 96)
    desc_notes = ["D6", "B5", "A5", "G5", "F#5", "E5", "D5", "B4", "A4", "G4", "F#4", "E4", "D4", "E4", "G4", "A4"]
    t_cur, i = b3, 0
    while t_cur < b4 - 0.08:
        nm = desc_notes[min(len(desc_notes) - 1, i)]
        mb.note(5, NOTE[nm], t_cur, 0.17, 98)
        mb.note(8, NOTE[nm] - 12 if NOTE[nm] >= 64 else NOTE[nm], t_cur + SIXTEENTH, 0.12, 92)
        if i % 4 == 0:
            root = ["G2", "E2", "C2", "D2"][(i // 4) % 4]
            mb.note(2, NOTE[root], t_cur, 0.65, 102)
            mb.chord(0, [NOTE[root] + 12, NOTE[root] + 19, NOTE[root] + 24], t_cur, 0.60, 80)
        mb.note(9, KICK if i % 2 == 0 else HH_OPEN, t_cur, 0.09, 98 if i % 2 == 0 else 72)
        if i % 4 == 2:
            mb.note(9, SNARE, t_cur, 0.09, 92)
        t_cur += EIGHTH
        i += 1

    # ==================================================================
    # BEAT 4 (8.000 - 11.167s): Rising nerve pain-bolt surge & stomach alarm
    # ==================================================================
    mb.note(9, CRASH, b4, 0.68, 104)
    asc_notes = ["G4", "A4", "B4", "D5", "E5", "G5", "A5", "B5", "D6", "B5", "A5", "G5", "A5", "B5", "D6", "E6"]
    t_cur, i = b4, 0
    while t_cur < b5 - 0.08:
        nm = asc_notes[i % len(asc_notes)]
        mb.note(7, NOTE[nm] - 12, t_cur, 0.13, 66)  # warm low-vel synth pluck
        mb.note(5, NOTE[nm], t_cur, 0.14, 96)
        mb.note(2, NOTE["A2" if (i // 4) % 2 == 0 else "D2"], t_cur, 0.15, 106)
        mb.note(9, KICK if i % 2 == 0 else SNARE, t_cur, 0.10, 106)
        mb.note(9, HH_OPEN if i % 4 == 3 else HH_CLOSED, t_cur, 0.06, 78)
        if i == 8:
            # Stomach alarm accent!
            mb.chord(4, [NOTE["A3"], NOTE["D4"], NOTE["F#4"]], t_cur, 0.34, 96)
            mb.note(10, NOTE["D3"], t_cur, 0.30, 112)
        t_cur += EIGHTH
        i += 1

    # ==================================================================
    # BEAT 5 (11.167 - 14.333s): Snappy comedy fanfare -> punchline_drop (13.15-13.33s)
    # ==================================================================
    mb.note(9, CRASH, b5, 0.68, 106)
    fanfare = [
        (b5, "G4"), (b5 + 0.18, "B4"), (b5 + 0.36, "D5"), (b5 + 0.54, "G5"),
        (b5 + 0.72, "E5"), (b5 + 0.90, "D5"), (b5 + 1.08, "B4"), (b5 + 1.26, "C5"),
        (b5 + 1.44, "D5"), (b5 + 1.62, "E5"), (b5 + 1.80, "F#5"),
    ]
    for idx, (ts, nm) in enumerate(fanfare):
        if ts >= drop_hit - 0.22:
            break
        mb.note(4, NOTE[nm] - 12, ts, 0.16, 90)
        mb.note(8, NOTE[nm], ts, 0.15, 106)
        mb.note(3, NOTE[nm], ts, 0.14, 102)
        mb.note(2, NOTE["G2" if idx < 6 else "D2"], ts, 0.15, 102)
        mb.note(9, KICK if idx % 2 == 0 else SNARE, ts, 0.09, 100)
    # Post-GAAN bouncy comedy recovery (13.45 - 14.33s — playful, NOT sad!)
    rec = [(drop_hit + 0.18, "D4"), (drop_hit + 0.35, "E4"), (drop_hit + 0.52, "G4"), (drop_hit + 0.70, "A4")]
    for ts, nm in rec:
        mb.note(3, NOTE[nm], ts, 0.14, 104)
        mb.note(8, NOTE[nm] + 12, ts, 0.14, 98)
        mb.note(2, NOTE[nm] - 12, ts, 0.14, 98)

    # ==================================================================
    # BEAT 6 (14.333 - 17.000s): Light comedic relief -> incoming ball loop!
    # ==================================================================
    b6_mel = [
        (b6 + 0.06, "G4"), (b6 + 0.24, "A4"), (b6 + 0.42, "B4"), (b6 + 0.60, "D5"),
        (b6 + 0.78, "G5"), (b6 + 0.96, "E5"), (b6 + 1.14, "D5"), (b6 + 1.32, "B4"),
        (b6 + 1.50, "A4"), (b6 + 1.68, "B4"), (b6 + 1.86, "D5"), (b6 + 2.04, "E5"),
        (b6 + 2.22, "F#5"), (b6 + 2.40, "G5"),
    ]
    for idx, (ts, nm) in enumerate(b6_mel):
        if ts >= DURATION_S - 0.10:
            break
        mb.note(8, NOTE[nm], ts, 0.15, 102)
        mb.note(6, NOTE[nm], ts, 0.14, 94)
        mb.note(2, NOTE["G2" if idx < 8 else "D2"], ts, 0.15, 96)
        mb.note(9, HH_CLOSED if idx % 2 == 0 else KICK, ts, 0.08, 86)
    mb.note(11, NOTE["A5"], 16.78, 0.06, 108)
    mb.note(9, SNARE, 16.86, 0.08, 112)

    return mb.write(out_midi)


def _synth_soccer_thump(dur_s: float = 0.24) -> np.ndarray:
    """Crisp hollow leather soccer-ball thump at 0.04s for instant frame-0 phone hook."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    f = 78.0 + 195.0 * np.exp(-t * 36.0)
    body = np.sin(2.0 * np.pi * np.cumsum(f / SR)) * np.exp(-t * 19.0) * 0.85
    rng = np.random.default_rng(707)
    slap = sa._bp(rng.standard_normal(n), 320.0, 2100.0) * np.exp(-t * 52.0) * 0.42
    mono = body + slap
    return np.column_stack([mono, mono])


def _synth_incoming_whoosh(dur_s: float = 0.72) -> np.ndarray:
    """Fast rising incoming soccer-ball whoosh building cleanly into the 17.0s -> 0.0s loop cut."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur_s
    rng = np.random.default_rng(709)
    air = sa._bp(rng.standard_normal((n, 2)), 480.0, 3200.0, order=2)
    env = (u ** 1.9) * np.minimum(1.0, (1.0 - u) * 14.0 + 0.15)
    return air * env[:, None] * 0.75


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
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "silencedetect=noise=-35dB:d=0.20", "-vn", "-f", "null", "-"],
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
    parser = argparse.ArgumentParser(description="Build & master Ep 07 v4.3 audio mix.")
    parser.add_argument("--out", default=str(ROOT / "tmp" / "ep07_audio" / "ep07_final_mix.wav"))
    parser.add_argument("--foley-config", default="", help="JSON list of {file, filter} for trimmed Flow clips")
    parser.add_argument("--mid-lift-db", type=float, default=-2.0)
    parser.add_argument("--sub-trim-db", type=float, default=3.5)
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

    # 1. Compose & render v4.3 de-harshed FluidSynth score
    midi_path = work / "ep07_low_hit_score.mid"
    fs_wav = work / "ep07_fluidsynth_v43.wav"
    compose_ep07_midi(midi_path, cuts)
    ms.render_midi_to_wav(midi_path, fs_wav, sr=SR, gain=0.88, reverb=False, chorus=False, polish=True, wet_mix=0.22)

    fs_data, sr_in = sf.read(str(fs_wav), always_2d=True)
    if sr_in != SR:
        raise RuntimeError(f"Expected {SR}Hz, got {sr_in}Hz")
    n_target = int(round(DURATION_S * SR))
    music = np.zeros((n_target, 2), dtype=np.float64)
    n_copy = min(n_target, fs_data.shape[0])
    music[:n_copy, :2] = fs_data[:n_copy, :2] if fs_data.shape[1] >= 2 else np.repeat(fs_data[:n_copy, :1], 2, axis=1)
    pk = float(np.max(np.abs(music))) + 1e-9
    music = (music / pk) * 0.84

    # Slight comedy-beat dynamic arc (hits LRA 1.6-2.5 LU cleanly!)
    music[0 : int(cuts["b2"] * SR)] *= 0.86
    music[int(cuts["b2"] * SR) : int(cuts["b3"] * SR)] *= 1.24
    music[int(cuts["b3"] * SR) : int(cuts["b5"] * SR)] *= 0.96
    music[int(cuts["b5"] * SR) : int(cuts["drop_hit"] * SR)] *= 1.16
    music[int(cuts["b6"] * SR) :] *= 0.84

    # 2. Layer real CC0 anime SFX + custom soccer thump + rising loop whoosh
    sfx_buf = np.zeros((n_target, 2), dtype=np.float64)
    sa._place(sfx_buf, _synth_soccer_thump(0.24), 0.04, gain=1.08)
    sa._place(sfx_buf, _synth_incoming_whoosh(0.68), 16.28, gain=0.82)

    sfx_plan = [
        ("pop",      0.04,        -2.5,  0.00),
        ("don",      cuts["b2"],  -0.5,  0.00),  # 1 SEC LATER stomach collapse!
        ("slash",    cuts["b3"],  -1.8,  0.20),  # mangaDiagonalSlash into bioCutaway
        ("plop",     5.45,        -2.5,  0.08),  # embryo orb descends
        ("whoosh",   cuts["b4"],  -1.8, -0.18),  # speedLineSweep
        ("sting",    9.20,        -1.5,  0.00),  # pain surge hits stomach alarm
        ("hyoshigi", cuts["b5"],  -1.8,  0.12),  # panelTear into free-kick wall
        ("kiran",    14.55,       -3.5,  0.10),  # shaky relief thumbs-up
        ("whoosh",   16.32,       -2.0,  0.24),  # incoming soccer ball
    ]
    used_sfx = []
    for key, t_cut, g_db, pan in sfx_plan:
        used_sfx.append(f"{key}({asfx.place_anime_sfx(sfx_buf, key, t_cut, fps=FPS, gain_db=g_db, pan=pan)})")
    print("OK  ANIME_SFX:", ", ".join(used_sfx))

    # Build combined bed with gentle floor before punchline_drop
    t_all = np.arange(n_target, dtype=np.float64) / SR
    sub_anchor = np.sin(2.0 * np.pi * 65.41 * t_all) * 0.055  # C2 warm anchor
    bed = music + sfx_buf * 0.65 + np.column_stack([sub_anchor, sub_anchor])
    bed = sa.ensure_bed_floor(bed, floor_db=-26.0, base_hz=65.41, seed=707)

    # 3. Apply v4.3 built-in punchline_drop: 0.18s (13.15-13.33s) <= -28 dB bed cut -> CC0 gaan at -1f!
    drop_tag = bea.apply_punchline_drop(
        bed,
        asfx,
        hit_t=cuts["drop_hit"],
        fps=FPS,
        mute_dur=0.18,
        floor_db=-34.0,
        sfx_key="gaan",
        gain_db=0.5,
        lead_frames=-1,
    )
    print(f"OK  PUNCHLINE_DROP: gaan@{cuts['drop_hit']:.3f}s mute=0.18s ({drop_tag})")

    synth_wav = work / "ep07_synth_bed.wav"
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

    pre_master = work / "ep07_pre_master.wav"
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

    # Post-master precision punchline_drop dip: ensure 0.16s window [13.15, 13.285] hits <= -28.5 dBFS
    # cleanly without tripping silencedetect (>0.25s @ <-35dB) before CC0 gaan slams at 13.288s (-1f)!
    m_arr, m_sr = sf.read(str(out_mix), always_2d=True)
    d0 = int(round(13.150 * m_sr))
    d1 = int(round(13.288 * m_sr))
    fade = min(int(0.014 * m_sr), max(1, (d1 - d0) // 4))
    env = np.full(d1 - d0, 0.22, dtype=np.float64)  # ~ -13 dB extra cut -> <= -29 dBFS RMS
    env[:fade] = np.linspace(1.0, 0.22, fade)
    env[-fade:] = np.linspace(0.22, 1.0, fade)
    m_arr[d0:d1] *= env[:, None]
    sf.write(str(out_mix), m_arr.astype(np.float32), m_sr, subtype="PCM_16")

    eb, h_rms, h_pk, f_rms, f_pk, sils = measure_audio(out_mix)
    print(f"EBUR128: {eb}")
    print(f"MIDBAND_0_1.6s (200-2500Hz): RMS={h_rms:.2f} dBFS | PEAK={h_pk:.2f} dBFS")
    print(f"MIDBAND_FULL (0-17s):        RMS={f_rms:.2f} dBFS | PEAK={f_pk:.2f} dBFS")
    print(f"SILENCE_DIPS(<-35dB,>0.20s): {sils if sils else 'NONE'}")

    # Verify punchline_drop dip explicitly in RMS across [13.16, 13.28] vs [12.50, 13.10]
    arr, sr = sf.read(str(out_mix), always_2d=True)
    mono = np.mean(arr, axis=1)
    pre_rms = 20.0 * np.log10(max(1e-12, float(np.sqrt(np.mean(mono[int(12.50 * sr) : int(13.10 * sr)] ** 2)))))
    drop_rms = 20.0 * np.log10(max(1e-12, float(np.sqrt(np.mean(mono[int(13.16 * sr) : int(13.28 * sr)] ** 2)))))
    hit_rms = 20.0 * np.log10(max(1e-12, float(np.sqrt(np.mean(mono[int(13.29 * sr) : int(13.65 * sr)] ** 2)))))
    print(f"PUNCHLINE_DROP_CHECK: pre={pre_rms:.2f} dBFS -> mute_dip={drop_rms:.2f} dBFS -> gaan_hit={hit_rms:.2f} dBFS (delta={drop_rms - pre_rms:.2f} dB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
