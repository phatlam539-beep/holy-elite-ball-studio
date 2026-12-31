#!/usr/bin/env python3
"""Validate episodes/<ep>/script.json for Holy Elite Ball v4.3 Sharp Anime (and legacy v2.x/v3.x/v4.1/v4.2).

ALL v4.3 checks are gated strictly to `ep07+` / `format_version >= "4.3"` so ep04/ep05/ep06 pass unchanged.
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
HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
GAUGE_RE = re.compile(r"\b[A-Z0-9+]+\s*100%\b")
HUD_CLUTTER_RE = re.compile(r"\b(DEBT|HOUR\s+\d|CLOCK|HUD_BAR|LivingHud|TimeBadge)\b", re.IGNORECASE)
BARE_UNITLESS_RE = re.compile(r"\(\s*\d+(?:\.\d+)?\s*\)")
WAVY_WIPE_RE = re.compile(r"\b(stepped_pixel_wave_4px_bands|whipRibbon)\b")
VALID_CAPTION_STYLES = {"cleanOutline", "ribbonSlant", "mangaBox", "spikyShout", "stampBar"}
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


def check_tsx_hygiene(comp_id: str | None, v3_mode: bool, v43_mode: bool, fails: list[str]) -> None:
    if not comp_id:
        return
    src_root = (ROOT / "engine" / "src").resolve()
    candidates = [src_root / "v3" / f"{comp_id}.tsx", src_root / f"{comp_id}.tsx"]
    tsx_path = next((p for p in candidates if p.exists()), None)
    if tsx_path is None:
        return
    entry_resolved = tsx_path.resolve()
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
            fails.append(f"{rel}: v3.0/v4.x forbids HUD clutter (clock/DEBT/HOUR/badge/arrow overlays)")
        if v3_mode and WARP_TUNNEL_RE.search(src):
            fails.append(f"{rel}: forbidden retired component 'WarpTunnelCanvas' (banned in v4.1+)")
        # v4.3-only checks on entry composition (so legacy shared alias in AnimeTransitionWipe stays safe for Ep 06)
        if v43_mode and p.resolve() == entry_resolved:
            if WAVY_WIPE_RE.search(src):
                fails.append(f"{rel}: v4.3 bans wavy/deprecated wipe ('whipRibbon' / 'stepped_pixel_wave_4px_bands') — use mangaDiagonalSlash, speedLineSweep, panelTear, shutterFlash, or petalBurst")
            if BARE_UNITLESS_RE.search(src):
                fails.append(f"{rel}: v4.3 forbids bare unitless parenthetical numbers like (305)/(99) — add units (e.g. '305 MASS', '99 g/mol')")


def _detect_trailing_freeze_frames(images: list, threshold_mae: float = 0.65) -> int:
    """Count consecutive nearly-identical trailing frames at end of a shot/sequence."""
    import numpy as np
    if len(images) < 2:
        return 0
    arrs = [np.asarray(im.convert("RGB"), dtype=np.float32) for im in images]
    tail = 0
    for i in range(len(arrs) - 1, 0, -1):
        mae = float(np.mean(np.abs(arrs[i] - arrs[i - 1])))
        if mae <= threshold_mae:
            tail += 1
        else:
            break
    return tail


def check_seq_audit(seq_dir: Path, script: dict, v3_mode: bool, v43_mode: bool, fails: list[str], warns: list[str]) -> list[str]:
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
        nat_w, nat_h = script.get("native_resolution", [270, 480])
        for idx in (0, len(pngs) // 2, len(pngs) - 1):
            im = Image.open(pngs[idx])
            if im.size != (nat_w, nat_h):
                fails.append(f"{pngs[idx].name}: expected {nat_w}x{nat_h}, got {im.size}")
        logs.append(f"V3_SEQ_AUDIT: {len(pngs)} frames verified at native {nat_w}x{nat_h} @ {fps}fps")

        # v4.3 trailing freeze-tail check (> 0.35s) per non-loop beat
        if v43_mode:
            max_tail_f = int(round(0.35 * fps))
            for b in script.get("beats", []):
                bid = str(b.get("id", ""))
                if b.get("shock_hold") or "loop" in bid.lower():
                    continue
                f0 = max(0, int(round(float(b.get("t_start", 0.0)) * fps)))
                f1 = min(len(pngs), int(round(float(b.get("t_end", 0.0)) * fps)))
                if f1 - f0 <= max_tail_f + 2:
                    continue
                tail_slice = pngs[max(f0, f1 - max_tail_f - 6) : f1]
                imgs = [Image.open(p) for p in tail_slice]
                tail_f = _detect_trailing_freeze_frames(imgs)
                for im in imgs:
                    im.close()
                if tail_f > max_tail_f:
                    fails.append(f"FREEZE_TAIL {bid}: {tail_f} static frames ({tail_f / fps:.2f}s > 0.35s) at end of beat")
                elif tail_f >= max_tail_f - 1:
                    warns.append(f"FREEZE_TAIL {bid}: {tail_f} nearly static frames ({tail_f / fps:.2f}s near 0.35s cap)")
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


def _parse_ep_num(ep_slug: str) -> int | None:
    m = re.match(r"^ep0*(\d+)\b", str(ep_slug).strip(), re.IGNORECASE)
    return int(m.group(1)) if m else None


def _parse_ver_tuple(fv: str) -> tuple[int, int] | None:
    m = re.match(r"^\s*v?(\d+)(?:\.(\d+))?", str(fv).strip(), re.IGNORECASE)
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2) or 0))


def check_cover_dims(script_path: Path, ep_slug: str, explicit_cover: str | None, fails: list[str]) -> list[str]:
    from PIL import Image

    logs: list[str] = []
    candidates: list[Path] = []
    if explicit_cover:
        candidates.append(Path(explicit_cover))
    ep_dir = script_path.parent
    for pat in ("cover.png", f"cover_{ep_slug}.png"):
        p = ep_dir / pat
        if p.exists():
            candidates.append(p)
    for p in sorted(ep_dir.glob("cover_*.png")):
        if p not in candidates:
            candidates.append(p)
    renders_dir = ROOT / "renders"
    if renders_dir.is_dir():
        for p in sorted(renders_dir.glob(f"cover_{ep_slug}*.png")):
            if "brand" not in p.parts and p not in candidates:
                candidates.append(p)

    for cp in candidates:
        if not cp.exists():
            fails.append(f"cover not found: {cp}")
            continue
        with Image.open(cp) as im:
            w, h = im.size
        if (w, h) != (1080, 1350):
            fails.append(f"cover {cp.name}: expected exact 1080x1350 (4:5), got {w}x{h}")
        else:
            logs.append(f"COVER_DIMS: {cp.name} OK (1080x1350)")
    return logs


def check_mp4_gate(mp4_path: Path, expected_fps: int, v43_mode: bool, fails: list[str], warns: list[str]) -> list[str]:
    import shutil
    import subprocess
    import tempfile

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

    if v43_mode:
        rf = subprocess.run(
            ["ffmpeg", "-hide_banner", "-nostats", "-i", str(mp4_path), "-vf", "freezedetect=n=-52dB:d=0.35", "-an", "-f", "null", "-"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
        )
        frz = [l.strip() for l in rf.stderr.splitlines() if "freeze_start:" in l]
        if frz:
            fails.append(f"{mp4_path.name}: v4.3 freezedetect (>0.35s) flagged {len(frz)} span(s): {frz[0]}")
        else:
            logs.append("MP4_FREEZEDETECT_V43: OK (0 spans > 0.35s)")

    rs = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(mp4_path), "-af", "silencedetect=noise=-35dB:d=0.25", "-vn", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
    )
    sil_hits = re.findall(r"silence_end:\s*([0-9.]+)\s*\|\s*silence_duration:\s*([0-9.]+)", rs.stderr)
    if sil_hits:
        detail = ", ".join(f"end={e}s({d}s)" for e, d in sil_hits)
        fails.append(f"{mp4_path.name}: silencedetect(<-35dB, >0.25s) FAIL — {len(sil_hits)} dip(s): {detail}")
    else:
        logs.append("MP4_SILENCEDETECT: PASS (0 dips < -35 dB > 0.25s)")

    rebur = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(mp4_path), "-af", "ebur128=peak=true", "-vn", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
    )
    tp_hits = re.findall(r"Peak:\s*(-?[0-9.]+)\s*dBFS", rebur.stderr)
    i_hits = re.findall(r"I:\s*(-?[0-9.]+)\s*LUFS", rebur.stderr)
    if tp_hits:
        tp_val = float(tp_hits[-1])
        lufs_val = float(i_hits[-1]) if i_hits else None
        tp_ok = tp_val <= -1.5
        lufs_ok = lufs_val is not None and abs(lufs_val + 14.0) <= 1.0
        logs.append(
            f"MP4_LOUDNESS: I={lufs_val} LUFS ({'PASS' if lufs_ok else 'FAIL'}, target -14.0±1.0) | "
            f"TP={tp_val:.2f} dBFS ({'PASS' if tp_ok else 'FAIL'}, gate <= -1.5 dBFS)"
        )
        if not tp_ok:
            fails.append(f"{mp4_path.name}: True Peak {tp_val:.2f} dBFS exceeds strict gate <= -1.5 dBFS")
        if lufs_val is not None and not lufs_ok:
            fails.append(f"{mp4_path.name}: integrated loudness {lufs_val:.1f} LUFS outside -14.0±1.0 LUFS")

    try:
        import numpy as np
        import soundfile as sf
        from scipy.signal import butter, sosfilt

        with tempfile.TemporaryDirectory() as td:
            wav = Path(td) / "a.wav"
            subprocess.run(
                ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(mp4_path), "-vn", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(wav)],
                check=True,
            )
            data, sr = sf.read(str(wav), always_2d=True)
            mono = np.mean(data, axis=1)
            sos = butter(4, [200.0 / (sr * 0.5), 2500.0 / (sr * 0.5)], btype="band", output="sos")
            mid = sosfilt(sos, mono)
            rms = float(np.sqrt(np.mean(mid ** 2)))
            mid_db = 20.0 * float(np.log10(max(rms, 1e-12)))
            mid_ok = -23.5 <= mid_db <= -19.5
            logs.append(f"MP4_MIDBAND_200_2500HZ: {mid_db:.2f} dBFS ({'PASS' if mid_ok else 'FAIL'}, target -23.5..-19.5 dBFS)")
            if not mid_ok:
                fails.append(f"{mp4_path.name}: 200-2500 Hz mid-band RMS {mid_db:.2f} dBFS outside -23.5..-19.5 dBFS")
    except ImportError:
        warns.append("mid-band RMS check skipped: numpy/scipy/soundfile not installed")
    return logs


def _extract_pinned_comment_md(up_txt: str) -> str:
    m = re.search(r"##\s*\d*\.?\s*Pinned Comment[^\n]*\n(.*?)(?=\n##\s|\Z)", up_txt, re.IGNORECASE | re.DOTALL)
    return m.group(1).strip() if m else ""


def check_v43_rules(data: dict, up_txt: str, ep_slug: str, beats: list, fails: list[str], warns: list[str]) -> None:
    """Strictly gated v4.3 post-mortem rules (ep07+ / format_version >= '4.3' ONLY)."""
    if not data.get("prop_lock"):
        fails.append(f"{ep_slug}: v4.3 requires 'prop_lock' dict locking hero prop shape/hex colors before Veo spend")

    # IG Pinned Comment <= 1,800 chars (avoid IG's ~2,200-char rejection)
    pinned_json = str(data.get("upload", {}).get("pinned_comment", "")).strip()
    if len(pinned_json) > 1800:
        fails.append(f"{ep_slug}: upload.pinned_comment is {len(pinned_json)} chars (v4.3 IG cap <= 1,800 chars; split core + PMID reply)")
    if up_txt:
        pinned_md = _extract_pinned_comment_md(up_txt)
        if len(pinned_md) > 1800:
            fails.append(f"{ep_slug}: upload.md Pinned Comment section is {len(pinned_md)} chars (v4.3 IG cap <= 1,800 chars)")

    # Bare unitless parenthetical numbers in scale_anchor / captions / callouts
    scale_anchor = str(data.get("scale_anchor", ""))
    if BARE_UNITLESS_RE.search(scale_anchor):
        fails.append(f"{ep_slug}: scale_anchor contains bare unitless number '{scale_anchor}' — include units (e.g. '99 g/mol', '305 MASS')")

    caption_styles: set[str] = set()
    for i, b in enumerate(beats):
        loc = f"beats[{i}]"
        dur_b = float(b.get("t_end", 0.0)) - float(b.get("t_start", 0.0))
        if dur_b > 3.2 + 1e-6 and not b.get("shock_hold"):
            fails.append(f"{loc}: single-angle shot duration {dur_b:.2f}s > 3.2s (set shock_hold:true only for animated jitter/emote holds)")

        wipe = str(b.get("wipe", b.get("wipe_in", ""))).strip()
        if wipe and WAVY_WIPE_RE.search(wipe):
            fails.append(f"{loc}: banned wavy wipe '{wipe}' — use mangaDiagonalSlash, speedLineSweep, panelTear, shutterFlash, or petalBurst")

        cstyle = str(b.get("caption_style", "")).strip()
        if cstyle:
            if cstyle not in VALID_CAPTION_STYLES:
                fails.append(f"{loc}: unknown caption_style '{cstyle}' (valid: {sorted(VALID_CAPTION_STYLES)})")
            else:
                caption_styles.add(cstyle)

        cap = str(b.get("caption", ""))
        if BARE_UNITLESS_RE.search(cap):
            fails.append(f"{loc}.caption: bare unitless number in '{cap}' — add unit/meaning word")

        # Side-profile anatomy check
        has_anat = bool(b.get("has_anatomy")) or str(b.get("backdrop", "")).strip() == "bioCutaway"
        if has_anat and str(b.get("anatomy_view", "")).strip() != "side_profile":
            fails.append(f"{loc}: v4.3 bioCutaway/anatomy beat must set anatomy_view='side_profile' (ban ambiguous frontal diagrams)")

        # Safe overlay & edge-clipping checks on callouts / manga_sfx / overlays
        for key in ("callouts", "manga_sfx", "overlays"):
            for j, ov in enumerate(b.get(key, [])):
                if not isinstance(ov, dict):
                    continue
                oloc = f"{loc}.{key}[{j}]"
                lbl = str(ov.get("label", ov.get("text", "")))
                if BARE_UNITLESS_RE.search(lbl):
                    fails.append(f"{oloc}: bare unitless number in '{lbl}' — add unit/meaning word")
                if "x" in ov and "y" in ov:
                    ox, oy = float(ov["x"]), float(ov["y"])
                    if ox < 18 or ox > 224 or oy < 65 or oy > 365:
                        fails.append(f"{oloc}: coords ({ox}, {oy}) outside v4.3 safe bounds [x:18..224, y:65..365]")

        # Validate face_bbox geometry if provided
        fb = b.get("face_bbox")
        if fb is not None:
            if not (isinstance(fb, list) and len(fb) == 4 and all(isinstance(v, (int, float)) for v in fb) and fb[0] < fb[2] and fb[1] < fb[3]):
                fails.append(f"{loc}.face_bbox: expected [x0, y0, x1, y1] with x0<x1 and y0<y1 (got {fb})")

    if len(caption_styles) < 3:
        fails.append(f"{ep_slug}: v4.3 requires >= 3 distinct caption_style values across beats (found {sorted(caption_styles)})")

    if float(data.get("duration", 0.0)) > 20.0 and not data.get("continuous_action"):
        warns.append(f"{ep_slug}: duration {data.get('duration')}s > 20.0s soft cap (target 17.0-20.0s unless continuous_action:true)")


def check_v44_rules(data: dict, script_path: Path, ep_slug: str, beats: list, fails: list[str], warns: list[str]) -> None:
    """Strictly gated v4.4 rules (format_version >= '4.4' ONLY — Ep 01-06 & v4.3 stay untouched)."""
    if not data.get("outfit_lock"):
        fails.append(f"{ep_slug}: v4.4 requires 'outfit_lock' declaring Jay_Anime's per-episode outfit (separate from Identity Lock)")

    # Require >= 2 blunt real biology callout anchors across beats (or science_anchors list)
    callout_count = sum(len(b.get("callouts", [])) for b in beats if isinstance(b, dict))
    anchor_count = len(data.get("science_anchors", [])) if isinstance(data.get("science_anchors"), list) else 0
    if max(callout_count, anchor_count) < 2:
        fails.append(f"{ep_slug}: v4.4 requires >= 2 real biology anchors/callouts on screen (found callouts={callout_count}, science_anchors={anchor_count})")

    # Check MIDI file for hard-banned v4.4 GM presets (Overdrive/Distortion Guitar, Slap Bass, Synth Brass)
    midi_spec = data.get("audio", {}).get("midi_score")
    midi_file: Path | None = None
    if isinstance(midi_spec, dict) and midi_spec.get("file"):
        p = Path(str(midi_spec["file"]))
        midi_file = p if p.is_absolute() else (ROOT / p)
    elif isinstance(midi_spec, str) and midi_spec.strip():
        p = Path(midi_spec.strip())
        midi_file = p if p.is_absolute() else (ROOT / p)
    if midi_file is not None and midi_file.is_file():
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        try:
            import midi_synth as ms
            hits = ms.check_midi_banned_programs(midi_file)
            if hits:
                desc = ", ".join(f"ch{c}:prog{p}({nm})" for c, p, nm in hits)
                fails.append(f"{ep_slug}: v4.4 banned GM preset(s) in {midi_file.name}: {desc}")
        except Exception as exc:
            warns.append(f"{ep_slug}: MIDI banned-preset check skipped: {exc}")

    # Check audio.bg_music text against banned keywords
    bgm = str(data.get("audio", {}).get("bg_music", "")).lower()
    for bad in ("overdrive", "slap_bass", "slapbass", "synth_brass", "distortion_guitar"):
        if bad in bgm:
            fails.append(f"{ep_slug}: v4.4 forbids '{bad}' in audio.bg_music ('{bgm}') — see 04_brain/ANIME_AUDIO_BIBLE_v4_4.md")

    # Remind about punchline_drop resonant gaan
    pd = data.get("audio", {}).get("punchline_drop")
    if isinstance(pd, dict) and str(pd.get("sfx", "")).lower() == "gaan":
        warns.append(f"{ep_slug}: v4.4 recommends sfx='gaan_resonant_v44' (0.65-0.90s orchestral/bell shock chord) instead of thin 'gaan'")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate episode script.json (v4.3 Sharp Anime & legacy v2.x-v4.2).")
    parser.add_argument("--ep", required=True, help="Episode folder name under episodes/ or direct path to script.json")
    parser.add_argument("--seq-dir", default=None, help="Optional lossless PNG sequence dir for audit")
    parser.add_argument("--mp4", default=None, help="Optional final MP4 for strict audio/video gates")
    parser.add_argument("--cover", default=None, help="Optional explicit 4:5 cover PNG path (must be exact 1080x1350)")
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
    ep_slug = str(data.get("ep", script_path.parent.name))
    ep_num = _parse_ep_num(ep_slug)
    ver = _parse_ver_tuple(str(data.get("format_version", "")))
    is_ep05_plus = ep_num is not None and ep_num >= 5
    is_ep06_plus = ep_num is not None and ep_num >= 6
    is_v43 = (ver is not None and ver >= (4, 3)) or (ep_num is not None and ep_num >= 7)
    is_v44 = ver is not None and ver >= (4, 4)

    # Strict version gating — ep04/ep05/ep06 untouched!
    if is_v43 and (ver is None or ver < (4, 3)):
        fails.append(f"{ep_slug}: format_version must be >= '4.3' for ep07+ (got '{data.get('format_version', '')}')")
    elif is_ep06_plus and not is_v43 and (ver is None or ver < (4, 2)):
        fails.append(f"{ep_slug}: format_version must be >= '4.2' for ep06+ (got '{data.get('format_version', '')}')")
    elif is_ep05_plus and not is_ep06_plus and (ver is None or ver < (4, 1)):
        fails.append(f"{ep_slug}: format_version must be >= '4.1' for ep05+ (got '{data.get('format_version', '')}')")

    req_keys = ("ep", "title", "duration", "fps", "beats", "upload") if v3_mode else ("ep", "title", "duration", "fps", "beats", "sfx", "upload")
    for req_key in req_keys:
        if req_key not in data:
            fails.append(f"Missing required top-level key: '{req_key}'")

    duration = data.get("duration")
    if not isinstance(duration, (int, float)) or duration <= 0:
        fails.append(f"Invalid duration: {duration}")
        duration = 0.0
    elif is_v43 and not (16.0 <= float(duration) <= 24.0):
        fails.append(f"{ep_slug}: v4.3 runtime must be 16.0-24.0s (target 17.0-20.0s, soft default 18.5s; got {duration}s)")
    elif is_ep06_plus and not is_v43 and not (20.0 <= float(duration) <= 26.0):
        fails.append(f"{ep_slug}: v4.2 ep06 runtime must be 20.0-26.0s (got {duration}s)")

    validate_colors(data, "root", fails)
    allow_terms = set(data.get("allow_terms", []))

    if v3_mode:
        nat = data.get("native_resolution", [270, 480])
        if nat != [270, 480]:
            fails.append(f"v3/v4.x requires native_resolution=[270, 480] (got {nat})")
        if int(data.get("fps", 0)) != 24:
            fails.append(f"v3/v4.x requires fps=24 (got {data.get('fps')})")
        if data.get("progress_tracker"):
            fails.append("v3/v4.x forbids HUD/progress_tracker overlays (100% full-bleed artwork)")
        bg_music = str(data.get("audio", {}).get("bg_music", "")).lower()
        if "chiptune" in bg_music:
            fails.append(f"v3/v4.x forbids chiptune music ('{bg_music}') — use FluidSynth/Cinematic Synth")
    else:
        tracker = data.get("progress_tracker")
        if isinstance(tracker, dict):
            check_box(tracker, "progress_tracker", fails, warns, is_tracker=True)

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
                    fails.append(f"{loc}: v3/v4.x forbids tracker_stage / HUD badges")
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

    pinned = str(data.get("upload", {}).get("pinned_comment", ""))
    placeholder_re = re.compile(r"(\[PMID[^\]]*\]|PMID\s*[:=]?\s*(TBD|TODO|XXXX+|PLACEHOLDER|\?+))", re.IGNORECASE)
    if placeholder_re.search(pinned):
        fails.append("upload.pinned_comment: contains unverified PMID placeholder")
    upload_md_path = script_path.parent / "upload.md"
    up_txt = upload_md_path.read_text(encoding="utf-8", errors="replace") if upload_md_path.exists() else ""
    if up_txt:
        if placeholder_re.search(up_txt):
            fails.append(f"{upload_md_path.name}: contains unverified PMID placeholder")
        if v3_mode and not re.search(r"\b\d{7,8}\b", up_txt):
            warns.append(f"{upload_md_path.name}: no PubMed PMIDs found (add verified PMIDs in Pinned Comment)")

    if is_ep05_plus:
        has_anchor = bool(str(data.get("scale_anchor", "")).strip()) or bool(
            re.search(r"(scale[_\s-]*anchor|≈)", up_txt, re.IGNORECASE)
        )
        if not has_anchor:
            fails.append(f"{ep_slug}: ep05+ requires a Saves 'scale_anchor' in script.json or upload.md")

    if is_ep06_plus or is_v43:
        backdrops = {
            str(b.get("backdrop", "")).strip()
            for b in (beats if isinstance(beats, list) else [])
            if str(b.get("backdrop", "")).strip()
        }
        if len(backdrops) < 3:
            comp_id = data.get("composition_id")
            tsx_moods: set[str] = set()
            if comp_id:
                cand = ROOT / "engine" / "src" / "v3" / f"{comp_id}.tsx"
                if cand.is_file():
                    tsx_txt = cand.read_text(encoding="utf-8", errors="replace")
                    tsx_moods = set(
                        re.findall(
                            r"\b(sunburstPop|shoujoSparkle|screentoneHalftone|speedStripes|shockLightning|bioCutaway)\b",
                            tsx_txt,
                        )
                    )
            if len(backdrops | tsx_moods) < 3:
                fails.append(
                    f"{ep_slug}: v4.2/v4.3 requires >= 3 distinct anime backdrop moods (found {sorted(backdrops | tsx_moods)})"
                )
        cameras = [str(b.get("camera", "")).strip() for b in (beats if isinstance(beats, list) else []) if str(b.get("camera", "")).strip()]
        if not cameras:
            warns.append(f"{ep_slug}: recommends declaring 'camera' framing presets on beats")

    if is_v43 and isinstance(beats, list):
        check_v43_rules(data, up_txt, ep_slug, beats, fails, warns)
    if is_v44 and isinstance(beats, list):
        check_v44_rules(data, script_path, ep_slug, beats, fails, warns)

    check_tsx_hygiene(data.get("composition_id"), v3_mode, is_v43, fails)
    audit_logs: list[str] = []
    audit_logs.extend(check_cover_dims(script_path, ep_slug, args.cover, fails))
    if args.seq_dir:
        audit_logs.extend(check_seq_audit(Path(args.seq_dir), data, v3_mode, is_v43, fails, warns))
    if args.mp4:
        audit_logs.extend(check_mp4_gate(Path(args.mp4), int(data.get("fps", 24 if v3_mode else 30)), is_v43, fails, warns))

    mode_lbl = "v4.4" if is_v44 else ("v4.3" if is_v43 else ("v4.2" if is_ep06_plus else ("v4.1/v3.x" if v3_mode else "legacy-v2.x")))
    print(f"=== VALIDATE ({mode_lbl}): {script_path.relative_to(ROOT) if script_path.is_relative_to(ROOT) else script_path} ===")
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
