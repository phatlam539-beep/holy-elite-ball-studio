"""Build 5 pixel-art sprites (270x480 -> 4x NEAREST), mix SFX, and burn ASS for Episode 1 preview."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(r"c:\elite-ball-projects")
EP_DIR = ROOT / "episodes" / "ep01"
SPRITES_DIR = EP_DIR / "sprites"
RENDERS_DIR = EP_DIR / "renders"
FRAMES_DIR = RENDERS_DIR / "frames"
TMP_DIR = ROOT / "tests" / "tmp"
PY_BIN = str(ROOT / ".venv" / "Scripts" / "python.exe")
FONT_PATH = Path(r"C:\Windows\Fonts\seguibl.ttf")

sys.path.insert(0, str(ROOT / "tools" / "subs"))
import sub_gen  # noqa: E402

PAL = {
    "bg": "#0A0E1A",
    "surface": "#131B2E",
    "text_primary": "#F8FAFC",
    "text_muted": "#94A3B8",
    "gold": "#FFD23F",
    "cyan": "#38BDF8",
    "green": "#22C55E",
    "red": "#EF4444",
}

SFX_FILES = [
    EP_DIR / "assets" / "sfx" / "01_whoosh.wav",
    EP_DIR / "assets" / "sfx" / "02_alert.wav",
    EP_DIR / "assets" / "sfx" / "03_click.wav",
    EP_DIR / "assets" / "sfx" / "04_pop.wav",
    EP_DIR / "assets" / "sfx" / "05_success.wav",
]


def new_pixel_canvas() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    """Create 270x480 dark atmospheric canvas with subtle pixel grid."""
    img = Image.new("RGB", (270, 480), PAL["bg"])
    draw = ImageDraw.Draw(img)
    for x in range(0, 270, 15):
        draw.line([(x, 40), (x, 295)], fill=PAL["surface"], width=1)
    for y in range(40, 296, 15):
        draw.line([(0, y), (270, y)], fill=PAL["surface"], width=1)
    # Main HUD panel frame inside logical y = 78..285 (upscaled y = 312..1140)
    draw.rectangle([18, 86, 232, 282], fill=PAL["surface"], outline=PAL["text_muted"], width=2)
    return img, draw


def draw_arcade_runner(draw: ImageDraw.ImageDraw, ox: int, oy: int, leg_color: str, aura_color: str) -> None:
    """Draw a clean blocky 8-bit arcade runner silhouette (no messy stick lines)."""
    # Head
    draw.rectangle([ox + 26, oy + 0, ox + 42, oy + 16], fill=PAL["text_primary"])
    # Torso (leaning forward)
    draw.polygon(
        [(ox + 22, oy + 20), (ox + 44, oy + 20), (ox + 38, oy + 56), (ox + 16, oy + 56)],
        fill=PAL["text_primary"],
    )
    # Arms
    draw.rectangle([ox + 42, oy + 24, ox + 62, oy + 32], fill=PAL["text_muted"])
    draw.rectangle([ox + 4, oy + 32, ox + 20, oy + 40], fill=PAL["text_muted"])
    # Front leg (thigh + calf)
    draw.rectangle([ox + 30, oy + 56, ox + 44, oy + 78], fill=PAL["text_primary"])
    draw.rectangle([ox + 42, oy + 74, ox + 56, oy + 102], fill=leg_color)
    draw.rectangle([ox + 42, oy + 102, ox + 64, oy + 110], fill=aura_color)
    # Back leg
    draw.rectangle([ox + 14, oy + 56, ox + 28, oy + 78], fill=PAL["text_muted"])
    draw.rectangle([ox + 0, oy + 76, ox + 16, oy + 100], fill=leg_color)
    draw.rectangle([ox - 4, oy + 100, ox + 14, oy + 108], fill=aura_color)


def make_scene_1() -> Image.Image:
    img, draw = new_pixel_canvas()
    # Track ground
    draw.rectangle([24, 248, 226, 260], fill=PAL["bg"], outline=PAL["text_muted"], width=1)
    # Speed lines
    for y in (122, 146, 174):
        draw.rectangle([28, y, 66, y + 4], fill=PAL["cyan"])
    draw_arcade_runner(draw, 92, 134, leg_color=PAL["red"], aura_color=PAL["gold"])
    # Alert energy gauge on right side of panel
    draw.rectangle([186, 118, 214, 232], fill=PAL["bg"], outline=PAL["red"], width=2)
    draw.rectangle([190, 176, 210, 228], fill=PAL["red"])
    return img


def make_scene_2() -> Image.Image:
    img, draw = new_pixel_canvas()
    # Muscle fiber cross-section tube
    draw.rectangle([30, 124, 176, 248], fill=PAL["bg"], outline=PAL["cyan"], width=2)
    # Red H+ pixel cluster flooding the tube
    coords = [(46, 142), (74, 154), (108, 138), (138, 162), (56, 192), (94, 204), (132, 216), (150, 190), (80, 178)]
    for cx, cy in coords:
        draw.rectangle([cx, cy, cx + 10, cy + 10], fill=PAL["red"])
        draw.rectangle([cx + 3, cy + 3, cx + 7, cy + 7], fill=PAL["gold"])
    # pH dropping meter
    draw.rectangle([190, 118, 216, 250], fill=PAL["bg"], outline=PAL["text_muted"], width=2)
    draw.rectangle([194, 198, 212, 246], fill=PAL["red"])
    draw.rectangle([194, 178, 212, 192], fill=PAL["gold"])
    return img


def make_scene_3() -> Image.Image:
    img, draw = new_pixel_canvas()
    # Left input: Pyruvate + H+
    draw.rectangle([30, 142, 74, 182], fill=PAL["bg"], outline=PAL["red"], width=2)
    draw.rectangle([42, 154, 62, 170], fill=PAL["red"])
    # Center LDH switch block
    draw.rectangle([92, 128, 156, 200], fill=PAL["bg"], outline=PAL["cyan"], width=3)
    draw.rectangle([104, 144, 144, 184], fill=PAL["cyan"])
    # Connectors
    draw.rectangle([74, 158, 92, 166], fill=PAL["gold"])
    draw.rectangle([156, 158, 176, 166], fill=PAL["green"])
    # Right NAD+ recharge tank (full green)
    draw.rectangle([176, 118, 216, 248], fill=PAL["bg"], outline=PAL["green"], width=2)
    for bar_y in (224, 198, 172, 146, 124):
        draw.rectangle([182, bar_y, 210, bar_y + 18], fill=PAL["green"])
    # Bottom lactate output bar
    draw.rectangle([44, 224, 156, 250], fill=PAL["bg"], outline=PAL["cyan"], width=2)
    draw.rectangle([50, 230, 150, 244], fill=PAL["cyan"])
    return img


def make_scene_4() -> Image.Image:
    img, draw = new_pixel_canvas()
    # Muscle origin node (bottom-left)
    draw.rectangle([30, 206, 86, 254], fill=PAL["bg"], outline=PAL["text_muted"], width=2)
    draw.rectangle([38, 216, 78, 244], fill=PAL["cyan"])
    # Shuttle highway (cyan + gold pulses)
    draw.rectangle([86, 224, 134, 236], fill=PAL["cyan"])
    draw.rectangle([122, 136, 134, 236], fill=PAL["cyan"])
    draw.rectangle([134, 136, 164, 148], fill=PAL["gold"])
    draw.rectangle([134, 188, 164, 200], fill=PAL["green"])
    # Heart node (top-right, gold)
    draw.rectangle([164, 118, 218, 166], fill=PAL["bg"], outline=PAL["gold"], width=2)
    draw.rectangle([174, 128, 208, 156], fill=PAL["gold"])
    # Liver/Mitochondria node (mid-right, green)
    draw.rectangle([164, 174, 218, 222], fill=PAL["bg"], outline=PAL["green"], width=2)
    draw.rectangle([174, 184, 208, 212], fill=PAL["green"])
    return img


def make_scene_5() -> Image.Image:
    img, draw = new_pixel_canvas()
    # Finish track
    draw.rectangle([24, 248, 226, 260], fill=PAL["bg"], outline=PAL["gold"], width=1)
    # Finish tape
    draw.rectangle([168, 116, 176, 248], fill=PAL["gold"])
    # Runner crossing with green/cyan energy
    draw_arcade_runner(draw, 86, 134, leg_color=PAL["green"], aura_color=PAL["cyan"])
    # Full shield badge on right
    draw.rectangle([188, 128, 216, 224], fill=PAL["bg"], outline=PAL["green"], width=2)
    for bar_y in (202, 180, 158, 136):
        draw.rectangle([192, bar_y, 212, bar_y + 16], fill=PAL["green"])
    return img


def overlay_hud(img_1080: Image.Image, on_screen_text: str, hud_callout: str) -> Image.Image:
    """Render Layer 3 vector HUD text in Segoe UI Black inside y = 160..1180."""
    draw = ImageDraw.Draw(img_1080)
    font_title = ImageFont.truetype(str(FONT_PATH), 56)
    font_badge = ImageFont.truetype(str(FONT_PATH), 34)

    # Top HUD badge (y = 180..248, x = 80..900 -> keeps right 140px clear)
    draw.rounded_rectangle([80, 176, 560, 244], radius=12, fill=PAL["surface"], outline=PAL["cyan"], width=4)
    draw.text((104, 188), hud_callout, font=font_badge, fill=PAL["cyan"])

    # Main headline banner (y = 264..340, strictly above subtitle zone y=1220)
    draw.text((80, 262), on_screen_text, font=font_title, fill=PAL["gold"])
    return img_1080


def main() -> int:
    SPRITES_DIR.mkdir(parents=True, exist_ok=True)
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)

    script = json.loads((EP_DIR / "script.json").read_text(encoding="utf-8"))
    scenes = script["scenes"]
    builders = [make_scene_1, make_scene_2, make_scene_3, make_scene_4, make_scene_5]

    concat_lines: list[str] = []
    frame_paths: list[Path] = []

    for idx, (scene, builder) in enumerate(zip(scenes, builders), start=1):
        sprite_rel = scene["visual_layer"]["layer2_pixel"]
        sprite_path = EP_DIR / sprite_rel
        sprite_path.parent.mkdir(parents=True, exist_ok=True)

        px_img = builder()
        px_img.save(sprite_path)

        up_img = px_img.resize((1080, 1920), Image.Resampling.NEAREST)
        up_img = overlay_hud(up_img, scene["on_screen_text"], scene["hud_callout"] or "")
        frame_path = FRAMES_DIR / f"scene_0{idx}.png"
        up_img.save(frame_path)
        frame_paths.append(frame_path)

        concat_lines.append(f"file '{frame_path.as_posix()}'")
        concat_lines.append(f"duration {scene['duration_sec']}")

    # FFmpeg concat demuxer requires repeating last file without duration
    concat_lines.append(f"file '{frame_paths[-1].as_posix()}'")
    concat_file = TMP_DIR / "ep01_concat.txt"
    concat_file.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")

    ffmpeg = sub_gen.resolve_binary("ffmpeg")
    ffprobe = sub_gen.resolve_binary("ffprobe")

    base_mp4 = TMP_DIR / "ep01_base_video.mp4"
    sfx_mix = TMP_DIR / "ep01_sfx_mix.wav"
    muxed_mp4 = TMP_DIR / "ep01_muxed.mp4"
    final_mp4 = RENDERS_DIR / "ep01_preview.mp4"

    # 1. Render silent 1080x1920 30fps H.264 yuv420p base video
    r1 = subprocess.run(
        [
            ffmpeg, "-y", "-hide_banner",
            "-f", "concat", "-safe", "0", "-i", str(concat_file),
            "-vf", "fps=30,format=yuv420p",
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            str(base_mp4),
        ],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
    )
    if r1.returncode != 0:
        print("Base video failed:", r1.stderr, file=sys.stderr)
        return 1

    # 2. Mix 5 SFX cues at exact start_sec over 26.0s silent stereo bed
    total_dur = sum(float(s["duration_sec"]) for s in scenes)
    mix_cmd = [ffmpeg, "-y", "-hide_banner", "-f", "lavfi", "-i", f"anullsrc=r=44100:cl=stereo:d={total_dur:.2f}"]
    filter_parts: list[str] = []
    mix_inputs = ["[0:a]"]
    for idx, (scene, sfx_path) in enumerate(zip(scenes, SFX_FILES), start=1):
        mix_cmd.extend(["-i", str(sfx_path)])
        delay_ms = int(round(float(scene["start_sec"]) * 1000))
        filter_parts.append(f"[{idx}:a]adelay={delay_ms}|{delay_ms}[s{idx}]")
        mix_inputs.append(f"[s{idx}]")
    filter_parts.append(f"{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:duration=first:normalize=0[aout]")
    mix_cmd.extend([
        "-filter_complex", ";".join(filter_parts),
        "-map", "[aout]",
        "-c:a", "pcm_s16le", "-ar", "44100", "-ac", "2",
        str(sfx_mix),
    ])
    r2 = subprocess.run(mix_cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    if r2.returncode != 0:
        print("SFX mix failed:", r2.stderr, file=sys.stderr)
        return 1

    # 3. Mux base video + SFX mix (AAC 192k 44.1kHz stereo)
    r3 = subprocess.run(
        [
            ffmpeg, "-y", "-hide_banner",
            "-i", str(base_mp4), "-i", str(sfx_mix),
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
            "-shortest", str(muxed_mp4),
        ],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
    )
    if r3.returncode != 0:
        print("Mux failed:", r3.stderr, file=sys.stderr)
        return 1

    # 4. Burn subtitles.ass via sub_gen.py with --verbose-font-check
    r4 = subprocess.run(
        [
            PY_BIN, str(ROOT / "tools" / "subs" / "sub_gen.py"),
            "--input", str(EP_DIR / "script.json"),
            "--out", str(EP_DIR / "subtitles.ass"),
            "--burn-video", str(muxed_mp4),
            "--burn-out", str(final_mp4),
            "--verbose-font-check",
        ],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
    )
    print(r4.stdout.strip())
    if r4.returncode != 0:
        print("Burn failed:", r4.stderr, file=sys.stderr)
        return 1

    # 5. Probe final MP4
    pr = subprocess.run(
        [
            ffprobe, "-v", "error",
            "-show_entries", "stream=codec_type,codec_name,width,height,pix_fmt,r_frame_rate,sample_rate,channels",
            "-show_entries", "format=duration,size",
            "-of", "json", str(final_mp4),
        ],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
    )
    print("FFPROBE_JSON:", pr.stdout.strip())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
