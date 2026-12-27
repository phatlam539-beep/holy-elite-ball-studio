#!/usr/bin/env python3
"""Autonomous 16-bit SNES/GBA pixel-art asset generator (stdlib only: PixelLab & Gemini REST)."""

from __future__ import annotations

import argparse
import base64
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "assets" / "sprites_raw"
SCRIPTS_DIR = ROOT / "scripts"

SNES_STYLE_WRAPPER = (
    "Authentic chunky 16-bit SNES / GBA pixel art sprite. "
    "Hard crisp 1px dark #090C14 outline, flat limited color palette (max 16 colors), "
    "strict integer pixel grid, centered on solid pure white #FFFFFF background. "
    "STRICTLY NO smooth anime shading, NO anti-aliasing, NO gradients, NO soft glow, NO blur, NO text, NO watermark."
)


def load_dotenv(path: Path) -> dict[str, str]:
    vals: dict[str, str] = {}
    if not path.exists():
        return vals
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        vals[k.strip()] = v.strip().strip('"').strip("'")
    return vals


def get_key(name: str) -> str:
    env_val = os.environ.get(name, "").strip()
    if env_val:
        return env_val
    return load_dotenv(ROOT / ".env").get(name, "").strip()


def post_json(url: str, payload: dict, headers: dict[str, str]) -> dict:
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:400]
        raise RuntimeError(f"HTTP {exc.code} from {url}: {detail}") from exc


def generate_pixellab(prompt: str, out_raw: Path, width: int, height: int, dry_run: bool) -> None:
    key = get_key("PIXELLAB_API_KEY")
    url = "https://api.pixellab.ai/v1/generate-image-pixflux"
    payload = {
        "description": prompt,
        "image_size": {"width": width, "height": height},
        "no_background": True,
        "outline": "single color black outline",
        "shading": "flat shading",
    }
    if dry_run:
        print(f"DRY_RUN [pixellab]: POST {url} ({width}x{height}) -> {out_raw.relative_to(ROOT)}")
        print(f"KEY_STATUS: {'SET' if key else 'MISSING (add PIXELLAB_API_KEY to .env)'}")
        return
    if not key:
        raise RuntimeError("Missing PIXELLAB_API_KEY in .env or environment.")
    resp = post_json(
        url,
        payload,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        },
    )
    b64 = resp.get("image", {}).get("base64") or resp.get("base64")
    if not b64:
        raise RuntimeError(f"Unexpected PixelLab response keys: {list(resp.keys())}")
    out_raw.write_bytes(base64.b64decode(b64))
    print(f"OK [pixellab]: saved {out_raw.relative_to(ROOT)}")


def generate_gemini(prompt: str, out_raw: Path, aspect: str, dry_run: bool) -> None:
    key = get_key("GEMINI_API_KEY")
    model = "gemini-2.0-flash-exp-image-generation"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    wrapped = f"{prompt}. {SNES_STYLE_WRAPPER} Aspect ratio {aspect}."
    payload = {
        "contents": [{"parts": [{"text": wrapped}]}],
        "generationConfig": {"responseModalities": ["IMAGE"]},
    }
    if dry_run:
        print(f"DRY_RUN [gemini]: POST {url} -> {out_raw.relative_to(ROOT)}")
        print(f"KEY_STATUS: {'SET' if key else 'MISSING (add GEMINI_API_KEY to .env)'}")
        return
    if not key:
        raise RuntimeError("Missing GEMINI_API_KEY in .env or environment.")
    resp = post_json(
        f"{url}?key={key}",
        payload,
        headers={"Content-Type": "application/json"},
    )
    for cand in resp.get("candidates", []):
        for part in cand.get("content", {}).get("parts", []):
            inline = part.get("inlineData") or part.get("inline_data")
            if inline and inline.get("data"):
                out_raw.write_bytes(base64.b64decode(inline["data"]))
                print(f"OK [gemini]: saved {out_raw.relative_to(ROOT)}")
                return
    raise RuntimeError(f"No image returned by Gemini API: {str(resp)[:300]}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate chunky 16-bit SNES/GBA pixel sprites.")
    parser.add_argument("--provider", choices=["pixellab", "gemini"], required=True)
    parser.add_argument("--prompt", required=True, help="Visual description of the sprite or scene")
    parser.add_argument("--name", required=True, help="Output base filename (without extension), e.g. ep03_muscle_tile")
    parser.add_argument("--target-w", type=int, default=32, help="Native target width (e.g. 32, 72, 180)")
    parser.add_argument("--target-h", type=int, default=32, help="Native target height (e.g. 32, 72, 320)")
    parser.add_argument("--colors", type=int, default=16, help="Max palette colors for pixelize.py")
    parser.add_argument("--mode", choices=["sprite", "scene"], default="sprite")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    out_raw = RAW_DIR / f"{args.name}.png"

    if args.provider == "pixellab":
        generate_pixellab(args.prompt, out_raw, args.target_w, args.target_h, args.dry_run)
    else:
        aspect = "9:16" if args.target_h > args.target_w * 1.4 else "1:1"
        generate_gemini(args.prompt, out_raw, aspect, args.dry_run)

    if args.dry_run:
        return 0

    # Immediately enforce native pixel grid via pixelize.py --scale 1
    cmd = [
        sys.executable,
        str(SCRIPTS_DIR / "pixelize.py"),
        "--file", out_raw.name,
        "--target-w", str(args.target_w),
        "--target-h", str(args.target_h),
        "--colors", str(args.colors),
        "--scale", "1",
    ]
    if args.mode == "scene":
        cmd.extend(["--mode", "scene"])
    res = subprocess.run(cmd, cwd=str(ROOT), check=False)
    return res.returncode


if __name__ == "__main__":
    raise SystemExit(main())
