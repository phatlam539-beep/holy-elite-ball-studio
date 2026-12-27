"""Safe Sprite Black-Fringe Removal & Hard Alpha Thresholding (v7).

- Backs up assets/sprites/*.png -> assets/sprites_backup/ (never overwrites existing backup).
- Processes every non-background sprite PNG (skips bg_*.png):
  1. Exterior 4-corner flood-fill through transparent/halo pixels (alpha < 200)
     and near-pure black background (R < 14, G < 14, B < 14), leaving the dark
     #090C14 (R=9, G=12, B=20) pixel-art outline completely intact.
  2. Hard Alpha Threshold: alpha < 200 -> 0, alpha >= 200 -> 255.
  3. Safety Guard: if opaque pixel loss > 45%, auto-restore from backup and warn.
"""

from __future__ import annotations

import json
import shutil
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image

WORKSPACE = Path(r"C:\elite-ball-projects")
SPRITES_DIR = WORKSPACE / "assets" / "sprites"
BACKUP_DIR = WORKSPACE / "assets" / "sprites_backup"


def backup_sprites() -> int:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    copied = 0
    for src in sorted(SPRITES_DIR.glob("*.png")):
        dst = BACKUP_DIR / src.name
        if not dst.exists():
            shutil.copy2(src, dst)
            copied += 1
    return copied


def clean_one_sprite(path: Path) -> dict:
    with Image.open(path) as im:
        rgba = im.convert("RGBA")
        orig = np.array(rgba, dtype=np.uint8)

    h, w, _ = orig.shape
    arr = orig.copy()
    orig_opaque = int(np.sum(orig[:, :, 3] >= 128))

    r = arr[:, :, 0]
    g = arr[:, :, 1]
    b = arr[:, :, 2]
    a = arr[:, :, 3]

    # Candidate exterior pixels: already semi-transparent/transparent OR near-pure black (R<14, G<14, B<14)
    # Note: #090C14 has B=20 (>= 14), so pixel-art ink outlines act as an impenetrable wall!
    is_near_black = (r < 14) & (g < 14) & (b < 14)
    passable = (a < 200) | is_near_black

    visited = np.zeros((h, w), dtype=bool)
    q: deque[tuple[int, int]] = deque()

    corners = [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]
    for cx, cy in corners:
        if 0 <= cx < w and 0 <= cy < h and passable[cy, cx] and not visited[cy, cx]:
            visited[cy, cx] = True
            q.append((cx, cy))

    while q:
        x, y = q.popleft()
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= nx < w and 0 <= ny < h and not visited[ny, nx] and passable[ny, nx]:
                visited[ny, nx] = True
                q.append((nx, ny))

    # Clear exterior flood-filled pixels
    black_fringe_removed = int(np.sum(visited & (a >= 200) & is_near_black))
    arr[visited, 3] = 0

    # Hard Alpha Threshold: alpha < 200 -> 0, alpha >= 200 -> 255
    semi_halos_removed = int(np.sum((~visited) & (arr[:, :, 3] > 0) & (arr[:, :, 3] < 200)))
    arr[:, :, 3] = np.where(arr[:, :, 3] < 200, 0, 255).astype(np.uint8)
    # Zero RGB of fully transparent pixels for clean PNG compression
    arr[arr[:, :, 3] == 0, :3] = 0

    new_opaque = int(np.sum(arr[:, :, 3] == 255))
    loss_ratio = (orig_opaque - new_opaque) / max(1, orig_opaque)

    if loss_ratio > 0.45:
        backup_src = BACKUP_DIR / path.name
        if backup_src.exists():
            shutil.copy2(backup_src, path)
        return {
            "file": path.name,
            "status": "restored_from_backup",
            "warning": f"Opaque loss {loss_ratio * 100:.1f}% > 45% threshold; restored original.",
            "orig_opaque": orig_opaque,
            "new_opaque": new_opaque,
        }

    Image.fromarray(arr, mode="RGBA").save(path, format="PNG")
    return {
        "file": path.name,
        "status": "cleaned",
        "size": f"{w}x{h}",
        "orig_opaque": orig_opaque,
        "new_opaque": new_opaque,
        "loss_pct": round(loss_ratio * 100.0, 2),
        "black_fringe_removed": black_fringe_removed,
        "semi_halos_removed": semi_halos_removed,
    }


def main() -> None:
    backed_up = backup_sprites()
    results = []
    skipped = []
    for path in sorted(SPRITES_DIR.glob("*.png")):
        if path.name.startswith("bg_"):
            skipped.append(path.name)
            continue
        results.append(clean_one_sprite(path))

    cleaned = [r for r in results if r["status"] == "cleaned"]
    restored = [r for r in results if r["status"] == "restored_from_backup"]
    report = {
        "backup_dir": str(BACKUP_DIR),
        "newly_backed_up": backed_up,
        "skipped_backgrounds": skipped,
        "cleaned_count": len(cleaned),
        "restored_count": len(restored),
        "restored_warnings": restored,
        "details": results,
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
