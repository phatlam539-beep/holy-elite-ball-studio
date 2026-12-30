#!/usr/bin/env python3
"""Build Ep 06 v4.2 (`ep06-wasabi-nose`) 22.000s (48000 Hz stereo) Shonen Sushi Duel score.

Polished FluidSynth (MuseScore_General.sf2, internal dry FX disabled -> v4.2 studio IR
convolution reverb + de-box EQ + stereo widen + analog tanh glue) + verified CC0 anime SFX
(`scripts/anime_sfx.py` synced -1f/0f to 04_brain/anime_edit_dna.json) + subtle trimmed Flow foley.
Targets: -14.0 ± 0.5 LUFS | LRA 1.5–2.5 LU | TP <= -1.5 dBFS | midband 200-2500Hz -21..-22 dBFS.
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
import anime_sfx as asfx
import midi_synth as ms
import synth_audio as sa

ROOT = Path(__file__).resolve().parent.parent
DURATION_S = 22.0
FPS = 24
SR = sa.SR
BPM = 156.0
TPB = 480
BEAT = 60.0 / BPM        # 0.384615s
EIGHTH = BEAT * 0.5      # 0.192308s
SIXTEENTH = BEAT * 0.25  # 0.096154s

NOTE = {
    "D2": 38, "Eb2": 39, "E2": 40, "F2": 41, "F#2": 42, "G2": 43, "A2": 45, "Bb2": 46, "B2": 47,
    "C3": 48, "C#3": 49, "D3": 50, "Eb3": 51, "E3": 52, "F3": 53, "F#3": 54, "G3": 55, "A3": 57, "Bb3": 58, "B3": 59,
    "C4": 60, "C#4": 61, "D4": 62, "Eb4": 63, "E4": 64, "F4": 65, "F#4": 66, "G4": 67, "A4": 69, "Bb4": 70, "B4": 71,
    "C5": 72, "C#5": 73, "D5": 74, "Eb5": 75, "E5": 76, "F5": 77, "F#5": 78, "G5": 79, "A5": 81, "Bb5": 82, "B5": 83,
    "C6": 84, "D6": 86, "Eb6": 87, "E6": 88, "G6": 91, "A6": 93,
}

KICK = 36
SNARE = 38
HH_CLOSED = 42
HH_OPEN = 46
TOM_LO = 41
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

    def pitchwheel(self, ch: int, pitch: int, sec: float) -> None:
        self._add(sec, mido.Message("pitchwheel", channel=ch, pitch=max(-8192, min(8191, pitch)), time=0), prio=3)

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
        end_tick = self._sec_to_tick(DURATION_S + 0.8)
        trk.append(mido.MetaMessage("end_of_track", time=max(0, end_tick - prev_tick)))
        path.parent.mkdir(parents=True, exist_ok=True)
        mid.save(str(path))
        return path


def compose_ep06_midi(out_midi: Path, cuts: dict[str, float]) -> Path:
    """Original 22.000s Shonen Sushi Duel score (D In-Sen / Hirajoshi + upbeat rock-anime energy)."""
    mb = MidiBuilder(bpm=BPM, tpb=TPB)

    mb.program(0, 0, 0.0)     # Acoustic Grand Piano
    mb.program(1, 30, 0.0)    # Distortion Guitar
    mb.program(2, 34, 0.0)    # Electric Bass (pick)
    mb.program(3, 48, 0.0)    # String Ensemble (switches to 44 Tremolo on tension)
    mb.program(4, 61, 0.0)    # Brass Section
    mb.program(5, 107, 0.0)   # Koto
    mb.program(6, 106, 0.0)   # Shamisen
    mb.program(7, 46, 0.0)    # Orchestral Harp
    mb.program(8, 77, 0.0)    # Shakuhachi (switches to 14 Tubular Bells on Beat 5 impact)
    mb.program(10, 116, 0.0)  # Taiko Drum
    mb.program(11, 115, 0.0)  # Woodblock (hyoshigi pulse)

    for ch, pan, vol in (
        (0, 54, 102), (1, 78, 108), (2, 64, 112), (3, 42, 92),
        (4, 86, 106), (5, 44, 108), (6, 82, 110), (7, 70, 96),
        (8, 60, 104), (9, 64, 112), (10, 64, 118), (11, 72, 102),
    ):
        mb.cc(ch, 10, pan, 0.0)
        mb.cc(ch, 7, vol, 0.0)
        mb.cc(ch, 91, 0, 0.0)  # Internal reverb OFF — handled by v4.2 convolution IR!

    b2 = cuts["b2"]  # 2.40 Boss Wasabi
    b3 = cuts["b3"]  # 5.00 Chili Drop
    b4 = cuts["b4"]  # 9.40 Wasabi Rocket
    b5 = cuts["b5"]  # 14.40 Crimson Impact -> Exhale Relief
    b6 = cuts["b6"]  # 18.80 Instant-Karma Loop
    chili_hit = cuts.get("chili_hit", b3 + 1.40)
    rocket_zap = cuts.get("rocket_zap", b4 + 2.00)
    karma_bite = cuts.get("karma_bite", b6 + 1.55)

    # ==================================================================
    # BEAT 1 (0.00 - 2.40s): Cold Open Shonen Action Hit (ツーン!!)
    # ==================================================================
    mb.note(10, NOTE["D3"], 0.00, 0.45, 124)
    mb.note(9, CRASH, 0.00, 0.85, 118)
    mb.chord(1, [NOTE["D3"], NOTE["A3"], NOTE["D4"]], 0.00, 0.55, 116)
    mb.chord(4, [NOTE["D4"], NOTE["G4"], NOTE["A4"]], 0.00, 0.45, 110)

    b1_riff = [
        (0.04, "D5"), (0.23, "Eb5"), (0.42, "D5"), (0.61, "A4"),
        (0.80, "G4"), (0.99, "A4"), (1.18, "D5"), (1.37, "G5"),
        (1.56, "F5"), (1.75, "Eb5"), (1.94, "D5"), (2.13, "A4"),
    ]
    for i, (ts, nm) in enumerate(b1_riff):
        if ts >= b2 - 0.04:
            break
        mb.note(6, NOTE[nm], ts, 0.16, 112 if i % 2 == 0 else 98)
        mb.note(2, NOTE["D2" if i < 6 else "G2"], ts, 0.16, 102)
        mb.note(9, KICK if i % 2 == 0 else SNARE, ts, 0.12, 108)
        mb.note(9, HH_CLOSED, ts + SIXTEENTH, 0.06, 74)
    mb.note(11, NOTE["A5"], b2 - 0.08, 0.08, 116)

    # ==================================================================
    # BEAT 2 (2.40 - 5.00s): 0cr Boss Wasabi + Eye Cut-In (ゴゴゴ)
    # ==================================================================
    mb.program(3, 44, b2 - 0.04)  # Tremolo Strings dread
    mb.note(11, NOTE["A5"], b2, 0.08, 120)
    mb.note(8, NOTE["D4"], b2 + 0.05, 1.50, 92)  # Low shakuhachi omen
    mb.note(2, NOTE["D2"], b2, 2.50, 108)
    mb.chord(3, [NOTE["D4"], NOTE["Eb4"], NOTE["A4"]], b2, 1.25, 96)
    mb.chord(3, [NOTE["D4"], NOTE["F4"], NOTE["Bb4"]], b2 + 1.25, 1.25, 106)
    for k, ts in enumerate(np.arange(b2, b3 - 0.20, 0.38)):
        mb.note(10, NOTE["D3" if k % 2 == 0 else "Eb3"], float(ts), 0.30, 106 + min(18, k * 3))
        mb.note(6, NOTE["D4" if k % 2 == 0 else "Eb4"], float(ts + 0.19), 0.18, 104)
    # Mini tension fill into Beat 3 wipe
    for i, nm in enumerate(["A4", "Bb4", "D5", "Eb5"]):
        mb.note(5, NOTE[nm], b3 - 0.36 + i * 0.08, 0.16, 104)
    mb.note(9, TOM_HI, b3 - 0.24, 0.10, 108)
    mb.note(9, TOM_MID, b3 - 0.14, 0.10, 112)
    mb.note(9, SNARE, b3 - 0.05, 0.08, 118)

    # ==================================================================
    # BEAT 3 (5.00 - 9.40s): Manga Chili Drop (heavy oil half-time, ドスン!!)
    # ==================================================================
    mb.program(3, 48, b3 - 0.04)
    mb.note(9, CRASH, b3 - 0.04, 0.85, 108)
    b3_chords = [
        (b3, "D2", ["D3", "A3", "D4"], 1.10),
        (b3 + 1.10, "C2" if "C2" in NOTE else "Eb2", ["Eb3", "Bb3", "Eb4"], 1.10),
        (b3 + 2.20, "Bb2", ["Bb2", "F3", "Bb3"], 1.10),
        (b3 + 3.30, "A2", ["A2", "E3", "A3"], 1.05),
    ]
    for ts, bf, gtr, d in b3_chords:
        if ts >= b4:
            break
        mb.note(2, NOTE[bf], ts, d, 110)
        mb.chord(1, [NOTE[x] for x in gtr], ts, d * 0.86, 104)
        mb.chord(3, [NOTE[x] + 12 for x in gtr], ts, d, 78)
        mb.note(9, KICK, ts, 0.16, 114)
        mb.note(9, SNARE, ts + BEAT * 1.5, 0.14, 100)
    # Heavy descending chili oil drop piano/koto motif
    drop_notes = [(b3 + 0.12, "A5"), (b3 + 0.50, "G5"), (b3 + 0.88, "F5"), (b3 + 1.22, "D5")]
    for ts, nm in drop_notes:
        mb.note(0, NOTE[nm], ts, 0.34, 96)
        mb.note(5, NOTE[nm], ts, 0.34, 90)
    # Heavy thud on oil splat!
    mb.note(10, NOTE["D3"], chili_hit, 0.52, 124)
    mb.chord(4, [NOTE["D3"], NOTE["A3"], NOTE["F4"]], chili_hit, 0.55, 114)
    # Rising pulse into Beat 4 rocket
    for ts in np.arange(b3 + 2.1, b4 - 0.15, EIGHTH):
        mb.note(9, HH_CLOSED, float(ts), 0.08, 76)
        mb.note(6, NOTE["A4" if int(round((ts - b3) / EIGHTH)) % 2 == 0 else "D5"], float(ts), 0.14, 92)

    # ==================================================================
    # BEAT 4 (9.40 - 14.40s): Vertical Wasabi Rocket (fast ascending koto/shamisen, シュッ!!)
    # ==================================================================
    mb.note(9, CRASH, b4 - 0.04, 0.85, 114)
    rocket_scale = ["D4", "F4", "G4", "A4", "C5", "D5", "F5", "G5", "A5", "C6", "D6", "Eb6"]
    t_cur, ri = b4, 0
    while t_cur < b5 - 0.12:
        p = NOTE[rocket_scale[min(len(rocket_scale) - 1, ri % len(rocket_scale))]]
        mb.note(5, p, t_cur, 0.22, 108)
        mb.note(6, p - 12 if p >= 62 else p, t_cur + SIXTEENTH, 0.14, 102)
        mb.note(2, NOTE["D2" if (ri // 4) % 2 == 0 else "G2"], t_cur, EIGHTH * 0.9, 108)
        mb.note(9, KICK if ri % 2 == 0 else SNARE, t_cur, 0.12, 112 if ri % 2 == 0 else 104)
        mb.note(9, HH_OPEN if ri % 4 == 3 else HH_CLOSED, t_cur, 0.08, 86)
        if ri % 6 == 0:
            mb.chord(0, [NOTE["D5"], NOTE["G5"], NOTE["A5"]], t_cur, 0.28, 92)
        t_cur += EIGHTH
        ri += 1
    # Electric lightning hit at nasal nerve endings
    mb.chord(4, [NOTE["D4"], NOTE["G4"], NOTE["Bb4"], NOTE["D5"]], rocket_zap, 0.42, 118)
    mb.note(11, NOTE["B5"], rocket_zap, 0.08, 120)
    # Rapid snare escalation before 2f breath suck
    for i, ts in enumerate(np.arange(b5 - 0.48, b5 - 0.09, SIXTEENTH)):
        mb.note(9, SNARE, float(ts), 0.07, 94 + i * 7)
        mb.note(10, NOTE["E3"], float(ts), 0.08, 96 + i * 6)

    # ==================================================================
    # BEAT 5 (14.40 - 18.80s): Crimson Impact (gaan -1f) -> Airy Exhale Relief (ふぅ〜)
    # ==================================================================
    mb.program(8, 14, b5 - 0.08)  # Tubular Bells on impact
    mb.note(8, NOTE["D4"], b5 - 0.04, 1.45, 124)
    mb.note(10, NOTE["D3"], b5 - 0.04, 0.65, 126)
    mb.note(9, CRASH, b5 - 0.04, 1.15, 120)
    mb.chord(1, [NOTE["D3"], NOTE["A3"], NOTE["D4"]], b5 - 0.04, 0.72, 116)

    # Instant emotional pivot -> bright airy D major / Yo relief melody at b5 + 0.90s
    mb.program(8, 77, b5 + 0.78)  # Back to warm shakuhachi
    mb.program(3, 48, b5 + 0.78)
    relief_chords = [
        (b5 + 0.85, "G2", ["G4", "B4", "D5", "F#5"], 1.15),
        (b5 + 2.00, "A2", ["A4", "C#5", "E5", "G5"], 1.10),
        (b5 + 3.10, "D2", ["D4", "F#4", "A4", "D5"], 1.25),
    ]
    for ts, bf, ch, d in relief_chords:
        if ts >= b6:
            break
        mb.note(2, NOTE[bf], ts, d, 92)
        mb.chord(3, [NOTE[x] for x in ch], ts, d + 0.06, 80)
        mb.chord(7, [NOTE[x] for x in ch], ts, d, 88, strum_s=0.055)
        mb.note(9, KICK, ts, 0.14, 86)
        mb.note(9, HH_CLOSED, ts + BEAT, 0.08, 66)
    mb.note(8, NOTE["D5"], b5 + 1.05, 1.40, 82)
    mb.note(8, NOTE["E5"], b5 + 2.55, 1.25, 78)

    # ==================================================================
    # BEAT 6 (18.80 - 22.00s): Instant-Karma Sushi Bite -> Whip-Pan Loop
    # ==================================================================
    mb.note(11, NOTE["A5"], b6 - 0.04, 0.08, 116)
    tiptoe = [(b6 + 0.08, "D4"), (b6 + 0.36, "E4"), (b6 + 0.64, "G4"), (b6 + 0.92, "A4"), (b6 + 1.20, "B4")]
    for ts, nm in tiptoe:
        mb.note(6, NOTE[nm], ts, 0.18, 102)
        mb.note(0, NOTE[nm], ts, 0.20, 92)
        mb.note(2, NOTE[nm] - 24, ts, 0.18, 86)
        mb.note(9, HH_CLOSED, ts, 0.08, 72)

    # Instant-karma bite hit + comedic brass shock -> whip-pan turnaround into f000
    mb.note(10, NOTE["D3"], karma_bite, 0.38, 122)
    mb.chord(4, [NOTE["D4"], NOTE["Eb4"], NOTE["A4"]], karma_bite, 0.55, 118)
    mb.note(6, NOTE["Eb5"], karma_bite + 0.04, 0.25, 118)
    mb.pitchwheel(6, -3000, karma_bite + 0.14)
    mb.pitchwheel(6, 0, karma_bite + 0.30)

    # Final rapid turnaround straight into 0.00s Cold Open!
    turn = [(21.15, "A4"), (21.34, "B4"), (21.53, "D5"), (21.70, "Eb5"), (21.84, "D5")]
    for ts, nm in turn:
        mb.note(5, NOTE[nm], ts, 0.20, 108)
        mb.note(0, NOTE[nm], ts, 0.18, 96)
    mb.note(11, NOTE["A5"], 21.75, 0.08, 118)
    mb.note(11, NOTE["B5"], 21.86, 0.08, 122)
    mb.note(9, SNARE, 21.82, 0.10, 116)

    return mb.write(out_midi)


def _synth_exhale_breeze(dur_s: float = 1.65, seed: int = 88) -> np.ndarray:
    """Crisp soft-filtered airy relief exhale (NO harsh hiss, NO silence gap)."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    env = np.sin(np.pi * np.clip(t / dur_s, 0.0, 1.0)) ** 0.9
    air = sa._bp(rng.standard_normal((n, 2)), 480.0, 2100.0, order=2)
    return air * env[:, None] * 0.28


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
    parser = argparse.ArgumentParser(description="Build & master Ep 06 v4.2 Shonen Sushi Duel score.")
    parser.add_argument("--out", default=str(ROOT / "tmp" / "ep06_audio" / "ep06_final_mix.wav"))
    parser.add_argument("--mid-lift-db", type=float, default=-3.0)
    parser.add_argument("--sub-trim-db", type=float, default=4.0)
    parser.add_argument("--target-lufs", type=float, default=-14.0)
    parser.add_argument("--target-lra", type=float, default=2.2)
    parser.add_argument("--tp-db", type=float, default=-1.5)
    parser.add_argument("--limiter-limit", type=float, default=0.80)
    parser.add_argument("--synth-only", action="store_true")
    parser.add_argument("--foley-config", default="", help="Optional JSON list of {file, filter} overrides")
    args = parser.parse_args()

    out_mix = Path(args.out)
    work = out_mix.parent
    work.mkdir(parents=True, exist_ok=True)
    raw = ROOT / "assets" / "flow_raw"

    cuts = {
        "b2": 2.42,
        "b3": 5.00,
        "b4": 9.42,
        "b5": 14.42,
        "b6": 18.83,
        "chili_hit": 6.25,
        "rocket_zap": 11.50,
        "karma_bite": 19.04,
        "karma_shock": 21.28,
    }

    # 1. Compose & render polished FluidSynth score (internal dry FX disabled -> IR convolution polish!)
    midi_path = work / "ep06_shonen_sushi.mid"
    fs_wav = work / "ep06_fluidsynth_polished.wav"
    compose_ep06_midi(midi_path, cuts)
    ms.render_midi_to_wav(midi_path, fs_wav, sr=SR, gain=0.88, reverb=False, chorus=False, polish=True, wet_mix=0.24)

    fs_data, sr_in = sf.read(str(fs_wav), always_2d=True)
    if sr_in != SR:
        raise RuntimeError(f"Expected {SR}Hz, got {sr_in}Hz")
    n_target = int(round(DURATION_S * SR))
    music = np.zeros((n_target, 2), dtype=np.float64)
    n_copy = min(n_target, fs_data.shape[0])
    music[:n_copy, :2] = fs_data[:n_copy, :2] if fs_data.shape[1] >= 2 else np.repeat(fs_data[:n_copy, :1], 2, axis=1)

    pk = float(np.max(np.abs(music))) + 1e-9
    music = (music / pk) * 0.85

    # Dynamic energy arc (punchy cold open + tighter relief breathe + no dead air)
    music[0 : int(2.38 * SR)] *= 1.24
    music[int(14.40 * SR) : int(15.20 * SR)] *= 1.20
    music[int(15.25 * SR) : int(18.75 * SR)] *= 0.86

    # Brief 2f (0.08s) breath suck right before -1f (14.36s) Beat 5 impact (floor stays well above -35 dB)
    music[int(14.28 * SR) : int(14.36 * SR)] *= 0.28

    # 2. Layer real CC0 anime SFX synced via 04_brain/anime_edit_dna.json (`-1f`/`0f` lead!)
    sfx_buf = np.zeros((n_target, 2), dtype=np.float64)
    sfx_plan = [
        ("don",      0.04,             -1.0,  0.00),
        ("hyoshigi", cuts["b2"],       -1.5,  0.12),
        ("whoosh",   cuts["b3"],       -1.5,  0.22),
        ("don",      cuts["chili_hit"],-2.0,  0.00),
        ("whoosh",   cuts["b4"],       -1.5, -0.22),
        ("sting",    cuts["rocket_zap"],-1.8, 0.00),
        ("gaan",     cuts["b5"],         -0.5,  0.00),
        ("kiran",    17.67,              -2.8,  0.12),
        ("whoosh",   cuts["b6"],         -1.5, -0.24),
        ("pop",      cuts["karma_bite"], -1.5,  0.00),
        ("shatter",  cuts["karma_shock"],-2.2,  0.00),
        ("hyoshigi", 21.75,              -2.0,  0.00),
    ]
    used_sfx = []
    for key, t_cut, g_db, pan in sfx_plan:
        used_sfx.append(f"{key}({asfx.place_anime_sfx(sfx_buf, key, t_cut, fps=FPS, gain_db=g_db, pan=pan)})")
    print("OK  ANIME_SFX:", ", ".join(used_sfx))

    # Gentle airy relief exhale on Beat 5 (synced to open-mouth exhale local f44-f74 -> 16.25-17.50s)
    sa._place(sfx_buf, _synth_exhale_breeze(1.45), 16.28, gain=0.72)
    t_all = np.arange(n_target, dtype=np.float64) / SR
    sub_anchor = np.sin(2.0 * np.pi * 73.42 * t_all) * 0.07

    bed = music + sfx_buf * 0.62 + np.column_stack([sub_anchor, sub_anchor])
    bed = sa.ensure_bed_floor(bed, floor_db=-26.0, base_hz=73.42, seed=66)

    synth_wav = work / "ep06_synth_bed.wav"
    sf.write(str(synth_wav), sa.soft_limit(bed), SR, subtype="PCM_16")

    # 3. Optional trimmed Flow native foley
    foley_paths: list[Path] = []
    if not args.synth_only:
        import json
        foley_specs: list[tuple[str, Path, str]] = []
        if args.foley_config and Path(args.foley_config).is_file():
            for idx, item in enumerate(json.loads(Path(args.foley_config).read_text(encoding="utf-8"))):
                foley_specs.append((f"fc{idx}", Path(item["file"]), str(item["filter"])))
        else:
            # Default fallback filenames once downloaded to assets/flow_raw/
            defaults = [
                ("f1", raw / "ep06_shot1_cold_open.mp4", f"atrim=0.0:2.4,asetpts=PTS-STARTPTS,highpass=f=180,lowpass=f=3200,volume=-12dB,afade=t=out:st=2.15:d=0.22,apad=pad_dur=21,atrim=0:{DURATION_S:.3f}"),
                ("f2", raw / "ep06_shot2_chili_drop.mp4", f"atrim=0.0:4.4,asetpts=PTS-STARTPTS,highpass=f=160,lowpass=f=3000,volume=-13dB,afade=t=in:st=0:d=0.05,afade=t=out:st=4.1:d=0.25,adelay=5000|5000,apad=pad_dur=18,atrim=0:{DURATION_S:.3f}"),
                ("f3", raw / "ep06_shot3_wasabi_rocket.mp4", f"atrim=0.0:5.0,asetpts=PTS-STARTPTS,highpass=f=160,lowpass=f=3200,volume=-13dB,afade=t=in:st=0:d=0.05,afade=t=out:st=4.7:d=0.25,adelay=9400|9400,apad=pad_dur=14,atrim=0:{DURATION_S:.3f}"),
                ("f4", raw / "ep06_shot4_exhale_relief.mp4", f"atrim=0.0:4.4,asetpts=PTS-STARTPTS,highpass=f=180,lowpass=f=3200,volume=-12dB,afade=t=in:st=0:d=0.05,afade=t=out:st=4.1:d=0.25,adelay=14400|14400,apad=pad_dur=9,atrim=0:{DURATION_S:.3f}"),
                ("f5", raw / "ep06_shot5_karma_loop.mp4", f"atrim=0.0:3.0,asetpts=PTS-STARTPTS,highpass=f=180,lowpass=f=3200,volume=-12dB,afade=t=in:st=0:d=0.05,afade=t=out:st=2.7:d=0.25,adelay=18800|18800,apad=pad_dur=4,atrim=0:{DURATION_S:.3f}"),
            ]
            foley_specs.extend(defaults)
        for tag, src, af in foley_specs:
            if not src.exists():
                continue
            out_w = work / f"{tag}.wav"
            r = subprocess.run([
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(src), "-af", af, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(out_w),
            ], capture_output=True, text=True, check=False)
            if r.returncode == 0 and out_w.is_file():
                foley_paths.append(out_w)

    pre_master = work / "ep06_pre_master.wav"
    if foley_paths:
        sa.mix_with_flow_audio(synth_wav, foley_paths, pre_master, drone_db=0.0)
        print(f"OK  FLOW_FOLEY: blended {len(foley_paths)} stream(s)")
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

    eb, h_rms, h_pk, f_rms, f_pk, sils = measure_audio(out_mix)
    print(f"EBUR128: {eb}")
    print(f"MIDBAND_0_1.6s (200-2500Hz): RMS={h_rms:.2f} dBFS | PEAK={h_pk:.2f} dBFS")
    print(f"MIDBAND_FULL (0-22s):        RMS={f_rms:.2f} dBFS | PEAK={f_pk:.2f} dBFS")
    print(f"SILENCE_DIPS(<-35dB,>0.20s): {sils if sils else 'NONE'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
