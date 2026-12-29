#!/usr/bin/env python3
"""Scaffold a clean Holy Elite Ball v4.2 (True Anime Edition) episode.

Defaults to 22.0s (528f @ 24fps), >= 3 vibrant anime backdrops, varied camera presets,
adaptive caption polarity (darkBg/brightBg), giant stepped MangaSfxStamp, DNA-synced
CC0 anime_sfx cues, and Bayer cross-dither match-cut loop.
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
    duration: float = 22.0,
    scale_anchor: str = "1 SCOOP ≈ 1 KG STEAK",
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
    b1 = round(d * 0.14, 2)  # hook burst
    b2 = round(d * 0.34, 2)  # bright setup / pop
    b3 = round(d * 0.56, 2)  # bio cutaway mechanism
    b4 = round(d * 0.76, 2)  # scale anchor reveal
    b5 = round(d * 0.91, 2)  # shock twist / payoff -> match-cut loop

    script = {
        "ep": ep,
        "title": title,
        "format_version": "4.2",
        "composition_id": comp,
        "native_resolution": [270, 480],
        "fps": 24,
        "duration": d,
        "scale_anchor": scale_anchor,
        "audio": {
            "bg_music": "fluidsynth_polished_or_synth_audio",
            "base_hz": 58.27,
            "drone_level_db": -16.0,
            "bed_floor_db": -28.0,
            "mid_lift_db": 5.0,
            "phone_hook_ms": 50,
            "cues": [
                {"type": "hook_punch", "t": 0.04, "gain_db": -1.5},
                {"type": "pressure_rumble", "t": b2, "dur": 1.8, "gain_db": -6.0},
                {"type": "chime_arpeggio", "t": b3, "step_s": 0.12, "tail_s": 1.5, "gain_db": -4.0},
                {"type": "bass_drop", "t": b4, "dur": 1.1, "gain_db": -2.0},
            ],
            "anime_sfx": [
                {"sfx": "don", "t": 0.04, "gain_db": -1.5, "pan": 0.0},
                {"sfx": "sparkle", "t": b1, "gain_db": -3.0, "pan": -0.2},
                {"sfx": "whoosh", "t": b2, "gain_db": -2.0, "pan": 0.25},
                {"sfx": "jan", "t": b3, "gain_db": -2.0, "pan": 0.0},
                {"sfx": "gaan", "t": b4, "gain_db": -1.0, "pan": 0.0},
                {"sfx": "hyoshigi", "t": b5, "gain_db": -2.5, "pan": 0.1},
            ],
            "chord_swaps": [
                {"t": b1, "dur": 1.6, "ratio": 1.25, "boost_db": 4.0},
                {"t": b3, "dur": 1.8, "ratio": 1.5, "boost_db": 3.5},
            ],
            "silence_gaps": [
                {"end_s": b4, "dur": 0.12},
            ],
            "flow_foley": [],
        },
        "beats": [
            {"id": "shot1_hook", "t_start": 0.0, "t_end": b1, "caption": "HOOK LINE GOES HERE", "backdrop": "sunburstPop", "camera": "offCenterL", "polarity": "brightBg", "source": f"{asset_tag}_shot1.mp4"},
            {"id": "shot2_setup", "t_start": b1, "t_end": b2, "caption": "CUTE ANIME REACTION", "backdrop": "shoujoSparkle", "camera": "offCenterR", "polarity": "brightBg", "source": f"{asset_tag}_shot2.mp4"},
            {"id": "shot3_mech", "t_start": b2, "t_end": b3, "caption": "PLAIN ENGLISH MECHANISM", "backdrop": "bioCutaway", "camera": "panLR", "polarity": "darkBg", "source": f"{asset_tag}_shot3.mp4"},
            {"id": "shot4_anchor", "t_start": b3, "t_end": b4, "caption": scale_anchor, "backdrop": "speedStripes", "camera": "mcu", "polarity": "brightBg", "source": f"{asset_tag}_shot4.mp4"},
            {"id": "shot5_twist", "t_start": b4, "t_end": b5, "caption": "COMEDIC SHOCK TWIST!", "backdrop": "shockLightning", "camera": "zoomPunch", "polarity": "darkBg", "source": f"{asset_tag}_shot5.mp4"},
            {"id": "shot6_loop", "t_start": b5, "t_end": d, "caption": "", "backdrop": "sunburstPop", "camera": "wide", "polarity": "brightBg", "source": f"{asset_tag}_shot1_frame0.png"},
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
    f5 = int(round(b5 * 24))
    tsx = f'''import React from "react";
import {{ JP_PALETTE }} from "./jpPalette";
import {{
  EpisodeCalloutSpec,
  EpisodeCaptionSpec,
  EpisodeMangaSfxSpec,
  EpisodeShotSpec,
  PixelEpisodeShell,
}} from "./PixelEpisodeShell";

// Auto-scaffolded v4.2 True Anime Edition shell ({d:.2f}s / {total_f}f @ 24fps, native 270x480 -> 4x 1080x1920).
const BASE = "{asset_tag}";

const SHOTS: EpisodeShotSpec[] = [
  {{ id: "shot1", startFrame: 0, durationFrames: {f1}, basePath: BASE, folder: "shot1", backdrop: {{ mood: "sunburstPop" }}, camera: {{ preset: "offCenterL" }}, impact: {{ triggerFrame: 0, variant: "vermilionGold", captionScrim: false }} }},
  {{ id: "shot2", startFrame: {f1}, durationFrames: {f2 - f1}, basePath: BASE, folder: "shot2", backdrop: {{ mood: "shoujoSparkle" }}, camera: {{ preset: "offCenterR" }}, wipeIn: {{ mode: "petalBurst", durationFrames: 5 }} }},
  {{ id: "shot3", startFrame: {f2}, durationFrames: {f3 - f2}, basePath: BASE, folder: "shot3", backdrop: {{ mood: "bioCutaway" }}, camera: {{ preset: "panLR" }}, wipeIn: {{ mode: "whipRibbon", durationFrames: 4, accentColor: JP_PALETTE.electricCyan }} }},
  {{ id: "shot4", startFrame: {f3}, durationFrames: {f4 - f3}, basePath: BASE, folder: "shot4", backdrop: {{ mood: "speedStripes" }}, camera: {{ preset: "mcu" }}, wipeIn: {{ mode: "shutterFlash", durationFrames: 2 }} }},
  {{ id: "shot5", startFrame: {f4}, durationFrames: {f5 - f4}, basePath: BASE, folder: "shot5", backdrop: {{ mood: "shockLightning" }}, camera: {{ preset: "zoomPunch", punchAt: 0, shakePx: 3 }}, impact: {{ triggerFrame: 0, variant: "bw" }} }},
];

const CALLOUTS: EpisodeCalloutSpec[] = [
  {{ startFrame: {f2 + 8}, durationFrames: {max(12, f3 - f2 - 12)}, label: "KEY MECHANISM", x: 18, y: 210, targetX: 140, targetY: 250, accentColor: JP_PALETTE.festivalGold }},
];

const MANGA_SFX: EpisodeMangaSfxSpec[] = [
  {{ startFrame: 0, durationFrames: {min(26, f1)}, text: "ドン!!", x: 126, y: 190, size: "titan", color: JP_PALETTE.vermilionCoral, stepX: 22, stepY: 16, jitter: 2 }},
  {{ startFrame: {f1 + 4}, durationFrames: {min(26, f2 - f1)}, text: "キラッ", x: 18, y: 192, size: "lg", color: JP_PALETTE.festivalGold, stepX: 18, stepY: 12, jitter: 0 }},
  {{ startFrame: {f4}, durationFrames: {min(30, f5 - f4)}, text: "ガーン", x: 24, y: 170, size: "titan", color: JP_PALETTE.festivalGold, rimColor: JP_PALETTE.vermilionCoral, stepX: 24, stepY: 14, jitter: 2 }},
];

const CAPTIONS: EpisodeCaptionSpec[] = [
  {{ startFrame: 0, durationFrames: {f1}, polarity: "brightBg", skipPopOnFrame0: true, y: 74, baseSize: 13, lines: [[{{ text: "HOOK " }}, {{ text: "GOES HERE", color: JP_PALETTE.vermilionCoral }}]] }},
  {{ startFrame: {f1}, durationFrames: {f2 - f1}, polarity: "brightBg", y: 74, baseSize: 13, lines: [[{{ text: "ANIME " }}, {{ text: "REACTION", color: "#B81D65" }}]] }},
  {{ startFrame: {f2}, durationFrames: {f3 - f2}, polarity: "darkBg", scrim: true, y: 74, baseSize: 13, lines: [[{{ text: "PLAIN " }}, {{ text: "MECHANISM", color: JP_PALETTE.electricCyan }}]] }},
  {{ startFrame: {f3}, durationFrames: {f4 - f3}, polarity: "brightBg", y: 74, baseSize: 12, lines: [[{{ text: "{scale_anchor[:20].upper()}", color: "#005E80" }}]] }},
  {{ startFrame: {f4}, durationFrames: {f5 - f4}, polarity: "darkBg", scrim: true, y: 74, baseSize: 13, lines: [[{{ text: "SHOCK " }}, {{ text: "TWIST!", color: JP_PALETTE.festivalGold }}]] }},
];

export const {comp}: React.FC = () => (
  <PixelEpisodeShell
    shots={{SHOTS}}
    captions={{CAPTIONS}}
    mangaSfx={{MANGA_SFX}}
    callouts={{CALLOUTS}}
    particles={{{{ count: 22, opacity: 0.24 }}}}
    loop={{{{
      mode: "bayerCrossDither",
      ditherFrames: 6,
      startFrame: {f5},
      durationFrames: {total_f - f5},
      fromSrc: `${{BASE}}/shot5/f_{str(max(1, f5 - f4)).zfill(3)}.png`,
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
    parser = argparse.ArgumentParser(description="Scaffold a clean v4.2 True Anime Edition episode.")
    parser.add_argument("--ep", required=True, help="Episode slug (e.g. ep06-creatine)")
    parser.add_argument("--title", required=True, help="Episode title")
    parser.add_argument("--comp", default=None, help="Remotion composition ID (auto-derived if omitted)")
    parser.add_argument("--duration", type=float, default=22.0, help="Target runtime in seconds (v4.2: 20-26s, rec 21-24s)")
    parser.add_argument("--scale-anchor", default="1 SCOOP ≈ 1 KG STEAK", help="Plain-English Saves scale anchor")
    parser.add_argument("--out-root", default=str(ROOT), help="Root directory to write into (use tmp/... for dry-run)")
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
