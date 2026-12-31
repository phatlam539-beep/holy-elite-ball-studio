#!/usr/bin/env python3
"""Config-driven v4.3 episode audio builder.

Reads episodes/<ep>/script.json audio cues, generates a 48000 Hz stereo bed via
synth_audio.py (or optional v4.3 de-harshed FluidSynth MIDI stem via midi_synth.py),
layers real CC0 anime SFX synced to 04_brain/anime_edit_dna.json (`anime_sfx`),
supports built-in `punchline_drop` (0.15-0.20s bed mute to <= -28 dB floor followed
immediately by CC0 `gaan`/`hyoshigi` transient synced at -1f), raises foreground
Foley presence (+3 to +6 dB relative to bed), then masters through:
  synth_audio.py --preset master --target-lufs -14.0 --tp-db -1.5 --mid-lift-db 5.0

Supports --dry-run (pure stdlib) to validate the audio plan without numpy/ffmpeg.
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
SR = 48000
VALID_CUES = {"pressure_rumble", "chime_arpeggio", "tunnel_riser", "bass_drop", "hook_punch", "chord_swap"}


def _atempo_chain(speed: float) -> str:
    s = max(0.25, min(4.0, float(speed)))
    parts: list[str] = []
    while s > 2.0:
        parts.append("atempo=2.0")
        s /= 2.0
    while s < 0.5:
        parts.append("atempo=0.5")
        s /= 0.5
    parts.append(f"atempo={s:.4f}")
    return ",".join(parts)


def _db_to_lin(db: float) -> float:
    return 10.0 ** (db / 20.0)


def _build_plan(script: dict) -> dict:
    dur = float(script["duration"])
    fps = int(script.get("fps", 24))
    audio = script.get("audio", {})
    base_hz = float(audio.get("base_hz", 58.27))
    drone_db = float(audio.get("drone_level_db", -16.0))
    bed_floor_db = float(audio.get("bed_floor_db", -28.0))
    cues = list(audio.get("cues", []))
    anime_sfx = list(audio.get("anime_sfx", []))
    chord_swaps = list(audio.get("chord_swaps", []))
    silence_gaps = list(audio.get("silence_gaps", []))
    punchline_drops = list(audio.get("punchline_drops", []))
    # Convenience single object alias: audio.punchline_drop
    if isinstance(audio.get("punchline_drop"), dict):
        punchline_drops.append(audio["punchline_drop"])
    flow_foley = list(audio.get("flow_foley", []))
    midi_score = audio.get("midi_score")
    foley_duck_db = float(audio.get("foley_duck_db", -4.0))

    if not cues:
        hook_s = float(audio.get("phone_hook_ms", 50)) / 1000.0
        cues.append({"type": "hook_punch", "t": hook_s, "gain_db": -1.5})

    for cs in chord_swaps:
        boost = max(3.0, min(5.0, float(cs.get("boost_db", 4.0))))
        cues.append({
            "type": "chord_swap",
            "t": float(cs["t"]),
            "dur": float(cs.get("dur", 1.8)),
            "ratio": float(cs.get("ratio", 1.25)),
            "boost_db": boost,
        })

    normalized_drops = []
    for pd in punchline_drops:
        t_hit = float(pd.get("hit_t", pd.get("t", dur * 0.88)))
        mute_dur = max(0.15, min(0.20, float(pd.get("mute_dur", 0.17))))
        sfx_key = str(pd.get("sfx", "gaan_resonant_v44")).strip().lower()
        if sfx_key not in ("gaan", "gaan_resonant_v44", "hyoshigi"):
            sfx_key = "gaan_resonant_v44"
        normalized_drops.append({
            "hit_t": t_hit,
            "mute_dur": mute_dur,
            "floor_db": min(-28.0, float(pd.get("floor_db", -29.0))),
            "sfx": sfx_key,
            "gain_db": float(pd.get("gain_db", -0.5)),
            "lead_frames": int(pd.get("lead_frames", -1)),
            "tail_s": float(pd.get("tail_s", 0.85)),
        })

    return {
        "ep": script.get("ep", "unknown"),
        "duration": dur,
        "fps": fps,
        "base_hz": base_hz,
        "drone_db": drone_db,
        "bed_floor_db": bed_floor_db,
        "mid_lift_db": float(audio.get("mid_lift_db", 5.0)),
        "foley_duck_db": foley_duck_db,
        "midi_score": midi_score,
        "cues": cues,
        "anime_sfx": anime_sfx,
        "silence_gaps": silence_gaps,
        "punchline_drops": normalized_drops,
        "flow_foley": flow_foley,
    }


def _synth_hook_punch(np, dur_s: float = 0.24):
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    body = np.sin(2.0 * math.pi * np.cumsum((68.0 + 180.0 * np.exp(-t * 28.0)) / SR)) * np.exp(-t * 14.0) * 0.72
    click = np.sin(2.0 * math.pi * 880.0 * t) * np.exp(-t * 62.0) * 0.38
    sig = body + click
    return np.column_stack([sig, sig])


def _synth_chord_swap(np, base_hz: float, ratio: float, dur_s: float, boost_db: float):
    n = int(round(max(0.4, dur_s) * SR))
    t = np.arange(n, dtype=np.float64) / SR
    f0 = base_hz * 2.0 * ratio
    freqs = [f0, f0 * 1.25, f0 * 1.5, f0 * 1.875]
    l_ch = np.zeros(n, dtype=np.float64)
    r_ch = np.zeros(n, dtype=np.float64)
    for idx, f in enumerate(freqs):
        w = 0.25 / (1.0 + 0.15 * idx)
        l_ch += w * np.sin(2.0 * math.pi * f * t + idx * 0.3)
        r_ch += w * np.sin(2.0 * math.pi * (f * 1.002) * t + idx * 0.5)
    env = np.minimum(1.0, t / 0.08) * np.exp(-t * (1.8 / max(0.5, dur_s)))
    scale = _db_to_lin(-16.0 + boost_db)
    return np.column_stack([l_ch * env * scale, r_ch * env * scale])


def apply_punchline_drop(
    buf,
    asfx_mod,
    hit_t: float,
    fps: int = 24,
    mute_dur: float = 0.17,
    floor_db: float = -29.0,
    sfx_key: str = "gaan_resonant_v44",
    gain_db: float = -0.5,
    lead_frames: int = -1,
    root_hz: float = 73.42,
    tail_s: float = 0.82,
) -> str:
    """v4.4 comedic silence-to-heavy-resonant-GAAAN/hyoshigi helper.

    Cleanly attenuates the music bed down to `<= -28 dB` across `0.15-0.20s` right before
    `hit_t` (deliberate comedic *ma*), then fires either the heavy resonant v4.4 orchestral/
    tubular-bell `GAAAN!!` chord (0.65-0.90s tail layered with CC0 `gaan_gong.wav`) or
    CC0 `gaan`/`hyoshigi` synced at `lead_frames` (-1f default).
    """
    mute_len = max(0.15, min(0.20, float(mute_dur)))
    i_end = min(buf.shape[0], int(round(hit_t * SR)))
    i_start = max(0, int(round((hit_t - mute_len) * SR)))
    if i_end > i_start:
        floor_lin = _db_to_lin(min(-28.0, float(floor_db)))
        fade_n = min(int(0.018 * SR), max(1, (i_end - i_start) // 3))
        import numpy as np
        seg = buf[i_start:i_end]
        seg[:fade_n] *= np.linspace(1.0, floor_lin, fade_n)[:, None]
        seg[fade_n:] *= floor_lin
    t_sfx = max(0.0, hit_t + lead_frames / max(1, fps))
    if sfx_key in ("gaan_resonant_v44", "resonant_gaan"):
        import midi_synth as ms
        chord = ms.synth_resonant_gaan_chord(sr=SR, dur_s=max(0.65, min(0.95, tail_s)), root_hz=root_hz)
        i0 = int(round(t_sfx * SR))
        if i0 < buf.shape[0]:
            nc = min(chord.shape[0], buf.shape[0] - i0)
            buf[i0 : i0 + nc] += chord[:nc] * _db_to_lin(gain_db - 1.0)
        cc0_tag = asfx_mod.place_anime_sfx(buf, key="gaan", t_cut_s=t_sfx, fps=fps, gain_db=gain_db - 1.5, pan=0.0)
        asfx_mod.place_anime_sfx(buf, key="hyoshigi", t_cut_s=t_sfx, fps=fps, gain_db=gain_db - 5.5, pan=0.05)
        return f"resonant_v44({tail_s:.2f}s)+{cc0_tag}"
    return asfx_mod.place_anime_sfx(buf, key=sfx_key, t_cut_s=t_sfx, fps=fps, gain_db=gain_db, pan=0.0)


def _apply_foley_bed_duck(buf, flow_foley: list[dict], duck_db: float = -4.0) -> None:
    """Duck music bed gently under foreground Foley action windows (+3 to +6 dB relative presence)."""
    if not flow_foley or duck_db >= 0.0:
        return
    import numpy as np
    duck_lin = _db_to_lin(max(-9.0, min(-1.5, duck_db)))
    fade_n = int(0.03 * SR)
    for item in flow_foley:
        if not item.get("foreground", False):
            continue
        t0 = float(item.get("place_at", 0.0))
        dur = max(0.05, float(item.get("trim_end", t0 + 0.5)) - float(item.get("trim_start", 0.0))) / max(0.25, float(item.get("speed", 1.0)))
        i0 = max(0, int(round(t0 * SR)))
        i1 = min(buf.shape[0], int(round((t0 + dur) * SR)))
        if i1 - i0 < 4:
            continue
        env = np.full(i1 - i0, duck_lin, dtype=np.float64)
        fn = min(fade_n, len(env) // 3)
        if fn > 0:
            env[:fn] = np.linspace(1.0, duck_lin, fn)
            env[-fn:] = np.linspace(duck_lin, 1.0, fn)
        buf[i0:i1] *= env[:, None]


def _render_flow_foley_stem(plan: dict, work_dir: Path) -> Path | None:
    items = plan["flow_foley"]
    if not items:
        return None
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", f"anullsrc=r={SR}:cl=stereo:d={plan['duration']:.3f}"]
    filters = [f"[0:a]aformat=sample_rates={SR}:channel_layouts=stereo[base]"]
    labels = ["[base]"]
    idx = 1
    for item in items:
        src = Path(item["file"])
        if not src.is_absolute():
            src = ROOT / src
        if not src.exists():
            print(f"WARN: Flow foley missing (skipping): {src}")
            continue
        t_in = float(item.get("trim_start", 0.0))
        t_out = float(item.get("trim_end", plan["duration"]))
        speed = float(item.get("speed", 1.0))
        place_ms = max(0, int(round(float(item.get("place_at", 0.0)) * 1000.0)))
        # v4.3: foreground action Foley boosted +3 to +6 dB relative to bed by default
        default_gain = -1.5 if item.get("foreground", False) else -4.5
        gain_db = float(item.get("gain_db", default_gain)) + float(item.get("presence_boost_db", 0.0))
        cmd.extend(["-i", str(src)])
        chain = (
            f"[{idx}:a]atrim=start={t_in:.3f}:end={t_out:.3f},asetpts=PTS-STARTPTS,"
            f"{_atempo_chain(speed)},lowpass=f={int(item.get('lp_hz', 3600))},"
            f"volume={gain_db:.1f}dB,adelay={place_ms}|{place_ms},"
            f"aresample={SR},aformat=channel_layouts=stereo[ff{idx}]"
        )
        filters.append(chain)
        labels.append(f"[ff{idx}]")
        idx += 1
    if len(labels) == 1:
        return None
    out_foley = work_dir / "flow_foley_stem.wav"
    filters.append(f"{''.join(labels)}amix=inputs={len(labels)}:duration=first:normalize=0[aout]")
    cmd.extend(["-filter_complex", ";".join(filters), "-map", "[aout]", "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(out_foley)])
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    if res.returncode != 0:
        raise RuntimeError(f"Flow foley stem build failed: {res.stderr.strip()}")
    return out_foley


def build_audio(plan: dict, out_wav: Path, skip_master: bool = False) -> Path:
    import numpy as np
    import soundfile as sf

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import anime_sfx as asfx
    import synth_audio as sa

    dur = plan["duration"]
    n_target = int(round(dur * SR))
    buf = sa.generate_drone_pad(dur, base_hz=plan["base_hz"], warmth=0.68) * _db_to_lin(plan["drone_db"])

    midi_spec = plan.get("midi_score")
    if midi_spec:
        midi_p = Path(midi_spec["file"]) if isinstance(midi_spec, dict) else Path(midi_spec)
        if not midi_p.is_absolute():
            midi_p = ROOT / midi_p
        if midi_p.is_file():
            import midi_synth as ms
            with tempfile.TemporaryDirectory(prefix="midbed_") as mtd:
                mwav = Path(mtd) / "score.wav"
                ms.render_midi_to_wav(midi_p, mwav, sr=SR, polish=True, strict_v44=bool(midi_spec.get("strict_v44", False)) if isinstance(midi_spec, dict) else False)
                md, msr = sf.read(str(mwav), always_2d=True)
                if msr == SR:
                    gain = _db_to_lin(float(midi_spec.get("gain_db", -2.0)) if isinstance(midi_spec, dict) else -2.0)
                    cp = min(n_target, md.shape[0])
                    buf[:cp] += (md[:cp, :2] if md.shape[1] >= 2 else np.repeat(md[:cp, :1], 2, axis=1)) * gain

    for cue in plan["cues"]:
        ctype = str(cue.get("type", "")).strip()
        if ctype not in VALID_CUES:
            print(f"WARN: Unknown cue type '{ctype}' ignored")
            continue
        t0 = float(cue.get("t", 0.0))
        gain = _db_to_lin(float(cue.get("gain_db", -2.0)))
        if ctype == "pressure_rumble":
            sa._place(buf, sa.cue_pressure_rumble(float(cue.get("dur", 1.8))), t0, gain=gain)
        elif ctype == "chime_arpeggio":
            sa._place(buf, sa.cue_chime_arpeggio(cue.get("notes_hz"), float(cue.get("step_s", 0.14)), float(cue.get("tail_s", 1.5))), t0, gain=gain)
        elif ctype == "tunnel_riser":
            sa._place(buf, sa.cue_tunnel_riser(float(cue.get("dur", 2.0))), t0, gain=gain)
        elif ctype == "bass_drop":
            sa._place(buf, sa.cue_bass_drop(float(cue.get("dur", 1.1))), t0, gain=gain)
        elif ctype == "hook_punch":
            sa._place(buf, _synth_hook_punch(np, float(cue.get("dur", 0.24))), t0, gain=gain)
        elif ctype == "chord_swap":
            sa._place(buf, _synth_chord_swap(np, plan["base_hz"], cue["ratio"], cue["dur"], cue["boost_db"]), t0, gain=1.0)

    # Gently duck music bed under foreground Foley action windows (v4.3)
    _apply_foley_bed_duck(buf, plan["flow_foley"], duck_db=plan["foley_duck_db"])

    sfx_sources: list[str] = []
    for item in plan["anime_sfx"]:
        key = str(item.get("sfx") or item.get("type") or "").strip()
        if not key:
            continue
        src_tag = asfx.place_anime_sfx(
            buf,
            key=key,
            t_cut_s=float(item.get("t", 0.0)),
            fps=plan["fps"],
            gain_db=item.get("gain_db"),
            pan=float(item.get("pan", 0.0)),
        )
        sfx_sources.append(f"{key}({src_tag})")

    for gap in plan["silence_gaps"]:
        gap_len = min(0.20, max(0.04, float(gap.get("dur", 0.14))))
        sa.apply_silence_gap(buf, float(gap["end_s"]), gap_len_s=gap_len)

    # v4.3 punchline_drop: 0.15-0.20s bed mute to <= -28 dB floor -> CC0 gaan/hyoshigi hit at -1f
    drop_tags: list[str] = []
    for pd in plan["punchline_drops"]:
        tag = apply_punchline_drop(
            buf,
            asfx,
            hit_t=pd["hit_t"],
            fps=plan["fps"],
            mute_dur=pd["mute_dur"],
            floor_db=pd["floor_db"],
            sfx_key=pd["sfx"],
            gain_db=pd["gain_db"],
            lead_frames=pd["lead_frames"],
            root_hz=plan["base_hz"],
            tail_s=pd.get("tail_s", 0.82),
        )
        drop_tags.append(f"{pd['sfx']}@{pd['hit_t']:.2f}s({tag})")

    if sfx_sources:
        print(f"OK  ANIME_SFX: {len(sfx_sources)} cues placed -> {', '.join(sfx_sources[:8])}{'...' if len(sfx_sources) > 8 else ''}")
    if drop_tags:
        print(f"OK  PUNCHLINE_DROP: {', '.join(drop_tags)}")

    buf = sa.ensure_bed_floor(buf, floor_db=plan["bed_floor_db"], base_hz=plan["base_hz"])
    out_wav.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as td:
        work = Path(td)
        synth_wav = work / "synth_bed.wav"
        sf.write(str(synth_wav), sa.soft_limit(buf), SR, subtype="PCM_16")
        foley_wav = _render_flow_foley_stem(plan, work)
        raw_mix = work / "raw_mix.wav"
        if foley_wav is not None:
            sa.mix_with_flow_audio(synth_wav, [foley_wav], raw_mix, drone_db=0.0)
        else:
            raw_mix.write_bytes(synth_wav.read_bytes())

        if skip_master:
            out_wav.write_bytes(raw_mix.read_bytes())
            print(f"OK  RAW_AUDIO: {out_wav} ({dur:.2f}s @ {SR}Hz stereo, unmastered)")
            return out_wav

        cmd = [
            sys.executable,
            str(Path(__file__).resolve().parent / "synth_audio.py"),
            "--preset", "master",
            "--master-in", str(raw_mix),
            "--target-lufs", "-14.0",
            "--tp-db", "-1.5",
            "--mid-lift-db", f"{plan['mid_lift_db']:.1f}",
            "--out", str(out_wav),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
        if res.returncode != 0:
            raise RuntimeError(f"synth_audio.py --preset master failed: {res.stderr.strip()}")
        print(res.stdout.strip())
    return out_wav


def main() -> int:
    parser = argparse.ArgumentParser(description="Config-driven v4.3 episode audio builder.")
    parser.add_argument("--ep", required=True, help="Episode slug under episodes/<slug>/")
    parser.add_argument("--script", default=None, help="Optional explicit path to script.json")
    parser.add_argument("--out", default=None, help="Output WAV path (default: tmp/<ep>_audio.wav)")
    parser.add_argument("--skip-master", action="store_true", help="Skip synth_audio.py --preset master")
    parser.add_argument("--dry-run", action="store_true", help="Validate plan and print JSON without rendering")
    args = parser.parse_args()

    script_path = Path(args.script) if args.script else ROOT / "episodes" / args.ep / "script.json"
    if not script_path.exists():
        print(f"FAIL: script not found: {script_path}", file=sys.stderr)
        return 1

    script = json.loads(script_path.read_text(encoding="utf-8"))
    plan = _build_plan(script)
    out_wav = Path(args.out) if args.out else ROOT / "tmp" / f"{args.ep}_audio.wav"

    if args.dry_run:
        print(json.dumps({
            "mode": "dry_run",
            "script": str(script_path),
            "out": str(out_wav),
            "master_cmd": f"synth_audio.py --preset master --target-lufs -14.0 --tp-db -1.5 --mid-lift-db {plan['mid_lift_db']:.1f}",
            "plan": plan,
        }, indent=2))
        return 0

    build_audio(plan, out_wav, skip_master=args.skip_master)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
