#!/usr/bin/env python3
"""Scaffold a clean Holy Elite Ball v4.4 (Blunt Comedy + Outfit Rotation + Anime OST) episode."""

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
    duration: float = 18.5,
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
    b1 = round(d * 0.16, 2)  # <= 3.0s hook
    b2 = round(d * 0.33, 2)  # <= 3.2s reaction
    b3 = round(d * 0.50, 2)  # <= 3.2s side-profile mechanism
    b4 = round(d * 0.67, 2)  # <= 3.2s scale anchor
    b5 = round(d * 0.84, 2)  # <= 3.2s punchline drop / shock twist
    b6 = d                   # crisp match-cut loop

    script = {
        "ep": ep,
        "title": title,
        "format_version": "4.4",
        "composition_id": comp,
        "native_resolution": [270, 480],
        "fps": 24,
        "duration": d,
        "scale_anchor": scale_anchor,
        "science_anchors": ["REAL MECHANISM #1", "REAL MECHANISM #2"],
        "outfit_lock": {
            "preset": "REPLACE_PER_EPISODE_OUTFIT",
            "summary": "Rotate Jay_Anime outfit per setting (see characters/jay_anime_profile.md)",
            "primary_color": "#E63946",
            "secondary_color": "#12182B",
        },
        "prop_lock": {
            "hero_prop": {
                "name": "REPLACE_PROP_NAME",
                "shape": "exact silhouette locked across Start/End plates",
                "primary_color": "#5CF2B0",
                "accent_color": "#FFD043",
            },
            "jay_skin_mid_color": "#6E4229",
        },
        "audio": {
            "bg_music": "fluidsynth_deharsh_v43_or_synth_audio",
            "base_hz": 58.27,
            "drone_level_db": -16.0,
            "bed_floor_db": -28.0,
            "mid_lift_db": 5.0,
            "foley_duck_db": -4.0,
            "phone_hook_ms": 50,
            "cues": [
                {"type": "hook_punch", "t": 0.04, "gain_db": -1.5},
                {"type": "chime_arpeggio", "t": b2, "step_s": 0.12, "tail_s": 1.2, "gain_db": -4.5},
                {"type": "bass_drop", "t": b4, "dur": 1.0, "gain_db": -2.5},
            ],
            "anime_sfx": [
                {"sfx": "don", "t": 0.04, "gain_db": -1.5, "pan": 0.0},
                {"sfx": "sparkle", "t": b1, "gain_db": -3.0, "pan": -0.2},
                {"sfx": "whoosh", "t": b2, "gain_db": -2.0, "pan": 0.25},
                {"sfx": "slash", "t": b3, "gain_db": -2.0, "pan": 0.0},
                {"sfx": "hyoshigi", "t": b5, "gain_db": -2.0, "pan": 0.1},
            ],
            "chord_swaps": [
                {"t": b1, "dur": 1.4, "ratio": 1.25, "boost_db": 3.5},
                {"t": b3, "dur": 1.6, "ratio": 1.5, "boost_db": 3.5},
            ],
            "punchline_drop": {
                "hit_t": b4,
                "mute_dur": 0.17,
                "floor_db": -29.0,
                "sfx": "gaan_resonant_v44",
                "tail_s": 0.82,
                "gain_db": -0.5,
                "lead_frames": -1,
            },
            "silence_gaps": [],
            "flow_foley": [],
        },
        "beats": [
            {"id": "shot1_hook", "t_start": 0.0, "t_end": b1, "caption": "HOOK LINE GOES HERE", "caption_style": "cleanOutline", "backdrop": "sunburstPop", "camera": "offCenterL", "polarity": "brightBg", "face_bbox": [74, 200, 152, 298], "source": f"{asset_tag}_shot1.mp4"},
            {"id": "shot2_setup", "t_start": b1, "t_end": b2, "caption": "CUTE ANIME REACTION", "caption_style": "ribbonSlant", "wipe": "mangaDiagonalSlash", "backdrop": "shoujoSparkle", "camera": "offCenterR", "polarity": "brightBg", "face_bbox": [118, 200, 196, 298], "source": f"{asset_tag}_shot2.mp4"},
            {"id": "shot3_mech", "t_start": b2, "t_end": b3, "caption": "CLEAR SIDE PROFILE", "caption_style": "stampBar", "wipe": "speedLineSweep", "backdrop": "bioCutaway", "anatomy_view": "side_profile", "camera": "mcu", "polarity": "darkBg", "source": f"{asset_tag}_shot3.mp4"},
            {"id": "shot4_anchor", "t_start": b3, "t_end": b4, "caption": scale_anchor, "caption_style": "mangaBox", "wipe": "shutterFlash", "backdrop": "speedStripes", "camera": "panLR", "polarity": "brightBg", "source": f"{asset_tag}_shot4.mp4"},
            {"id": "shot5_twist", "t_start": b4, "t_end": b5, "caption": "SHOCK TWIST PAYOFF!", "caption_style": "spikyShout", "wipe": "panelTear", "backdrop": "shockLightning", "camera": "zoomPunch", "polarity": "brightBg", "face_bbox": [96, 200, 174, 298], "source": f"{asset_tag}_shot5.mp4"},
            {"id": "shot6_loop", "t_start": b5, "t_end": b6, "caption": "", "backdrop": "sunburstPop", "camera": "wide", "polarity": "brightBg", "source": f"{asset_tag}_shot1_frame0.png"},
        ],
        "upload": {
            "ig_caption": f"{title}. Replace with action-synced hook + share CTA. #bodyscience #biology #holyeliteball",
            "tiktok_caption": f"{title}. Replace with short hook + send trigger. #bodyscience #biology #holyeliteball",
            "yt_title": title[:60],
            "yt_description": f"{title}. Replace with plain-English summary and medical caution.\n\n#Shorts #bodyscience #biology #holyeliteball",
            "pinned_comment": "Replace with concise mechanism, cautions, and verified PubMed PMIDs (keep <= 1,800 chars for IG).",
        },
    }
    script_path.write_text(json.dumps(script, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    upload_md = f"""# Upload Pack — {ep} ({title})

## 1. Instagram Reels (`@holyeliteball.bio`)
- Settings: Creator, Public, Highest quality ON, Auto-captions OFF, AI label OFF
- Audio Name: `Holy Elite Ball — {title}`
- Scale Anchor (Saves driver): {scale_anchor}
- Copy/Visual Sync Check: `[ ]` Exact visible action matches caption (mouth vs nose) AND zero spoiler gags before reveal.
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

## 4. Pinned Comment (Keep <= 1,800 chars for IG; split PMID reply if longer)
{script["upload"]["pinned_comment"]}

Sources (PubMed PMIDs, plain non-URL references — replace with verified 7-8 digit PMIDs before publishing):
- Author et al. (Year), *Journal* — Title. <!-- verify PMID on pubmed.ncbi.nlm.nih.gov -->

## 5. Cover (`4:5`, exact `1080x1350`)
`cover_{ep}.png` — built via `scripts/make_cover.py` (exact `1080x1350`).
"""
    upload_path.write_text(upload_md, encoding="utf-8")

    total_f = int(round(d * 24))
    f1 = int(round(b1 * 24))
    f2 = int(round(b2 * 24))
    f3 = int(round(b3 * 24))
    f4 = int(round(b4 * 24))
    f5 = int(round(b5 * 24))
    tsx = f'''import React from "react";
import {{ ExcludeBox, JP_PALETTE }} from "./jpPalette";
import {{
  EpisodeCalloutSpec,
  EpisodeCaptionSpec,
  EpisodeMangaSfxSpec,
  EpisodeShotSpec,
  PixelEpisodeShell,
}} from "./PixelEpisodeShell";

// Auto-scaffolded v4.3 Sharp Anime Edition shell ({d:.2f}s / {total_f}f @ 24fps, native 270x480 -> 4x 1080x1920).
const BASE = "{asset_tag}";
const FACE_S1: ExcludeBox[] = [[74, 200, 152, 298]];
const FACE_S2: ExcludeBox[] = [[118, 200, 196, 298]];
const FACE_S5: ExcludeBox[] = [[96, 200, 174, 298]];

const SHOTS: EpisodeShotSpec[] = [
  {{ id: "shot1", startFrame: 0, durationFrames: {f1}, basePath: BASE, folder: "shot1", backdrop: {{ mood: "sunburstPop" }}, camera: {{ preset: "offCenterL" }}, impact: {{ triggerFrame: 0, variant: "vermilionGold", captionScrim: false }} }},
  {{ id: "shot2", startFrame: {f1}, durationFrames: {f2 - f1}, basePath: BASE, folder: "shot2", backdrop: {{ mood: "shoujoSparkle" }}, camera: {{ preset: "offCenterR" }}, wipeIn: {{ mode: "mangaDiagonalSlash", durationFrames: 5, accentColor: JP_PALETTE.festivalGold }} }},
  {{ id: "shot3", startFrame: {f2}, durationFrames: {f3 - f2}, basePath: BASE, folder: "shot3", backdrop: {{ mood: "bioCutaway" }}, camera: {{ preset: "mcu" }}, wipeIn: {{ mode: "speedLineSweep", durationFrames: 5, accentColor: JP_PALETTE.electricCyan }} }},
  {{ id: "shot4", startFrame: {f3}, durationFrames: {f4 - f3}, basePath: BASE, folder: "shot4", backdrop: {{ mood: "speedStripes" }}, camera: {{ preset: "panLR" }}, wipeIn: {{ mode: "shutterFlash", durationFrames: 2 }} }},
  {{ id: "shot5", startFrame: {f4}, durationFrames: {f5 - f4}, basePath: BASE, folder: "shot5", backdrop: {{ mood: "shockLightning" }}, camera: {{ preset: "zoomPunch", punchAt: 0, shakePx: 3 }}, wipeIn: {{ mode: "panelTear", durationFrames: 5, accentColor: JP_PALETTE.vermilionCoral }}, impact: {{ triggerFrame: 0, variant: "bw" }} }},
];

// Measure exact (targetX, targetY) on `build_qa.py --mode grid` before finalizing!
const CALLOUTS: EpisodeCalloutSpec[] = [
  {{ startFrame: {f2 + 8}, durationFrames: {max(12, f3 - f2 - 12)}, label: "KEY PATH", x: 20, y: 206, targetX: 138, targetY: 252, accentColor: JP_PALETTE.festivalGold, fontSize: 9 }},
];

const MANGA_SFX: EpisodeMangaSfxSpec[] = [
  {{ startFrame: 0, durationFrames: {min(26, f1)}, text: "ドン!!", x: 126, y: 190, size: "lg", color: JP_PALETTE.vermilionCoral, stepX: 20, stepY: 14, jitter: 1, excludeBoxes: FACE_S1 }},
  {{ startFrame: {f1 + 5}, durationFrames: {min(24, f2 - f1 - 5)}, text: "キラッ", x: 20, y: 192, size: "md", color: JP_PALETTE.festivalGold, stepX: 18, stepY: 10, jitter: 0, excludeBoxes: FACE_S2 }},
  {{ startFrame: {f4 + 5}, durationFrames: {min(26, f5 - f4 - 5)}, text: "ガーン", x: 20, y: 174, size: "lg", color: JP_PALETTE.festivalGold, rimColor: JP_PALETTE.vermilionCoral, stepX: 18, stepY: 12, jitter: 1, excludeBoxes: FACE_S5 }},
];

const CAPTIONS: EpisodeCaptionSpec[] = [
  {{ startFrame: 0, durationFrames: {f1}, polarity: "brightBg", captionStyle: "cleanOutline", skipPopOnFrame0: true, y: 74, baseSize: 13, lines: [[{{ text: "HOOK " }}, {{ text: "GOES HERE", color: JP_PALETTE.vermilionCoral }}]] }},
  {{ startFrame: {f1}, durationFrames: {f2 - f1}, polarity: "brightBg", captionStyle: "ribbonSlant", accentColor: JP_PALETTE.sakuraPink, y: 74, baseSize: 13, lines: [[{{ text: "ANIME " }}, {{ text: "REACTION", color: "#8F144D" }}]] }},
  {{ startFrame: {f2}, durationFrames: {f3 - f2}, polarity: "darkBg", captionStyle: "stampBar", accentColor: JP_PALETTE.electricCyan, y: 74, baseSize: 12, lines: [[{{ text: "SIDE " }}, {{ text: "PROFILE", color: JP_PALETTE.matchaMint }}]] }},
  {{ startFrame: {f3}, durationFrames: {f4 - f3}, polarity: "brightBg", captionStyle: "mangaBox", y: 74, baseSize: 12, lines: [[{{ text: "{scale_anchor[:20].upper()}", color: "#005E80" }}]] }},
  {{ startFrame: {f4}, durationFrames: {f5 - f4}, polarity: "brightBg", captionStyle: "spikyShout", accentColor: JP_PALETTE.festivalGold, y: 78, baseSize: 13, lines: [[{{ text: "SHOCK " }}, {{ text: "TWIST!", color: "#C81E4C" }}]] }},
];

export const {comp}: React.FC = () => (
  <PixelEpisodeShell
    shots={{SHOTS}}
    captions={{CAPTIONS}}
    mangaSfx={{MANGA_SFX}}
    callouts={{CALLOUTS}}
    particles={{{{ count: 16, opacity: 0.18 }}}}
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
    parser = argparse.ArgumentParser(description="Scaffold a clean v4.3 Sharp Anime Edition episode.")
    parser.add_argument("--ep", required=True, help="Episode slug (e.g. ep07-brain-freeze)")
    parser.add_argument("--title", required=True, help="Episode title")
    parser.add_argument("--comp", default=None, help="Remotion composition ID (auto-derived if omitted)")
    parser.add_argument("--duration", type=float, default=18.5, help="Target runtime in seconds (v4.3: 17-20s, soft default 18.5s)")
    parser.add_argument("--scale-anchor", default="1 SCOOP ≈ 1 KG STEAK", help="Plain-English Saves scale anchor with units")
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
