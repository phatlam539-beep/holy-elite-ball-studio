#!/usr/bin/env python3
"""Scaffold a clean Holy Elite Ball v4.1 episode (replaces legacy 180x320 make_ep.py workflow).

Creates:
  - <out-root>/episodes/<slug>/script.json (format_version "4.1", 270x480 @ 24fps, audio cues, scale_anchor)
  - <out-root>/episodes/<slug>/upload.md (IG, separated YT TITLE/DESCRIPTION, TikTok, Pinned Comment + PMIDs block)
  - <out-root>/engine/src/v3/<CompId>.tsx (thin PixelEpisodeShell stub)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent


def _slug_to_comp_id(slug: str) -> str:
    parts = [p for p in re.split(r"[^a-zA-Z0-9]+", slug) if p]
    return "".join(p[:1].upper() + p[1:] for p in parts)


def scaffold_episode(
    ep: str,
    title: str,
    comp_id: str | None = None,
    duration: float = 15.0,
    scale_anchor: str = "PRESSURE ≈ HEAVY SQUAT",
    out_root: Path = ROOT,
    overwrite: bool = False,
) -> list[Path]:
    comp = comp_id or _slug_to_comp_id(ep)
    asset_tag = ep.split("-")[0]
    ep_dir = out_root / "episodes" / ep
    tsx_path = out_root / "engine" / "src" / "v3" / f"{comp}.tsx"
    script_path = ep_dir / "script.json"
    upload_path = ep_dir / "upload.md"

    for p in (script_path, upload_path, tsx_path):
        if p.exists() and not overwrite:
            raise FileExistsError(f"Refusing to overwrite existing file (pass --overwrite): {p}")

    ep_dir.mkdir(parents=True, exist_ok=True)
    tsx_path.parent.mkdir(parents=True, exist_ok=True)

    d = round(float(duration), 2)
    b1, b2, b3, b4 = round(d * 0.20, 2), round(d * 0.46, 2), round(d * 0.78, 2), round(d * 0.90, 2)

    script = {
        "ep": ep,
        "title": title,
        "format_version": "4.1",
        "composition_id": comp,
        "native_resolution": [270, 480],
        "fps": 24,
        "duration": d,
        "scale_anchor": scale_anchor,
        "audio": {
            "bg_music": "synth_audio_58.27hz_drone_pad",
            "base_hz": 58.27,
            "drone_level_db": -16.0,
            "bed_floor_db": -30.0,
            "phone_hook_ms": 50,
            "cues": [
                {"type": "hook_punch", "t": 0.05, "gain_db": -1.5},
                {"type": "pressure_rumble", "t": 0.6, "dur": 1.6, "gain_db": -6.0},
                {"type": "chime_arpeggio", "t": b2, "step_s": 0.14, "tail_s": 1.4, "gain_db": -4.0},
                {"type": "bass_drop", "t": b3, "dur": 1.0, "gain_db": -2.0},
            ],
            "chord_swaps": [
                {"t": b1, "dur": 1.6, "ratio": 1.25, "boost_db": 4.0},
                {"t": b2, "dur": 1.8, "ratio": 1.5, "boost_db": 3.5},
            ],
            "silence_gaps": [
                {"end_s": b3, "dur": 0.12},
            ],
            "flow_foley": [],
        },
        "beats": [
            {"id": "shot1_hook", "t_start": 0.0, "t_end": b1, "caption": "HOOK LINE GOES HERE", "source": f"{asset_tag}_shot1.mp4"},
            {"id": "shot2_mech", "t_start": b1, "t_end": b2, "caption": "PLAIN ENGLISH MECHANISM", "source": f"{asset_tag}_shot2.mp4"},
            {"id": "shot3_anchor", "t_start": b2, "t_end": b3, "caption": scale_anchor, "source": f"{asset_tag}_shot3.mp4"},
            {"id": "shot4_payoff", "t_start": b3, "t_end": b4, "caption": "SHARP PAYOFF BEAT", "source": f"{asset_tag}_shot4.mp4"},
            {"id": "shot5_loop", "t_start": b4, "t_end": d, "caption": "", "source": f"{asset_tag}_shot1_frame0.png"},
        ],
        "upload": {
            "ig_caption": f"{title}. Replace with crisp hook + share CTA. #bodyscience #biology #holyeliteball",
            "tiktok_caption": f"{title}. Replace with short hook + send trigger. #bodyscience #biology #holyeliteball",
            "yt_title": title[:60],
            "yt_description": f"{title}. Replace with plain-English summary and medical caution.\n\n#Shorts #bodyscience #biology #holyeliteball",
            "pinned_comment": "Replace with deeper mechanism, individual variability, medical cautions, and verified PubMed PMIDs.",
        },
    }
    script_path.write_text(json.dumps(script, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    upload_md = f"""# Upload Pack — {ep} ({title})

## 1. Instagram Reels (`@holyeliteball.bio`)
- Settings: Creator, Public, Highest quality ON, Auto-captions OFF, AI label OFF
- Audio Name: `Holy Elite Ball — {title}`
- Scale Anchor (Saves driver): {scale_anchor}
- Caption:

{script["upload"]["ig_caption"]}

## 2. YouTube Shorts (`@holyeliteball`)
- Category: Science & Technology | English (US) | Not made for kids
- Subtitles Reminder: Upload EN + VI .srt subtitles in YouTube Studio after publishing.

TITLE:
{script["upload"]["yt_title"]}

DESCRIPTION:
{script["upload"]["yt_description"]}

## 3. TikTok (Cross-post)
- Caption: {script["upload"]["tiktok_caption"]}

## 4. Pinned Comment (Drop & Pin 30–60 min after posting)
{script["upload"]["pinned_comment"]}

Sources (PubMed PMIDs, plain non-URL references — replace with verified 7–8 digit PMIDs before publishing):
- Author et al. (Year), *Journal* — Title. <!-- verify PMID on pubmed.ncbi.nlm.nih.gov -->

## 5. Cover (`4:5`, exact `1080x1350`)
`cover_{ep}.png` — built via `scripts/make_cover.py` (exact `1080x1350`, NOT `4x 270x337 = 1080x1348`).
"""
    upload_path.write_text(upload_md, encoding="utf-8")

    total_f = int(round(d * 24))
    f1 = int(round(b1 * 24))
    f2 = int(round(b2 * 24))
    f3 = int(round(b3 * 24))
    f4 = int(round(b4 * 24))
    tsx = f'''import React from "react";
import {{ JP_PALETTE }} from "./jpPalette";
import {{ EpisodeCalloutSpec, EpisodeCaptionSpec, EpisodeShotSpec, PixelEpisodeShell }} from "./PixelEpisodeShell";

// Auto-scaffolded v4.1 episode shell ({d:.2f}s / {total_f}f @ 24fps, native 270x480 -> 4x 1080x1920).
const BASE = "{asset_tag}";

const SHOTS: EpisodeShotSpec[] = [
  {{ id: "shot1", startFrame: 0, durationFrames: {f1}, basePath: BASE, folder: "shot1", impact: {{ triggerFrame: 0, variant: "vermilionGold" }} }},
  {{ id: "shot2", startFrame: {f1}, durationFrames: {f2 - f1}, basePath: BASE, folder: "shot2", wipeIn: {{ mode: "mangaDiagonal", durationFrames: 8 }} }},
  {{ id: "shot3", startFrame: {f2}, durationFrames: {f3 - f2}, basePath: BASE, folder: "shot3", wipeIn: {{ mode: "shutterFlash", durationFrames: 4 }} }},
  {{ id: "shot4", startFrame: {f3}, durationFrames: {f4 - f3}, basePath: BASE, folder: "shot4", impact: {{ triggerFrame: 0, variant: "bw" }} }},
];

const CALLOUTS: EpisodeCalloutSpec[] = [
  {{ startFrame: {f1 + 8}, durationFrames: {max(12, f2 - f1 - 12)}, label: "KEY NERVE", x: 18, y: 210, targetX: 140, targetY: 250, accentColor: JP_PALETTE.festivalGold }},
];

const CAPTIONS: EpisodeCaptionSpec[] = [
  {{ startFrame: 0, durationFrames: {f1}, lines: [[{{ text: "HOOK " }}, {{ text: "GOES HERE", color: JP_PALETTE.festivalGold }}]], y: 74, baseSize: 13, skipPopOnFrame0: true, sfxStamp: "ドン!!", sfxColor: JP_PALETTE.vermilionCoral, sfxPos: [176, 102] }},
  {{ startFrame: {f1}, durationFrames: {f2 - f1}, lines: [[{{ text: "PLAIN " }}, {{ text: "MECHANISM", color: JP_PALETTE.electricCyan }}]], y: 72, baseSize: 13 }},
  {{ startFrame: {f2}, durationFrames: {f3 - f2}, lines: [[{{ text: "{scale_anchor[:20].upper()}", color: JP_PALETTE.sakuraPink }}]], y: 72, baseSize: 12 }},
  {{ startFrame: {f3}, durationFrames: {total_f - f3}, lines: [[{{ text: "PAYOFF", color: JP_PALETTE.matchaMint }}]], y: 74, baseSize: 13, sfxStamp: "キラッ", sfxColor: JP_PALETTE.festivalGold, sfxPos: [176, 102] }},
];

export const {comp}: React.FC = () => (
  <PixelEpisodeShell
    shots={{SHOTS}}
    captions={{CAPTIONS}}
    callouts={{CALLOUTS}}
    particles={{{{ count: 24, opacity: 0.28 }}}}
    loop={{{{
      startFrame: {f4},
      durationFrames: {total_f - f4},
      fromSrc: `${{BASE}}/shot4/f_{str(max(1, f4 - f3)).zfill(3)}.png`,
      toSrc: `${{BASE}}/{asset_tag}_shot1_frame0.png`,
    }}}}
  />
);
'''
    tsx_path.write_text(tsx, encoding="utf-8")
    created = [script_path, upload_path, tsx_path]
    for p in created:
        print(f"OK  SCAFFOLD: {p}")
    print(f"NEXT: Register <Composition id=\"{comp}\" component={{{comp}}} durationInFrames={{{total_f}}} fps={{24}} width={{270}} height={{480}} /> in engine/src/Root.tsx")
    return created


def main() -> int:
    parser = argparse.ArgumentParser(description="Scaffold a clean v4.1 Holy Elite Ball episode.")
    parser.add_argument("--ep", required=True, help="Episode slug (e.g. ep05-own-fart-smell-good)")
    parser.add_argument("--title", required=True, help="Episode title")
    parser.add_argument("--comp", default=None, help="Remotion composition ID (auto-derived if omitted)")
    parser.add_argument("--duration", type=float, default=15.0, help="Target runtime in seconds (v4.1: 13-15s)")
    parser.add_argument("--scale-anchor", default="PRESSURE ≈ HEAVY SQUAT", help="Plain-English Saves scale anchor")
    parser.add_argument("--out-root", default=str(ROOT), help="Root directory to write into (use /tmp/... for dry-run)")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    scaffold_episode(
        ep=args.ep,
        title=args.title,
        comp_id=args.comp,
        duration=args.duration,
        scale_anchor=args.scale_anchor,
        out_root=Path(args.out_root),
        overwrite=args.overwrite,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
