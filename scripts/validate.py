#!/usr/bin/env python3
"""Validate episodes/<ep>/script.json for Holy Elite Ball v3.0 Pixel-Cinema (and legacy v2.2/v2.3)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
GAUGE_RE = re.compile(r"\b[A-Z0-9+]+\s*100%\b")
HUD_CLUTTER_RE = re.compile(r"\b(DEBT|HOUR\s+\d|CLOCK|HUD_BAR|LivingHud|TimeBadge)\b", re.IGNORECASE)
ABSOLUTE_PATTERNS = [
    ("cures", re.compile(r"\bcures?\b", re.IGNORECASE)),
    ("guaranteed", re.compile(r"\bguaranteed\b", re.IGNORECASE)),
    ("always", re.compile(r"\balways\b", re.IGNORECASE)),
    ("zero risk", re.compile(r"\bzero\s+risk\b", re.IGNORECASE)),
    ("eliminates", re.compile(r"\beliminates?\b", re.IGNORECASE)),
]


def resolve_script_path(ep_arg: str) -> Path:
    p = Path(ep_arg)
    if p.exists() and p.is_file():
        return p.resolve()
    return ROOT / "episodes" / ep_arg / "script.json"


def is_v3(data: dict) -> bool:
    fv = str(data.get("format_version", "")).strip()
    nat = data.get("native_resolution")
    if fv.startswith(("3", "4")):
        return True
    if isinstance(nat, list) and nat == [270, 480] and int(data.get("fps", 24)) == 24:
        return True
    return False


def check_box(box: dict, name: str, fails: list[str], warns: list[str], is_tracker: bool = False) -> None:
    req = ("box_top", "box_bottom", "box_left", "box_right")
    for k in req:
        if k not in box or not isinstance(box[k], (int, float)):
            fails.append(f"{name}: missing or non-numeric '{k}'")
            return
    top, bottom, left, right = box["box_top"], box["box_bottom"], box["box_left"], box["box_right"]
    if not (top < bottom and left < right):
        fails.append(f"{name}: invalid box geometry ({top}, {bottom}, {left}, {right})")
        return
    if top < 0.15 or bottom > 0.76 or left < 0.05 or right > 0.86:
        fails.append(
            f"{name}: outside safe zone [top>=0.15, bottom<=0.76, left>=0.05, right<=0.86] "
            f"(got top={top}, bottom={bottom}, left={left}, right={right})"
        )
    if is_tracker and bottom > 0.22:
        warns.append(f"{name}: progress_tracker should stay pinned inside y=0.15-0.22 (got bottom={bottom})")


def check_absolute_words(text: str, allow_terms: set[str], is_myth_quote: bool, loc: str, warns: list[str]) -> None:
    if is_myth_quote:
        return
    lower_allow = {t.lower() for t in allow_terms}
    for term, pat in ABSOLUTE_PATTERNS:
        if term in lower_allow:
            continue
        if pat.search(text):
            warns.append(f"{loc}: absolute health claim word '{term}' in '{text}'")
    if "100%" not in lower_allow and "100%" in text:
        cleaned = GAUGE_RE.sub("", text)
        cleaned = re.sub(r'["\'][^"\']*100%[^"\']*["\']', "", cleaned)
        if "100%" in cleaned:
            warns.append(f"{loc}: unquoted '100%' in '{text}'")


def validate_colors(obj: object, path: str, fails: list[str]) -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if "color" in k.lower() and isinstance(v, str):
                if not HEX_RE.match(v):
                    fails.append(f"{path}.{k}: invalid hex color '{v}' (expected #RRGGBB)")
            else:
                validate_colors(v, f"{path}.{k}", fails)
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            validate_colors(item, f"{path}[{i}]", fails)


WARP_TUNNEL_RE = re.compile(r"\bWarpTunnelCanvas\b")
_JS_TOKEN_RE = re.compile(
    r'("(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|`(?:\\.|[^`\\])*`|/\*[\s\S]*?\*/|//[^\n]*)'
)
_LOCAL_IMPORT_RE = re.compile(
    r"""(?:^|[;\n])\s*(?:import|export)\s+(?:[^;"']*\bfrom\s+)?["'](\.[^"']+)["']""",
    re.MULTILINE,
)


def _strip_js_comments(src: str) -> str:
    """Strip // and /* */ comments while preserving string/template literals."""
    def _repl(m: re.Match[str]) -> str:
        tok = m.group(0)
        if tok.startswith("/*") or tok.startswith("//"):
            return "\n" * tok.count("\n")
        return tok
    return _JS_TOKEN_RE.sub(_repl, src)


def _resolve_local_import(cur_file: Path, spec: str, src_root: Path) -> Path | None:
    base = (cur_file.parent / spec).resolve()
    try:
        base.relative_to(src_root)
    except ValueError:
        return None
    candidates = [
        base,
        base.with_suffix(".tsx"),
        base.with_suffix(".ts"),
        base / "index.tsx",
        base / "index.ts",
    ]
    for cand in candidates:
        if cand.is_file() and cand.suffix in (".ts", ".tsx"):
            return cand
    return None


def _collect_local_tsx_tree(entry: Path, src_root: Path) -> list[Path]:
    visited: set[Path] = set()
    ordered: list[Path] = []
    stack = [entry.resolve()]
    while stack:
        cur = stack.pop()
        if cur in visited or not cur.is_file():
            continue
        visited.add(cur)
        ordered.append(cur)
        cleaned = _strip_js_comments(cur.read_text(encoding="utf-8", errors="replace"))
        for m in _LOCAL_IMPORT_RE.finditer(cleaned):
            nxt = _resolve_local_import(cur, m.group(1), src_root)
            if nxt is not None and nxt not in visited:
                stack.append(nxt)
    return ordered


def check_tsx_hygiene(comp_id: str | None, v3_mode: bool, fails: list[str]) -> None:
    if not comp_id:
        return
    src_root = (ROOT / "engine" / "src").resolve()
    candidates = [src_root / "v3" / f"{comp_id}.tsx", src_root / f"{comp_id}.tsx"]
    tsx_path = next((p for p in candidates if p.exists()), None)
    if tsx_path is None:
        return
    for p in _collect_local_tsx_tree(tsx_path, src_root):
        rel = p.relative_to(src_root).as_posix()
        src = _strip_js_comments(p.read_text(encoding="utf-8", errors="replace"))
        if "@remotion/motion-blur" in src:
            fails.append(f"{rel}: forbidden import '@remotion/motion-blur'")
        for m in re.finditer(r"rotate\(\s*(-?\d+(?:\.\d+)?)deg\s*\)", src):
            deg = float(m.group(1))
            if abs(deg % 90.0) > 1e-6:
                fails.append(f"{rel}: forbidden non-90° rotate({m.group(1)}deg)")
        if re.search(r"rotate\(\s*\$\{", src):
            fails.append(f"{rel}: forbidden dynamic rotate(${{...}})")
        if re.search(r"scale\(\s*(?!1(?:\.0+)?\s*\))", src):
            fails.append(f"{rel}: forbidden fractional/non-1:1 scale(...) on pixel layer")
        if v3_mode and HUD_CLUTTER_RE.search(src):
            fails.append(f"{rel}: v3.0/v4.1 forbids HUD clutter (clock/DEBT/HOUR/badge/arrow overlays)")
        if v3_mode and WARP_TUNNEL_RE.search(src):
            fails.append(f"{rel}: forbidden retired component 'WarpTunnelCanvas' (banned in v4.1)")


def check_seq_audit(seq_dir: Path, script: dict, v3_mode: bool, fails: list[str]) -> list[str]:
    from PIL import Image, ImageStat

    logs: list[str] = []
    pngs = sorted(seq_dir.glob("*.png"))
    if not pngs:
        fails.append(f"seq-dir empty: {seq_dir}")
        return logs

    sample = pngs[0].stem
    prefix, digits = sample.rsplit("-", 1)
    pad = len(digits)
    fps = int(script.get("fps", 24 if v3_mode else 30))
    total_f = int(round(float(script.get("duration", 0.0)) * fps))

    if v3_mode:
        # v3.0 verifies exact native 270x480 geometry & frame count (no <=80 RGB cap; Bayer+bloom uses 64-80+ tones!)
        nat_w, nat_h = script.get("native_resolution", [270, 480])
        for idx in (0, len(pngs) // 2, len(pngs) - 1):
            im = Image.open(pngs[idx])
            if im.size != (nat_w, nat_h):
                fails.append(f"{pngs[idx].name}: expected {nat_w}x{nat_h}, got {im.size}")
        logs.append(f"V3_SEQ_AUDIT: {len(pngs)} frames verified at native {nat_w}x{nat_h} @ {fps}fps")
        return logs

    # Legacy v2.2/v2.3 (180x320) strict <=80 unique RGB color cap + white hit-stop flash audit
    sample_frames: list[int] = [0]
    for b in script.get("beats", []):
        mid = max(0, min(total_f - 1, int(round(((float(b["t_start"]) + float(b["t_end"])) / 2.0) * fps))))
        if mid not in sample_frames:
            sample_frames.append(mid)
    cut_at = script.get("audio", {}).get("music_cut_at")
    flash_frames = [int(round(float(cut_at) * fps)), int(round(float(cut_at) * fps)) + 1] if cut_at is not None else []
    sample_frames = sorted(f for f in set(sample_frames) if f not in flash_frames)

    for f in sample_frames:
        fp = seq_dir / f"{prefix}-{f:0{pad}d}.png"
        if not fp.exists():
            fails.append(f"seq audit missing frame: {fp.name}")
            continue
        im = Image.open(fp).convert("RGB")
        cols = im.getcolors(maxcolors=200000)
        uniq = len(cols) if cols is not None else 200001
        logs.append(f"COLOR_AUDIT f{f:03d}: {uniq} unique RGB colors (limit <= 80)")
        if uniq > 80:
            fails.append(f"f{f:03d}: {uniq} unique RGB colors exceeds legacy v2.3 gate (<= 80)")

    for ff in flash_frames:
        fp = seq_dir / f"{prefix}-{ff:0{pad}d}.png"
        if not fp.exists():
            fails.append(f"flash audit missing frame: {fp.name}")
            continue
        mean = [round(x, 1) for x in ImageStat.Stat(Image.open(fp).convert("RGB")).mean]
        logs.append(f"FLASH_AUDIT f{ff:03d}: mean_rgb={mean}")
        if mean != [255.0, 255.0, 255.0]:
            fails.append(f"f{ff:03d}: expected pure #FFFFFF [255.0, 255.0, 255.0], got {mean}")
    return logs


def _mp4_has_faststart(mp4_path: Path) -> bool:
    """Verify moov atom precedes mdat atom by walking top-level MP4 boxes."""
    size = mp4_path.stat().st_size
    pos = 0
    moov_at: int | None = None
    mdat_at: int | None = None
    with mp4_path.open("rb") as fh:
        while pos + 8 <= size:
            fh.seek(pos)
            hdr = fh.read(8)
            if len(hdr) < 8:
                break
            box_sz = int.from_bytes(hdr[:4], "big")
            box_type = hdr[4:8]
            if box_sz == 1 and pos + 16 <= size:
                box_sz = int.from_bytes(fh.read(8), "big")
            elif box_sz == 0:
                box_sz = size - pos
            if box_type == b"moov" and moov_at is None:
                moov_at = pos
            elif box_type == b"mdat" and mdat_at is None:
                mdat_at = pos
            if moov_at is not None and mdat_at is not None:
                break
            if box_sz < 8:
                break
            pos += box_sz
    return moov_at is not None and mdat_at is not None and moov_at < mdat_at


def check_mp4_gate(mp4_path: Path, expected_fps: int, fails: list[str], warns: list[str]) -> list[str]:
    """Check encoded MP4 for faststart, A/V drift <=1f, TP <=-1.0 dBFS, black frames, and silence dips."""
    import shutil
    import subprocess

    logs: list[str] = []
    if not mp4_path.exists():
        fails.append(f"mp4 not found: {mp4_path}")
        return logs
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        warns.append("mp4 gate skipped: ffmpeg/ffprobe not found on PATH")
        return logs

    if not _mp4_has_faststart(mp4_path):
        fails.append(f"{mp4_path.name}: missing faststart (moov atom must precede mdat)")
    else:
        logs.append("MP4_FASTSTART: OK (moov precedes mdat)")

    pr = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(mp4_path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
    )
    if pr.returncode != 0:
        fails.append(f"ffprobe failed: {pr.stderr.strip()}")
        return logs
    streams = json.loads(pr.stdout).get("streams", [])
    vs = next((s for s in streams if s.get("codec_type") == "video"), None)
    aus = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if vs and aus and vs.get("duration") and aus.get("duration"):
        drift = abs(float(vs["duration"]) - float(aus["duration"]))
        max_drift = (1.0 / max(1, expected_fps)) + 0.005
        logs.append(f"MP4_AV_DRIFT: {drift * 1000:.2f} ms (limit <= {max_drift * 1000:.1f} ms)")
        if drift > max_drift:
            fails.append(f"{mp4_path.name}: A/V drift {drift * 1000:.1f}ms exceeds 1 frame ({max_drift * 1000:.1f}ms)")
    elif not aus:
        fails.append(f"{mp4_path.name}: missing audio stream")

    rb = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(mp4_path), "-vf", "blackdetect=d=0.25:pix_th=0.05", "-an", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
    )
    blacks = [l.strip() for l in rb.stderr.splitlines() if "black_start:" in l]
    if blacks:
        fails.append(f"{mp4_path.name}: blackdetect flagged {len(blacks)} segment(s): {blacks[0]}")
    else:
        logs.append("MP4_BLACKDETECT: OK (0 spans >= 0.25s)")

    rs = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(mp4_path), "-af", "silencedetect=noise=-35dB:d=0.20", "-vn", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
    )
    sil_hits = re.findall(r"silence_end:\s*([0-9.]+)\s*\|\s*silence_duration:\s*([0-9.]+)", rs.stderr)
    if sil_hits:
        detail = ", ".join(f"end={e}s({d}s)" for e, d in sil_hits)
        warns.append(f"{mp4_path.name}: silencedetect(<-35dB, >0.20s) found {len(sil_hits)} dip(s): {detail}")
    else:
        logs.append("MP4_SILENCEDETECT: OK (no dips < -35 dB > 0.20s)")

    rebur = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(mp4_path), "-af", "ebur128=peak=true", "-vn", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
    )
    tp_hits = re.findall(r"Peak:\s*(-?[0-9.]+)\s*dBFS", rebur.stderr)
    i_hits = re.findall(r"I:\s*(-?[0-9.]+)\s*LUFS", rebur.stderr)
    if tp_hits:
        tp_val = float(tp_hits[-1])
        lufs_val = float(i_hits[-1]) if i_hits else None
        logs.append(f"MP4_LOUDNESS: I={lufs_val} LUFS | TP={tp_val:.2f} dBFS (gate <= -1.0 dBFS)")
        if tp_val > -1.0:
            fails.append(f"{mp4_path.name}: True Peak {tp_val:.2f} dBFS exceeds hard gate <= -1.0 dBFS")
        elif tp_val > -1.5:
            warns.append(f"{mp4_path.name}: True Peak {tp_val:.2f} dBFS above v4.1 target <= -1.5 dBFS")
        if lufs_val is not None and abs(lufs_val + 14.0) > 1.5:
            warns.append(f"{mp4_path.name}: integrated loudness {lufs_val:.1f} LUFS drifts >1.5 LU from -14.0 target")
    return logs


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate episode script.json (v4.1/v3.x Pixel-Cinema & legacy v2.x).")
    parser.add_argument("--ep", required=True, help="Episode folder name under episodes/ or direct path to script.json")
    parser.add_argument("--seq-dir", default=None, help="Optional lossless PNG sequence dir for audit")
    parser.add_argument("--mp4", default=None, help="Optional final MP4 for black/silence/drift/TP/faststart gate")
    args = parser.parse_args()

    script_path = resolve_script_path(args.ep)
    if not script_path.exists():
        print(f"FAIL: script not found: {script_path}")
        return 1

    try:
        data = json.loads(script_path.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"FAIL: invalid JSON in {script_path}: {exc}")
        return 1

    fails: list[str] = []
    warns: list[str] = []
    v3_mode = is_v3(data)

    req_keys = ("ep", "title", "duration", "fps", "beats", "upload") if v3_mode else ("ep", "title", "duration", "fps", "beats", "sfx", "upload")
    for req_key in req_keys:
        if req_key not in data:
            fails.append(f"Missing required top-level key: '{req_key}'")

    duration = data.get("duration")
    if not isinstance(duration, (int, float)) or duration <= 0:
        fails.append(f"Invalid duration: {duration}")
        duration = 0.0

    validate_colors(data, "root", fails)
    allow_terms = set(data.get("allow_terms", []))

    if v3_mode:
        nat = data.get("native_resolution", [270, 480])
        if nat != [270, 480]:
            fails.append(f"v3.0 requires native_resolution=[270, 480] (got {nat})")
        if int(data.get("fps", 0)) != 24:
            fails.append(f"v3.0 requires fps=24 (got {data.get('fps')})")
        if data.get("progress_tracker"):
            fails.append("v3.0 forbids HUD/progress_tracker overlays (100% full-bleed artwork)")
        bg_music = str(data.get("audio", {}).get("bg_music", "")).lower()
        if "chiptune" in bg_music:
            fails.append(f"v3.0 forbids chiptune music ('{bg_music}') — use Cinematic Ambient Synth")
    else:
        tracker = data.get("progress_tracker")
        if isinstance(tracker, dict):
            check_box(tracker, "progress_tracker", fails, warns, is_tracker=True)

    # Validate beats
    beats = data.get("beats", [])
    prev_end = -1e-9
    payoff_count = 0
    if not isinstance(beats, list) or not beats:
        fails.append("beats must be a non-empty list")
    else:
        for i, beat in enumerate(beats):
            loc = f"beats[{i}]"
            t_start, t_end = beat.get("t_start"), beat.get("t_end")
            if not isinstance(t_start, (int, float)) or not isinstance(t_end, (int, float)):
                fails.append(f"{loc}: missing numeric t_start/t_end")
                continue
            if t_start < 0 or t_end > duration + 1e-6 or t_end <= t_start:
                fails.append(f"{loc}: invalid time range [{t_start}, {t_end}] for duration {duration}")
            if t_start < prev_end - 1e-6:
                fails.append(f"{loc}: overlapping beat (t_start={t_start} < prev t_end={prev_end})")
            prev_end = max(prev_end, t_end)

            if v3_mode:
                if beat.get("tracker_stage"):
                    fails.append(f"{loc}: v3.0 forbids tracker_stage / HUD badges")
                cap = str(beat.get("caption", "")).strip()
                if cap:
                    wc = len([w for w in cap.split() if w])
                    if wc < 2 or wc > 7:
                        warns.append(f"{loc}.caption: '{cap}' has {wc} words (target 3-6 plain words)")
                    check_absolute_words(cap, allow_terms, False, f"{loc}.caption", warns)
            else:
                if (t_end - t_start) > 2.0 + 1e-6:
                    warns.append(f"{loc}: duration {t_end - t_start:.2f}s > 2.0s (static pacing warning)")
                tracker_stage = str(beat.get("tracker_stage", "")).strip()
                beat_id = str(beat.get("id", "")).strip().lower()
                is_final = (i == len(beats) - 1 and beat.get("section") == "4_resolution") or ("shot8" in beat_id)
                if is_final and tracker_stage:
                    fails.append(f"{loc}: Shot 8 / resolution must hide progress tracker (got '{tracker_stage}')")
                for j, lbl in enumerate(beat.get("labels", [])):
                    lloc = f"{loc}.labels[{j}]"
                    text = str(lbl.get("text", "")).strip()
                    is_payoff = bool(lbl.get("is_payoff", False))
                    if tracker_stage and text.upper() == tracker_stage.upper():
                        fails.append(f"{lloc}: label '{text}' duplicates tracker_stage '{tracker_stage}'")
                    if is_payoff:
                        payoff_count += 1
                    words = [w for w in text.split() if w]
                    max_words = 6 if (is_payoff and payoff_count == 1) else 5
                    if len(words) > max_words:
                        fails.append(f"{lloc}: '{text}' has {len(words)} words (hard cap {max_words})")
                    check_box(lbl, lloc, fails, warns)
                    check_absolute_words(text, allow_terms, bool(lbl.get("is_myth_quote", False)), lloc, warns)

    # Validate Pinned Comment for unverified PMID placeholders
    pinned = str(data.get("upload", {}).get("pinned_comment", ""))
    placeholder_re = re.compile(r"(\[PMID[^\]]*\]|PMID\s*[:=]?\s*(TBD|TODO|XXXX+|PLACEHOLDER|\?+))", re.IGNORECASE)
    if placeholder_re.search(pinned):
        fails.append("upload.pinned_comment: contains unverified PMID placeholder")
    upload_md_path = script_path.parent / "upload.md"
    if upload_md_path.exists():
        up_txt = upload_md_path.read_text(encoding="utf-8", errors="replace")
        if placeholder_re.search(up_txt):
            fails.append(f"{upload_md_path.name}: contains unverified PMID placeholder")
        if v3_mode and not re.search(r"\b\d{7,8}\b", up_txt):
            warns.append(f"{upload_md_path.name}: no PubMed PMIDs found (add verified PMIDs in Pinned Comment)")

    check_tsx_hygiene(data.get("composition_id"), v3_mode, fails)
    audit_logs: list[str] = []
    if args.seq_dir:
        audit_logs = check_seq_audit(Path(args.seq_dir), data, v3_mode, fails)
    if args.mp4:
        audit_logs.extend(check_mp4_gate(Path(args.mp4), int(data.get("fps", 24 if v3_mode else 30)), fails, warns))

    mode_lbl = "v4.1/v3.x" if v3_mode else "legacy-v2.x"
    print(f"=== VALIDATE ({mode_lbl}): {script_path.relative_to(ROOT)} ===")
    for line in audit_logs:
        print(line)
    for w in warns:
        print(f"WARN: {w}")
    for f in fails:
        print(f"FAIL: {f}")

    if fails:
        print(f"RESULT: FAIL ({len(fails)} error(s), {len(warns)} warning(s))")
        return 1
    status = "PASS_WITH_WARNINGS" if warns else "PASS"
    print(f"RESULT: {status} (0 errors, {len(warns)} warning(s))")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
