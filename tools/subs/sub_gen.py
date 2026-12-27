"""Kinetic ASS subtitle generator & FFmpeg burn helper for Elite Ball Knowledge."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pysubs2

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

FALLBACK_FFMPEG_BIN = Path(
    r"C:\Users\Asus\AppData\Local\Microsoft\WinGet\Packages"
    r"\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe"
    r"\ffmpeg-9.1-full_build\bin"
)

ROLE_HEX_MAP: dict[str, str] = {
    "gold": "#FFD23F",
    "cyan": "#38BDF8",
    "green": "#22C55E",
    "red": "#EF4444",
}
DEFAULT_TEXT_HEX = "#F8FAFC"
OUTLINE_HEX = "#0A0E1A"
HEX_RE = re.compile(r"^#([0-9A-Fa-f]{2})([0-9A-Fa-f]{2})([0-9A-Fa-f]{2})$")
BAD_FILTER_CHARS = set("':,;[]\\")


def resolve_binary(name: str) -> str:
    """Resolve ffmpeg or ffprobe in order: PATH -> WinGet 9.1 bin -> WinGet glob."""
    found = shutil.which(name)
    if found:
        return found

    exe_name = f"{name}.exe"
    candidate = FALLBACK_FFMPEG_BIN / exe_name
    if candidate.is_file():
        return str(candidate)

    local_app = os.environ.get("LOCALAPPDATA", "")
    if local_app:
        pkg_root = Path(local_app) / "Microsoft" / "WinGet" / "Packages"
        if pkg_root.is_dir():
            matches = sorted(pkg_root.glob(f"Gyan.FFmpeg*/*/bin/{exe_name}"), reverse=True)
            for match in matches:
                if match.is_file():
                    return str(match)

    raise FileNotFoundError(
        f"Could not locate '{name}'. Install FFmpeg via WinGet (Gyan.FFmpeg) or add it to PATH."
    )


def parse_hex_rgb(hex_rgb: str) -> tuple[int, int, int]:
    """Validate #RRGGBB string and return (r, g, b) ints."""
    match = HEX_RE.match(hex_rgb.strip())
    if not match:
        raise ValueError(f"Invalid #RRGGBB hex color: {hex_rgb!r}")
    return int(match.group(1), 16), int(match.group(2), 16), int(match.group(3), 16)


def hex_to_ass_style_color(hex_rgb: str, alpha: int = 0) -> str:
    """Convert #RRGGBB to 8-digit ASS [V4+ Styles] color &HAABBGGRR."""
    if not (0 <= alpha <= 255):
        raise ValueError(f"ASS alpha must be 0..255, got {alpha}")
    r, g, b = parse_hex_rgb(hex_rgb)
    return f"&H{alpha:02X}{b:02X}{g:02X}{r:02X}"


def hex_to_ass_inline_color(hex_rgb: str) -> str:
    """Convert #RRGGBB to 6-digit ASS inline override color &HBBGGRR&."""
    r, g, b = parse_hex_rgb(hex_rgb)
    return f"&H{b:02X}{g:02X}{r:02X}&"


def escape_ass_text(text: str) -> str:
    """Escape literal backslash and braces so user text cannot corrupt ASS tags."""
    return text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")


def apply_highlights(text: str, highlight_terms: list[dict[str, str]]) -> str:
    """Apply non-overlapping, longest-term-first case-insensitive highlights in a single pass."""
    if not highlight_terms:
        return escape_ass_text(text)

    ordered = sorted(
        (item for item in highlight_terms if item.get("term")),
        key=lambda item: len(item["term"]),
        reverse=True,
    )

    spans: list[tuple[int, int, str]] = []
    occupied = [False] * len(text)

    for item in ordered:
        term = item["term"]
        role = item.get("role", "")
        hex_color = ROLE_HEX_MAP.get(role, DEFAULT_TEXT_HEX)
        pattern = re.compile(rf"(?<!\w){re.escape(term)}(?!\w)", re.IGNORECASE)

        for match in pattern.finditer(text):
            start, end = match.start(), match.end()
            if start < end and not any(occupied[start:end]):
                for idx in range(start, end):
                    occupied[idx] = True
                spans.append((start, end, hex_color))

    if not spans:
        return escape_ass_text(text)

    spans.sort(key=lambda s: s[0])
    default_inline = hex_to_ass_inline_color(DEFAULT_TEXT_HEX)
    parts: list[str] = []
    cursor = 0

    for start, end, hex_color in spans:
        if cursor < start:
            parts.append(escape_ass_text(text[cursor:start]))
        color_tag = hex_to_ass_inline_color(hex_color)
        parts.append(f"{{\\1c{color_tag}}}{escape_ass_text(text[start:end])}{{\\1c{default_inline}}}")
        cursor = end

    if cursor < len(text):
        parts.append(escape_ass_text(text[cursor:]))

    return "".join(parts)


def chunk_phrase(text: str, max_words: int) -> list[str]:
    """Split text into concise chunks of at most max_words words (1-2 lines)."""
    words = text.split()
    if not words:
        return []
    if max_words <= 0 or len(words) <= max_words:
        return [" ".join(words)]
    return [" ".join(words[i : i + max_words]) for i in range(0, len(words), max_words)]


def probe_audio_duration_ms(ffprobe_bin: str, audio_path: Path) -> int | None:
    """Return audio duration in milliseconds via ffprobe, or None on failure."""
    if not audio_path.is_file():
        return None
    cmd = [
        ffprobe_bin,
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "json",
        str(audio_path),
    ]
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if proc.returncode != 0:
        return None
    data = json.loads(proc.stdout)
    dur = (data.get("format") or {}).get("duration")
    return max(1, int(round(float(dur) * 1000))) if dur is not None else None


def resolve_scene_durations_ms(
    scenes: list[dict[str, Any]],
    top_audio_dur_sec: float | None,
    base_dir: Path,
) -> list[int]:
    """Resolve per-scene durations: ffprobe(scene.audio) -> duration_sec -> char-weighted fallback."""
    ffprobe_bin: str | None = None
    resolved: list[int | None] = []

    for scene in scenes:
        scene_audio = (scene.get("audio") or {}).get("path")
        dur_ms: int | None = None
        if scene_audio:
            if ffprobe_bin is None:
                try:
                    ffprobe_bin = resolve_binary("ffprobe")
                except FileNotFoundError:
                    ffprobe_bin = ""
            if ffprobe_bin:
                audio_p = Path(scene_audio)
                if not audio_p.is_absolute():
                    audio_p = base_dir / audio_p
                dur_ms = probe_audio_duration_ms(ffprobe_bin, audio_p)

        if dur_ms is None and scene.get("duration_sec") is not None:
            val = float(scene["duration_sec"])
            if val > 0:
                dur_ms = max(1, int(round(val * 1000)))

        resolved.append(dur_ms)

    if all(d is not None for d in resolved):
        return [d for d in resolved if d is not None]

    total_ms = int(round((top_audio_dur_sec or max(1.0, len(scenes) * 3.0)) * 1000))
    char_counts = [max(1, len((s.get("narration") or "").strip())) for s in scenes]
    total_chars = sum(char_counts)

    return [
        d if d is not None else max(1, int(round(total_ms * (c / total_chars))))
        for d, c in zip(resolved, char_counts)
    ]


def build_cues_from_script(
    data: dict[str, Any],
    max_words: int,
    base_dir: Path,
) -> list[dict[str, Any]]:
    """Build phrase-level subtitle cues from a script.json manifest."""
    scenes = data.get("scenes") or []
    top_audio_dur = (data.get("audio") or {}).get("duration_sec")
    durations_ms = resolve_scene_durations_ms(scenes, top_audio_dur, base_dir)

    cues: list[dict[str, Any]] = []
    running_ms = 0

    for scene, scene_dur_ms in zip(scenes, durations_ms):
        scene_start_ms = (
            int(round(float(scene["start_sec"]) * 1000))
            if scene.get("start_sec") is not None
            else running_ms
        )
        narration = (scene.get("narration") or "").strip()
        highlights = scene.get("highlight_terms") or []
        chunks = chunk_phrase(narration, max_words)

        if chunks:
            weights = [max(1, len(c)) for c in chunks]
            total_w = sum(weights)
            cursor_ms = scene_start_ms
            for idx, (chunk, w) in enumerate(zip(chunks, weights)):
                if idx == len(chunks) - 1:
                    end_ms = max(cursor_ms + 1, scene_start_ms + scene_dur_ms)
                else:
                    span_ms = max(1, int(round(scene_dur_ms * (w / total_w))))
                    end_ms = cursor_ms + span_ms
                cues.append(
                    {
                        "text": chunk,
                        "start_ms": cursor_ms,
                        "end_ms": end_ms,
                        "highlight_terms": highlights,
                    }
                )
                cursor_ms = end_ms

        running_ms = max(running_ms + scene_dur_ms, scene_start_ms + scene_dur_ms)

    return cues


def build_cues_from_cue_json(raw: Any, max_words: int) -> list[dict[str, Any]]:
    """Normalize word/phrase cue JSON list (or {'cues': [...]}) into internal cue dicts."""
    items = raw["cues"] if isinstance(raw, dict) else raw
    cues: list[dict[str, Any]] = []

    for item in items:
        text = str(item.get("text", "")).strip()
        if not text:
            continue

        if "start_ms" in item:
            start_ms = int(item["start_ms"])
        else:
            start_ms = int(round(float(item["start_sec"]) * 1000))

        if "end_ms" in item:
            end_ms = int(item["end_ms"])
        elif "end_sec" in item:
            end_ms = int(round(float(item["end_sec"]) * 1000))
        elif "duration_sec" in item:
            end_ms = start_ms + max(1, int(round(float(item["duration_sec"]) * 1000)))
        else:
            end_ms = start_ms + 500

        highlights = item.get("highlight_terms") or []
        chunks = chunk_phrase(text, max_words)
        if len(chunks) <= 1:
            cues.append(
                {
                    "text": chunks[0] if chunks else text,
                    "start_ms": start_ms,
                    "end_ms": end_ms,
                    "highlight_terms": highlights,
                }
            )
        else:
            total_dur = max(len(chunks), end_ms - start_ms)
            weights = [max(1, len(c)) for c in chunks]
            total_w = sum(weights)
            cursor_ms = start_ms
            for idx, (chunk, w) in enumerate(zip(chunks, weights)):
                c_end = (
                    max(cursor_ms + 1, start_ms + total_dur)
                    if idx == len(chunks) - 1
                    else cursor_ms + max(1, int(round(total_dur * (w / total_w))))
                )
                cues.append(
                    {
                        "text": chunk,
                        "start_ms": cursor_ms,
                        "end_ms": c_end,
                        "highlight_terms": highlights,
                    }
                )
                cursor_ms = c_end

    return cues


def enforce_monotonic_cues(cues: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Sort cues and enforce start_ms < end_ms and end_ms <= next_start_ms."""
    ordered = sorted(cues, key=lambda c: (c["start_ms"], c["end_ms"]))
    for cue in ordered:
        if cue["end_ms"] <= cue["start_ms"]:
            cue["end_ms"] = cue["start_ms"] + 1

    for idx in range(len(ordered) - 1):
        curr = ordered[idx]
        nxt = ordered[idx + 1]
        if curr["end_ms"] > nxt["start_ms"] - 10:
            if nxt["start_ms"] - 10 >= curr["start_ms"] + 1:
                curr["end_ms"] = nxt["start_ms"] - 10
            else:
                print(
                    f"Warning: cues {idx} and {idx + 1} closer than 12ms "
                    f"(start={curr['start_ms']}ms, next_start={nxt['start_ms']}ms); "
                    "pushing next_start_ms forward.",
                    file=sys.stderr,
                )
                nxt["start_ms"] = curr["start_ms"] + 11
                curr["end_ms"] = curr["start_ms"] + 1
                if nxt["end_ms"] <= nxt["start_ms"]:
                    nxt["end_ms"] = nxt["start_ms"] + 1

    return ordered


def format_ass_cue_text(text: str, highlight_terms: list[dict[str, str]], duration_ms: int) -> str:
    """Wrap highlighted ASS text with safe pop animation."""
    t_ms = min(120, max(10, duration_ms // 4))
    t_ms = min(t_ms, max(1, duration_ms - 1))
    pop_tag = f"{{\\fscx112\\fscy112\\t(0,{t_ms},\\fscx100\\fscy100)}}"
    return pop_tag + apply_highlights(text, highlight_terms)


def build_ass_file(cues: list[dict[str, Any]], font_size: int = 62) -> pysubs2.SSAFile:
    """Create pysubs2 SSAFile configured for Elite Ball Knowledge 9:16 safe zones."""
    subs = pysubs2.SSAFile()
    subs.info["PlayResX"] = "1080"
    subs.info["PlayResY"] = "1920"
    subs.info["WrapStyle"] = "0"
    subs.info["ScaledBorderAndShadow"] = "yes"

    r_p, g_p, b_p = parse_hex_rgb(DEFAULT_TEXT_HEX)
    r_o, g_o, b_o = parse_hex_rgb(OUTLINE_HEX)

    style = pysubs2.SSAStyle(
        fontname="Segoe UI Black",
        fontsize=font_size,
        bold=True,
        primarycolor=pysubs2.Color(r_p, g_p, b_p, 0),
        secondarycolor=pysubs2.Color(r_p, g_p, b_p, 0),
        outlinecolor=pysubs2.Color(r_o, g_o, b_o, 0),
        backcolor=pysubs2.Color(r_o, g_o, b_o, 0),
        outline=5,
        shadow=2,
        alignment=2,
        marginv=380,
        marginl=140,
        marginr=140,
    )
    subs.styles["Default"] = style

    for cue in cues:
        dur_ms = cue["end_ms"] - cue["start_ms"]
        ass_text = format_ass_cue_text(cue["text"], cue.get("highlight_terms") or [], dur_ms)
        cue["ass_text"] = ass_text
        subs.events.append(
            pysubs2.SSAEvent(
                start=cue["start_ms"],
                end=cue["end_ms"],
                style="Default",
                text=ass_text,
            )
        )

    return subs


def burn_subtitles(
    ass_path: Path,
    burn_video: Path,
    burn_out: Path,
    verbose_font_check: bool,
) -> int:
    """Burn ASS subtitles into MP4 using relative ass=<filename> inside ass_path.parent."""
    ass_resolved = ass_path.resolve()
    video_resolved = burn_video.resolve()
    out_resolved = burn_out.resolve()

    if any(ch in BAD_FILTER_CHARS for ch in ass_resolved.name):
        print(
            f"Error: ASS filename {ass_resolved.name!r} contains FFmpeg filter-breaking characters.",
            file=sys.stderr,
        )
        return 2
    if not video_resolved.is_file():
        print(f"Error: Input video not found: {video_resolved}", file=sys.stderr)
        return 2

    ffmpeg_bin = resolve_binary("ffmpeg")
    out_resolved.parent.mkdir(parents=True, exist_ok=True)

    cmd = [ffmpeg_bin, "-y"]
    if verbose_font_check:
        cmd.extend(["-v", "verbose"])
    else:
        cmd.append("-hide_banner")

    cmd.extend(
        [
            "-i",
            str(video_resolved),
            "-vf",
            f"ass={ass_resolved.name}",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "copy",
            str(out_resolved),
        ]
    )

    proc = subprocess.run(
        cmd,
        cwd=str(ass_resolved.parent),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )

    if verbose_font_check:
        font_lines = [line for line in proc.stderr.splitlines() if "fontselect" in line.lower()]
        for line in font_lines:
            print(f"[fontselect] {line}")

    if proc.returncode != 0:
        print(f"Error: FFmpeg burn failed ({proc.returncode}):\n{proc.stderr}", file=sys.stderr)
        return proc.returncode or 1

    print(f"Burned subtitles -> {out_resolved}")
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="Kinetic ASS subtitle generator & safe FFmpeg burn helper."
    )
    parser.add_argument("--input", required=True, help="Path to script.json or cue JSON.")
    parser.add_argument("--out", required=True, help="Output .ass file path.")
    parser.add_argument("--max-words", type=int, default=4, help="Max words per subtitle chunk (default: 4).")
    parser.add_argument("--font-size", type=int, default=62, help="ASS FontSize (default: 62).")
    parser.add_argument("--export-json", help="Optional UTF-8 JSON cue timing export for Remotion.")
    parser.add_argument("--burn-video", help="Optional input MP4 to burn subtitles into.")
    parser.add_argument("--burn-out", help="Output MP4 path when --burn-video is set.")
    parser.add_argument(
        "--verbose-font-check",
        action="store_true",
        help="Run FFmpeg with -v verbose and print fontselect lines.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    args = parse_args(argv)
    in_path = Path(args.input)
    if not in_path.is_file():
        print(f"Error: Input JSON not found: {in_path}", file=sys.stderr)
        return 2

    raw = json.loads(in_path.read_text(encoding="utf-8"))
    if isinstance(raw, dict) and "scenes" in raw:
        cues = build_cues_from_script(raw, args.max_words, in_path.parent)
    else:
        cues = build_cues_from_cue_json(raw, args.max_words)

    cues = enforce_monotonic_cues(cues)
    subs = build_ass_file(cues, font_size=args.font_size)

    ass_path = Path(args.out).resolve()
    ass_path.parent.mkdir(parents=True, exist_ok=True)
    subs.save(str(ass_path), encoding="utf-8")
    print(f"Generated {len(cues)} ASS cues -> {ass_path}")

    if args.export_json:
        export_path = Path(args.export_json)
        export_path.parent.mkdir(parents=True, exist_ok=True)
        payload = [
            {
                "index": idx,
                "start_ms": c["start_ms"],
                "end_ms": c["end_ms"],
                "text": c["text"],
                "ass_text": c.get("ass_text", ""),
                "highlight_terms": c.get("highlight_terms", []),
            }
            for idx, c in enumerate(cues)
        ]
        export_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Exported cue timings -> {export_path}")

    if args.burn_video or args.burn_out:
        if not (args.burn_video and args.burn_out):
            print("Error: --burn-video and --burn-out must be provided together.", file=sys.stderr)
            return 2
        return burn_subtitles(
            ass_path=ass_path,
            burn_video=Path(args.burn_video),
            burn_out=Path(args.burn_out),
            verbose_font_check=args.verbose_font_check,
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
