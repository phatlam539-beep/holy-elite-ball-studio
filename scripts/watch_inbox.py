#!/usr/bin/env python3
"""Zero-token local watcher for Holy-Elite-Ball-Studio/01_inbox.

Stdlib only, ~0% CPU, zero LLM calls when idle.
Polls every 30s for new *.md / *.json briefs, records processed filenames in
scripts/inbox_state.json, writes the latest brief metadata to
tmp/pending_brief.json, and emits a clean terminal notification.
"""

from __future__ import annotations

import argparse
import ctypes
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
STATE_FILE = REPO_ROOT / "scripts" / "inbox_state.json"
PENDING_FILE = REPO_ROOT / "tmp" / "pending_brief.json"
SUPPORTED_EXTS = {".md", ".json"}
DEFAULT_INTERVAL_SECONDS = 30

CANDIDATE_INBOX_DIRS = (
    Path(r"G:\My Drive\Holy-Elite-Ball-Studio\01_inbox"),
    Path.home() / "Google Drive" / "Holy-Elite-Ball-Studio" / "01_inbox",
)


def detect_inbox_dir(explicit: str | None) -> Path | None:
    if explicit:
        return Path(explicit)
    env_dir = os.environ.get("STUDIO_INBOX_DIR")
    if env_dir:
        return Path(env_dir)
    for candidate in CANDIDATE_INBOX_DIRS:
        if candidate.exists():
            return candidate
    return None


def load_state(state_path: Path) -> set[str]:
    if not state_path.exists():
        return set()
    try:
        data = json.loads(state_path.read_text(encoding="utf-8"))
        processed = data.get("processed", [])
        if isinstance(processed, list):
            return {str(name) for name in processed}
    except (OSError, json.JSONDecodeError):
        pass
    return set()


def save_state(state_path: Path, processed: set[str]) -> None:
    state_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "processed": sorted(processed),
    }
    state_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def notify_new_brief(brief_path: Path, timestamp: str, desktop_popup: bool) -> None:
    # Terminal notification (clean single block + bell)
    print(
        f"\a[NEW BRIEF] {brief_path.name}\n"
        f"  path: {brief_path}\n"
        f"  time: {timestamp}\n"
        f"  next: saved to {PENDING_FILE}",
        flush=True,
    )
    if desktop_popup and os.name == "nt":
        try:
            ctypes.windll.user32.MessageBoxW(
                0,
                f"New brief detected:\n{brief_path.name}\n\nSaved to tmp\\pending_brief.json",
                "Holy Elite Ball Inbox",
                0x40,  # MB_ICONINFORMATION
            )
        except Exception:
            pass


def scan_once(
    inbox_dir: Path,
    state_path: Path,
    pending_path: Path,
    desktop_popup: bool = False,
) -> list[Path]:
    if not inbox_dir.exists():
        return []

    processed = load_state(state_path)
    candidates = sorted(
        (
            p
            for p in inbox_dir.iterdir()
            if p.is_file() and p.suffix.lower() in SUPPORTED_EXTS
        ),
        key=lambda p: (p.stat().st_mtime, p.name),
    )

    new_files = [p for p in candidates if p.name not in processed]
    if not new_files:
        return []

    pending_path.parent.mkdir(parents=True, exist_ok=True)
    for brief in new_files:
        ts = datetime.now(timezone.utc).isoformat()
        payload = {
            "filename": brief.name,
            "path": str(brief.resolve()),
            "detected_at": ts,
            "status": "pending",
        }
        pending_path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        processed.add(brief.name)
        save_state(state_path, processed)
        notify_new_brief(brief, ts, desktop_popup=desktop_popup)

    return new_files


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Zero-token Google Drive inbox watcher for Holy-Elite-Ball-Studio."
    )
    parser.add_argument(
        "--inbox",
        default=None,
        help="Path to 01_inbox directory (auto-detects G:\\My Drive or %%USERPROFILE%%\\Google Drive).",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=DEFAULT_INTERVAL_SECONDS,
        help="Poll interval in seconds (default: 30).",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run a single check and exit (for verification/manual trigger).",
    )
    parser.add_argument(
        "--popup",
        action="store_true",
        help="Show a Windows MessageBox popup when a new brief arrives.",
    )
    args = parser.parse_args()

    inbox_dir = detect_inbox_dir(args.inbox)
    if inbox_dir is None:
        if args.once:
            return 0
        print(
            "[watch_inbox] Google Drive 01_inbox folder not mounted. "
            "Pass --inbox <path> or mount Google Drive for Desktop.",
            file=sys.stderr,
        )
        return 1

    # Ensure state file exists without emitting noise
    if not STATE_FILE.exists():
        save_state(STATE_FILE, set())

    if args.once:
        scan_once(inbox_dir, STATE_FILE, PENDING_FILE, desktop_popup=args.popup)
        return 0

    interval = max(5, args.interval)
    try:
        while True:
            scan_once(inbox_dir, STATE_FILE, PENDING_FILE, desktop_popup=args.popup)
            time.sleep(interval)
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
