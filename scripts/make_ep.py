#!/usr/bin/env python3
"""Build an episode audio mix, Remotion/video mux, clean 4:5 cover, QA sheet, and upload.md."""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / "scripts"
ASSETS_DIR = ROOT / "assets"
TMP_DIR = ROOT / "tmp"
RENDERS_DIR = ROOT / "renders"

PRESERVE_TMP_NAMES = {
    "ep02_sprite_check.png",
    "v2_keyframe_qa.png",
    "ep02_16bit_sprites_qa.png",
    "ep02_16bit_keyframes_qa.png",
    "ep02-caffeine_sprite_qa.png",
    "ep02-caffeine_keyframe_qa.png",
    "ep02_v3_sprite_qa.png",
    "ep02_v3_keyframe_qa.png",
    "ep02_v4_keyframe_qa.png",
}


def build_env() -> dict[str, str]:
    env = os.environ.copy()
    env["npm_config_cache"] = str(ROOT / ".cache" / "npm")
    env["PYTHONUTF8"] = "1"
    return env


def run_cmd(cmd: list[str], env: dict[str, str], cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=str(cwd or ROOT),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def load_font(size: int) -> ImageFont.ImageFont:
    fonts_dir = ASSETS_DIR / "fonts"
    preferred = fonts_dir / "PressStart2P-Regular.ttf"
    if preferred.exists():
        try:
            return ImageFont.truetype(str(preferred), size=size)
        except Exception:
            pass
    if fonts_dir.exists():
        for ttf in sorted(fonts_dir.glob("*.ttf")):
            try:
                return ImageFont.truetype(str(ttf), size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def build_audio_mix(script: dict, ep: str, env: dict[str, str]) -> tuple[Path, list[str]]:
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    duration = float(script["duration"])
    out_wav = TMP_DIR / f"{ep}_mix.wav"

    cmd: list[str] = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo:d={duration:.3f}",
    ]
    filter_parts: list[str] = ["[0:a]aformat=sample_rates=48000:channel_layouts=stereo[a0]"]
    mix_inputs: list[str] = ["[a0]"]
    input_idx = 1

    audio_cfg = script.get("audio", {})
    bg_music = audio_cfg.get("bg_music")
    if bg_music:
        music_path = ASSETS_DIR / "music" / bg_music
        if music_path.exists():
            delay_ms = int(audio_cfg.get("music_delay_ms", 600))
            vol_db = float(audio_cfg.get("music_volume_db", -13.5))
            music_cut_at = audio_cfg.get("music_cut_at")
            if music_cut_at is not None:
                cut_t = min(duration, float(music_cut_at))
                fade_ms = float(audio_cfg.get("music_cut_fade_ms", 150))
                fade_d = max(0.12, min(0.18, fade_ms / 1000.0))
                fade_st = max(0.0, cut_t - fade_d)
                trim_end = cut_t
            else:
                fade_d = 0.5
                fade_st = max(0.0, duration - fade_d)
                trim_end = duration
            cmd.extend(["-stream_loop", "-1", "-i", str(music_path)])
            filter_parts.append(
                f"[{input_idx}:a]aresample=48000,aformat=channel_layouts=stereo,"
                f"volume={vol_db}dB,adelay={delay_ms}:all=1,"
                f"atrim=0:{trim_end:.3f},afade=t=out:st={fade_st:.3f}:d={fade_d:.3f}[a{input_idx}]"
            )
            mix_inputs.append(f"[a{input_idx}]")
            input_idx += 1
        else:
            print(f"WARN: bg_music '{bg_music}' not found in assets/music/ — mixing SFX only.")

    for item in script.get("sfx", []):
        sfx_path = ASSETS_DIR / "sfx" / item["file"]
        delay_ms = max(0, int(round(float(item["t"]) * 1000)))
        gain_db = float(item.get("volume_db", item.get("gain_db", 0.0)))
        cmd.extend(["-i", str(sfx_path)])
        gain_filter = f",volume={gain_db}dB" if gain_db != 0.0 else ""
        filter_parts.append(
            f"[{input_idx}:a]aresample=48000,aformat=channel_layouts=stereo"
            f"{gain_filter},adelay={delay_ms}:all=1[a{input_idx}]"
        )
        mix_inputs.append(f"[a{input_idx}]")
        input_idx += 1

    filter_parts.append(
        f"{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:duration=first:normalize=0,"
        f"alimiter=limit=0.95[aout]"
    )
    cmd.extend([
        "-filter_complex", ";".join(filter_parts),
        "-map", "[aout]",
        "-t", f"{duration:.3f}",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
        str(out_wav),
    ])

    res = run_cmd(cmd, env)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg audio mix failed: {res.stderr.strip()}")
    return out_wav, cmd


def detect_remotion_comp(script: dict) -> tuple[Path | None, str | None]:
    wanted = script.get("composition_id")
    candidates = [wanted] if wanted else ["EpisodeDynamic"]
    for pkg in (ROOT / "engine" / "package.json", ROOT / "package.json"):
        if not pkg.exists():
            continue
        root_tsx = pkg.parent / "src" / "Root.tsx"
        if root_tsx.exists():
            txt = root_tsx.read_text(encoding="utf-8", errors="replace")
            for cid in candidates:
                if cid and (f'id="{cid}"' in txt or f"id='{cid}'" in txt):
                    return pkg.parent, cid
    return None, None


def generate_cover(script: dict, out_path: Path) -> None:
    """Compose clean 4:5 cover natively at 180x225 and upscale EXACT 6x nearest to 1080x1350 (ZERO QA lines)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    nw, nh = 180, 225
    cover_cfg = script.get("cover", {}) if isinstance(script.get("cover"), dict) else {}
    bg_rel = cover_cfg.get("bg", "ep02_16bit/bg_desk_morning.png")
    hero_rel = cover_cfg.get("hero", "ep02_16bit/char_chug.png")
    bg_16 = ASSETS_DIR / "sprites_clean" / Path(*str(bg_rel).replace("\\", "/").split("/"))
    hero_16 = ASSETS_DIR / "sprites_clean" / Path(*str(hero_rel).replace("\\", "/").split("/"))

    if cover_cfg.get("is_prebuilt_hero") and hero_16.exists():
        img = Image.open(hero_16).convert("RGB")
        if img.size != (nw, nh):
            img = img.resize((nw, nh), Image.Resampling.NEAREST)
    else:
        if bg_16.exists():
            bg = Image.open(bg_16).convert("RGB")
            if bg.size != (180, 320):
                bg = bg.resize((180, 320), Image.Resampling.NEAREST)
            # Center-crop 180x225 from native 180x320
            img = bg.crop((0, 44, 180, 269))
        else:
            img = Image.new("RGB", (nw, nh), (9, 12, 20))

        if hero_16.exists():
            hero = Image.open(hero_16).convert("RGBA")
            if hero.width > 176 or hero.height > 140:
                hero = hero.resize((80, 80), Image.Resampling.NEAREST)
            hy = 64 if hero.width > 100 else 76
            img.paste(hero, ((nw - hero.width) // 2, hy), hero)

    headline = str(cover_cfg.get("headline", "")).strip() or "3 PM CRASH?"
    if "headline" not in cover_cfg:
        first_beat = script.get("beats", [{}])[0]
        if first_beat.get("labels"):
            headline = str(first_beat["labels"][0].get("text", headline))
    subtitle = str(cover_cfg.get("subtitle", "HOLY ELITE BALL")).strip()

    draw = ImageDraw.Draw(img)
    # Force 1-bit crisp pixel font rendering (zero anti-aliasing before 6x nearest upscale)
    draw.fontmode = "1"
    f_title = load_font(8)
    f_sub = load_font(8)

    # Compact crisp 16-bit pixel title badges/plaques (replaces awkward full-width checkerboard cuts!)
    tx, ty = nw // 2, 42
    tw_box = len(headline) * 8 + 12
    draw.rectangle((tx - tw_box // 2 - 1, ty - 7, tx + tw_box // 2 + 1, ty + 7), fill=(9, 12, 20), outline=(255, 215, 0), width=1)
    draw.text((tx, ty), headline, fill=(255, 215, 0), font=f_title, anchor="mm")

    sx, sy = nw // 2, 186
    sw_box = len(subtitle) * 8 + 12
    draw.rectangle((sx - sw_box // 2 - 1, sy - 7, sx + sw_box // 2 + 1, sy + 7), fill=(9, 12, 20), outline=(0, 240, 255), width=1)
    draw.text((sx, sy), subtitle, fill=(0, 240, 255), font=f_sub, anchor="mm")

    final_cover = img.resize((nw * 6, nh * 6), Image.Resampling.NEAREST)
    final_cover.save(out_path, format="PNG")


def generate_qa_sheet(video_path: Path, script: dict, out_path: Path, env: dict[str, str]) -> None:
    beats = script.get("beats", [])
    duration = float(script["duration"])
    # Pick 4 representative timestamps across the 4 sections
    seen_sec: set[str] = set()
    chosen = []
    for b in beats:
        sec = b.get("section", "")
        if sec not in seen_sec:
            seen_sec.add(sec)
            chosen.append(b)
    if len(chosen) < 4:
        chosen = beats[:4]
    sample_times = [min((b["t_start"] + b["t_end"]) / 2.0, max(0.0, duration - 0.1)) for b in chosen[:4]]
    # Ensure last beat / resolution shot is cleanly represented
    if len(sample_times) == 4 and duration >= 12.0:
        sample_times[3] = round(max(0.0, duration - 1.4), 2)

    thumbs: list[Image.Image] = []
    for idx, t in enumerate(sample_times):
        frame_png = TMP_DIR / f"qa_frame_{idx}.png"
        run_cmd(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", str(video_path), "-frames:v", "1", str(frame_png)],
            env,
        )
        if frame_png.exists():
            im = Image.open(frame_png).convert("RGBA")
            ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            w, h = im.size
            d.rectangle((0, 0, w, int(h * 0.15)), fill=(255, 77, 77, 75))
            d.rectangle((0, int(h * 0.76), w, h), fill=(255, 77, 77, 75))
            d.rectangle((int(w * 0.86), 0, w, h), fill=(255, 77, 77, 75))
            im = Image.alpha_composite(im, ov).convert("RGB").resize((270, 480), Image.Resampling.NEAREST)
            thumbs.append(im)

    if not thumbs:
        return
    probe = run_cmd(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration,size:stream=codec_name,width,height", "-of", "compact", str(video_path)],
        env,
    )
    sheet = Image.new("RGB", (270 * len(thumbs), 540), (9, 12, 20))
    for i, th in enumerate(thumbs):
        sheet.paste(th, (i * 270, 0))
    draw = ImageDraw.Draw(sheet)
    draw.text((12, 496), probe.stdout.strip().replace("\n", " | ")[:140], fill=(226, 232, 240), font=load_font(12))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, format="PNG")


def write_upload_md(script: dict, ep_dir: Path) -> Path:
    up = script.get("upload", {})
    out = ep_dir / "upload.md"
    tags = " ".join(up.get("hashtags", []))
    tag_block = f"\n\n{tags}" if tags else ""
    tag_inline = f" {tags}" if tags else ""
    subs_note = up.get("yt_subtitles_reminder", "")
    subs_line = f"- Subtitles Reminder: {subs_note}\n" if subs_note else ""
    cover_note = up.get("cover_note", "")
    cover_block = f"\n## 5. Cover Note\n{cover_note}\n" if cover_note else ""
    content = (
        f"# Upload Pack — {script.get('ep')} ({script.get('title')})\n\n"
        f"## 1. Instagram Reels (`@holyeliteball.bio`)\n"
        f"- Settings: Creator, Public, Highest quality ON, Auto-captions OFF, AI label OFF\n"
        f"- Audio Name: `Holy Elite Ball — {script.get('title')}`\n"
        f"- Caption:\n\n{up.get('ig_caption', '')}{tag_block}\n\n"
        f"## 2. YouTube Shorts (`@holyeliteball`)\n"
        f"- Title: `{up.get('yt_title', '')}`\n"
        f"- Category: Science & Technology | English (US) | Not made for kids\n"
        f"{subs_line}"
        f"- Description:\n\n{up.get('yt_description', '')}{tag_block}\n\n"
        f"## 3. TikTok (Cross-post)\n"
        f"- Caption: {up.get('tiktok_caption', '')}{tag_inline}\n\n"
        f"## 4. Pinned Comment (Drop & Pin Immediately)\n"
        f"{up.get('pinned_comment', '')}\n"
        f"{cover_block}"
    )
    out.write_text(content, encoding="utf-8")
    return out


def resolve_sync_dir(cli_sync: str | None) -> Path | None:
    if cli_sync:
        return Path(cli_sync)
    cfg = ROOT / "local.config.json"
    if cfg.exists():
        try:
            val = json.loads(cfg.read_text(encoding="utf-8")).get("sync_dir", "").strip()
            if val:
                return Path(val)
        except Exception:
            pass
    return None


def clean_tmp(preserve: set[str] | None = None) -> float:
    keep = preserve or set()
    freed = 0
    if TMP_DIR.exists():
        for p in TMP_DIR.iterdir():
            if p.name in keep:
                continue
            if p.is_file():
                freed += p.stat().st_size
                p.unlink()
            elif p.is_dir():
                for f in p.rglob("*"):
                    if f.is_file():
                        freed += f.stat().st_size
                shutil.rmtree(p)
    return freed / (1024 * 1024)


def main() -> int:
    parser = argparse.ArgumentParser(description="Render and package a Holy Elite Ball episode.")
    parser.add_argument("--ep", required=True, help="Episode folder name under episodes/")
    parser.add_argument("--dry-run", action="store_true", help="Validate + test tmp audio mix + print FFmpeg commands")
    parser.add_argument("--sync-dir", default=None, help="Optional destination folder for final MP4 & cover PNG")
    parser.add_argument("--clean", action="store_true", help="Delete tmp/ contents after run and report MB freed")
    args = parser.parse_args()

    env = build_env()
    ep_dir = ROOT / "episodes" / args.ep
    script_path = ep_dir / "script.json"
    if not script_path.exists():
        print(f"FAIL: missing {script_path}")
        return 1

    # 1. Validate
    val = run_cmd([sys.executable, str(SCRIPTS_DIR / "validate.py"), "--ep", args.ep], env)
    print(val.stdout.strip())
    if val.returncode != 0:
        return 1

    script = json.loads(script_path.read_text(encoding="utf-8"))
    duration = float(script["duration"])

    # 2. Build exact-length audio mix in tmp/
    mix_wav, mix_cmd = build_audio_mix(script, args.ep, env)
    probe = run_cmd(
        ["ffprobe", "-v", "error", "-show_entries", "stream=sample_rate,channels,codec_name:format=duration", "-of", "compact", str(mix_wav)],
        env,
    )
    print(f"AUDIO_MIX: PASS -> {mix_wav.relative_to(ROOT)} | {probe.stdout.strip()}")

    # 3. Remotion video-only render + FFmpeg mux (supports native_resolution: [180, 320] -> 6x neighbor upscale)
    remotion_dir, comp_id = detect_remotion_comp(script)
    final_dir = RENDERS_DIR / args.ep
    final_mp4 = final_dir / f"{args.ep}_final.mp4"
    tmp_video = TMP_DIR / f"{args.ep}_video.mp4"
    tmp_props = TMP_DIR / f"{args.ep}_props.json"
    native_res = script.get("native_resolution")
    is_native_lowres = (
        isinstance(native_res, list)
        and len(native_res) == 2
        and (int(native_res[0]) < 1080 or int(native_res[1]) < 1920)
    )
    if is_native_lowres:
        # Single final H.264 encode with crisp 6x nearest-neighbor upscale (never double-compress!)
        mux_cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(tmp_video), "-i", str(mix_wav),
            "-vf", "scale=1080:1920:flags=neighbor",
            "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-movflags", "+faststart", "-t", f"{duration:.3f}", "-shortest",
            str(final_mp4),
        ]
    else:
        mux_cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(tmp_video), "-i", str(mix_wav),
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-movflags", "+faststart", "-t", f"{duration:.3f}", "-shortest",
            str(final_mp4),
        ]

    if comp_id is None:
        print("REMOTION: STUB — No matching Remotion composition found. Existing Ep 01 code untouched.")
    elif args.dry_run:
        print("FFMPEG_MIX_CMD:", " ".join(mix_cmd))
        print("FFMPEG_MUX_CMD:", " ".join(mux_cmd))
        print(f"REMOTION: READY ({comp_id} in {remotion_dir}, native_res={native_res})")
    else:
        final_dir.mkdir(parents=True, exist_ok=True)
        tmp_props.write_text(json.dumps({"script": script}, ensure_ascii=False), encoding="utf-8")
        if is_native_lowres:
            # Render lossless PNG sequence to avoid Remotion bundled FFmpeg 0xC0000005 on tiny 180x320 frames,
            # then do ONE single lossless-to-H.264 6x nearest-neighbor encode with system FFmpeg!
            seq_dir = TMP_DIR / f"{args.ep}_seq"
            if seq_dir.exists():
                shutil.rmtree(seq_dir)
            seq_dir.mkdir(parents=True, exist_ok=True)
            r_cmd = [
                "npx.cmd", "remotion", "render", "src/index.ts", comp_id, str(seq_dir),
                f"--props={tmp_props}", "--concurrency=4", "--sequence", "--image-format=png",
            ]
            print(f"REMOTION: rendering lossless native {native_res[0]}x{native_res[1]} PNG sequence {comp_id} ...")
            r_res = run_cmd(r_cmd, env, cwd=remotion_dir)
            if r_res.returncode != 0:
                print(f"FAIL: Remotion sequence render failed:\n{r_res.stdout}\n{r_res.stderr}")
                return 1
            pngs = sorted(seq_dir.glob("*.png"))
            if not pngs:
                print(f"FAIL: No PNG frames produced in {seq_dir}")
                return 1
            # HARD pixel-crispness & flash audit on lossless 180x320 frames BEFORE encoding!
            seq_val = run_cmd([sys.executable, str(SCRIPTS_DIR / "validate.py"), "--ep", args.ep, "--seq-dir", str(seq_dir)], env)
            print(seq_val.stdout.strip())
            if seq_val.returncode != 0:
                print("FAIL: Lossless PNG pixel-crispness audit failed — aborting MP4 encode!")
                return 1
            # Detect exact zero-padded printf pattern (e.g. element-000.png -> element-%03d.png)
            sample = pngs[0].stem
            prefix, digits = sample.rsplit("-", 1)
            pattern = str(seq_dir / f"{prefix}-%0{len(digits)}d.png")
            fps_val = int(script.get("fps", 30))
            mux_cmd = [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-framerate", str(fps_val), "-start_number", "0", "-i", pattern,
                "-i", str(mix_wav),
                "-vf", "scale=1080:1920:flags=neighbor",
                "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                "-movflags", "+faststart", "-t", f"{duration:.3f}", "-shortest",
                str(final_mp4),
            ]
            print(f"FFMPEG: encoding {len(pngs)} frames (6x nearest -> 1080x1920 libx264 crf=14) ...")
        else:
            r_cmd = [
                "npx.cmd", "remotion", "render", "src/index.ts", comp_id, str(tmp_video),
                f"--props={tmp_props}", "--concurrency=4", "--codec=h264", "--pixel-format=yuv420p",
                "--crf=17", "--muted",
            ]
            print(f"REMOTION: rendering {comp_id} -> {tmp_video.relative_to(ROOT)} ...")
            r_res = run_cmd(r_cmd, env, cwd=remotion_dir)
            if r_res.returncode != 0:
                print(f"FAIL: Remotion render failed:\n{r_res.stdout}\n{r_res.stderr}")
                return 1
        m_res = run_cmd(mux_cmd, env)
        if m_res.returncode != 0:
            print(f"FAIL: FFmpeg mux failed:\n{m_res.stderr}")
            return 1
        v_probe = run_cmd(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration,size,bit_rate:stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels", "-of", "compact", str(final_mp4)],
            env,
        )
        print(f"VIDEO: PASS -> {final_mp4.relative_to(ROOT)}")
        print("FFPROBE_FINAL:\n" + v_probe.stdout.strip())

    # 4-6. Cover, QA sheet, upload.md
    if args.dry_run:
        print(f"DRY_RUN: skipped writing {final_dir.relative_to(ROOT)}/cover_{args.ep}.png, qa_{args.ep}.png, and upload.md")
    else:
        cover_path = final_dir / f"cover_{args.ep}.png"
        generate_cover(script, cover_path)
        print(f"COVER: PASS -> {cover_path.relative_to(ROOT)}")
        if final_mp4.exists():
            qa_path = final_dir / f"qa_{args.ep}.png"
            generate_qa_sheet(final_mp4, script, qa_path, env)
            print(f"QA_SHEET: PASS -> {qa_path.relative_to(ROOT)}")
        up_path = write_upload_md(script, ep_dir)
        print(f"UPLOAD_PACK: PASS -> {up_path.relative_to(ROOT)}")

        # 7. Optional sync-dir copy
        sync_dir = resolve_sync_dir(args.sync_dir)
        if sync_dir and sync_dir.exists() and sync_dir.is_dir():
            for src in (final_mp4, cover_path):
                if src.exists():
                    shutil.copy2(src, sync_dir / src.name)
                    print(f"SYNCED: {src.name} -> {sync_dir}")

    # 8. Cleanup tmp/ ONLY when --clean is explicitly passed (always preserve QA sheets)
    if args.clean:
        preserve = set(PRESERVE_TMP_NAMES) | {
            f"{args.ep}_sprite_qa.png",
            f"{args.ep}_keyframe_qa.png",
        }
        freed_mb = clean_tmp(preserve=preserve)
        print(f"CLEAN_TMP: freed {freed_mb:.2f} MB (preserved QA sheets)")
    else:
        print("CLEAN_TMP: skipped (pass --clean to remove tmp/ intermediates)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
