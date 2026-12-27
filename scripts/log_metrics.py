#!/usr/bin/env python3
"""Closed-loop episode metrics logger updating docs/channel/TRACKER.md.

Prints Sends/Reach %, Saves/Reach %, and delta vs. the most recent prior logged
metrics for the same platform in TRACKER.md.
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TRACKER = ROOT / "docs" / "channel" / "TRACKER.md"
METRIC_LINE_RE = re.compile(
    r"^- \*\*Metrics \(([a-z]+)\b[^)]*\):\*\*.*?sends=([0-9.]+)%.*?saves=([0-9.]+)%",
    re.IGNORECASE,
)


def _pct(num: float, den: float) -> float:
    return (num / den * 100.0) if den > 0 else 0.0


def _find_prev_rates(text: str, platform: str, exclude_ep: str) -> tuple[float, float] | None:
    cur_ep = ""
    last: tuple[float, float] | None = None
    for line in text.splitlines():
        hm = re.match(r"^### .*?\(`([^`]+)`\)", line)
        if hm:
            cur_ep = hm.group(1)
            continue
        if cur_ep == exclude_ep:
            continue
        mm = METRIC_LINE_RE.match(line.strip())
        if mm and mm.group(1).lower() == platform:
            last = (float(mm.group(2)), float(mm.group(3)))
    return last


def log_metrics(
    ep: str,
    platform: str,
    views: int,
    sends: int,
    saves: int,
    stayed_pct: float | None = None,
    avg_watch_s: float | None = None,
    reach: int | None = None,
    tracker_path: Path = DEFAULT_TRACKER,
) -> str:
    denom = reach if (reach is not None and reach > 0) else views
    sends_pct = _pct(sends, denom)
    saves_pct = _pct(saves, denom)
    text = tracker_path.read_text(encoding="utf-8")
    prev = _find_prev_rates(text, platform, ep)
    date_s = dt.date.today().isoformat()

    parts = [
        f"views={views}",
        f"sends={sends} ({sends_pct:.2f}%)",
        f"saves={saves} ({saves_pct:.2f}%)",
    ]
    if reach is not None:
        parts.insert(1, f"reach={reach}")
    if stayed_pct is not None:
        parts.append(f"stayed={stayed_pct:.1f}%")
    if avg_watch_s is not None:
        parts.append(f"avg_watch={avg_watch_s:.1f}s")

    new_line = (
        f"- **Metrics ({platform.upper()} @ {date_s}):** "
        f"{', '.join(parts)} | sends={sends_pct:.2f}% | saves={saves_pct:.2f}%"
    )

    # Insert/replace inside matching ### ... (`ep`) section, else append before section 3
    lines = text.splitlines()
    sec_start = None
    sec_end = len(lines)
    for i, line in enumerate(lines):
        if re.match(rf"^### .*?\(`{re.escape(ep)}`\)", line):
            sec_start = i
            for j in range(i + 1, len(lines)):
                if lines[j].startswith("### ") or lines[j].startswith("## "):
                    sec_end = j
                    break
            break

    if sec_start is not None:
        replaced = False
        pat = re.compile(rf"^- \*\*Metrics \({re.escape(platform.upper())}\b", re.IGNORECASE)
        for j in range(sec_start + 1, sec_end):
            if pat.match(lines[j].strip()):
                lines[j] = new_line
                replaced = True
                break
        if not replaced:
            lines.insert(sec_end, new_line)
    else:
        insert_at = len(lines)
        for i, line in enumerate(lines):
            if line.startswith("## 3."):
                insert_at = i
                break
        block = [f"### {ep} (`{ep}`)", new_line, ""]
        lines[insert_at:insert_at] = block

    tracker_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")

    delta_str = "no prior baseline for this platform"
    if prev is not None:
        delta_str = f"Δsends={sends_pct - prev[0]:+.2f}pp | Δsaves={saves_pct - prev[1]:+.2f}pp (vs prev {prev[0]:.2f}% / {prev[1]:.2f}%)"

    summary = (
        f"OK  LOGGED {ep} [{platform.upper()}]: "
        f"Sends/Reach={sends_pct:.2f}% | Saves/Reach={saves_pct:.2f}% | {delta_str}"
    )
    print(summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Log episode Insights into docs/channel/TRACKER.md.")
    parser.add_argument("--ep", required=True, help="Episode slug (e.g. ep04-poophoria-anime)")
    parser.add_argument("--platform", required=True, choices=["ig", "yt", "tt"])
    parser.add_argument("--views", required=True, type=int)
    parser.add_argument("--sends", required=True, type=int)
    parser.add_argument("--saves", required=True, type=int)
    parser.add_argument("--reach", type=int, default=None, help="Optional unique reach/viewers denominator")
    parser.add_argument("--stayed-pct", type=float, default=None)
    parser.add_argument("--avg-watch-s", type=float, default=None)
    parser.add_argument("--tracker", default=str(DEFAULT_TRACKER))
    args = parser.parse_args()

    log_metrics(
        ep=args.ep,
        platform=args.platform,
        views=args.views,
        sends=args.sends,
        saves=args.saves,
        stayed_pct=args.stayed_pct,
        avg_watch_s=args.avg_watch_s,
        reach=args.reach,
        tracker_path=Path(args.tracker),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
