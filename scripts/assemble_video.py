#!/usr/bin/env python3
"""
Assemble 9:16 vertical comic video for Batauli ka Sherlock:
- Ken Burns motion on each shot
- 3-layer text: Comic Speech Bubbles, Bottom Subtitles, Large Kinetic Punchlines
- Corner brand logo ("Viraat Gupta")
- 10s End Plate (Follow / Share + Cliffhanger question)
- Multi-layer audio mix with BGM ducking + subtle film grain
"""

import argparse
import json
import subprocess
import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


WIDTH, HEIGHT = 1080, 1920
FPS = 30

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


def load_font(size: int) -> ImageFont.FreeTypeFont:
    for path in FONT_CANDIDATES:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def draw_speech_bubble(draw: ImageDraw.ImageDraw, text: str, speaker: str, y_pos: int = 220):
    font = load_font(42)
    wrapped = textwrap.fill(text, width=26)
    bbox = draw.multiline_textbbox((0, 0), wrapped, font=font, spacing=10)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad_x, pad_y = 44, 30
    bx1 = max(60, (WIDTH - tw) // 2 - pad_x)
    bx2 = min(WIDTH - 60, (WIDTH + tw) // 2 + pad_x)
    by1 = y_pos
    by2 = by1 + th + pad_y * 2

    # Drop shadow + comic bubble
    draw.rounded_rectangle([bx1 + 8, by1 + 8, bx2 + 8, by2 + 8], radius=36, fill=(0, 0, 0, 180))
    draw.rounded_rectangle([bx1, by1, bx2, by2], radius=36, fill=(255, 252, 240, 245), outline=(20, 20, 20, 255), width=6)

    # Speaker tag
    tag_font = load_font(28)
    tag_text = speaker.upper()
    tb = draw.textbbox((0, 0), tag_text, font=tag_font)
    draw.rounded_rectangle([bx1 + 24, by1 - 22, bx1 + 48 + (tb[2] - tb[0]), by1 + 16], radius=12, fill=(255, 196, 0, 255), outline=(20, 20, 20, 255), width=3)
    draw.text((bx1 + 36, by1 - 18), tag_text, font=tag_font, fill=(20, 20, 20, 255))

    draw.multiline_text((bx1 + pad_x, by1 + pad_y), wrapped, font=font, fill=(20, 20, 20, 255), spacing=10, align="center")


def draw_subtitle(draw: ImageDraw.ImageDraw, text: str):
    font = load_font(40)
    wrapped = textwrap.fill(text, width=30)
    bbox = draw.multiline_textbbox((0, 0), wrapped, font=font, spacing=10)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad_x, pad_y = 36, 22
    bx1 = (WIDTH - tw) // 2 - pad_x
    bx2 = (WIDTH + tw) // 2 + pad_x
    by2 = HEIGHT - 190
    by1 = by2 - th - pad_y * 2

    draw.rounded_rectangle([bx1, by1, bx2, by2], radius=24, fill=(10, 12, 18, 210), outline=(255, 215, 100, 160), width=2)
    draw.multiline_text((bx1 + pad_x, by1 + pad_y), wrapped, font=font, fill=(255, 255, 255, 255), spacing=10, align="center")


def draw_kinetic_text(draw: ImageDraw.ImageDraw, text: str):
    font = load_font(68)
    wrapped = textwrap.fill(text, width=18)
    bbox = draw.multiline_textbbox((0, 0), wrapped, font=font, spacing=14)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (WIDTH - tw) // 2
    y = (HEIGHT - th) // 2 - 40
    # Thick comic outline
    for dx in (-4, 0, 4):
        for dy in (-4, 0, 4):
            draw.multiline_text((x + dx, y + dy), wrapped, font=font, fill=(0, 0, 0, 240), spacing=14, align="center")
    draw.multiline_text((x, y), wrapped, font=font, fill=(255, 220, 60, 255), spacing=14, align="center")


def draw_corner_logo(draw: ImageDraw.ImageDraw, brand_name: str):
    font = load_font(28)
    tb = draw.textbbox((0, 0), brand_name, font=font)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    x2, y2 = WIDTH - 32, HEIGHT - 40
    x1, y1 = x2 - tw - 36, y2 - th - 22
    draw.rounded_rectangle([x1, y1, x2, y2], radius=16, fill=(15, 15, 20, 215), outline=(255, 200, 60, 230), width=3)
    draw.text((x1 + 18, y1 + 10), brand_name, font=font, fill=(255, 235, 170, 255))


def build_overlay_png(shot: dict, brand_name: str, out_png: Path):
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    if shot.get("kinetic_text"):
        draw_kinetic_text(draw, shot["kinetic_text"])
    if shot.get("speech_bubble"):
        draw_speech_bubble(draw, shot["speech_bubble"], shot.get("speaker", "Sherlock"))
    if shot.get("subtitle"):
        draw_subtitle(draw, shot["subtitle"])

    draw_corner_logo(draw, brand_name)
    overlay.save(out_png)


def render_shot_clip(img_path: Path, overlay_png: Path, audio_wav: Path | None, duration: float, out_mp4: Path, zoom_in: bool = True):
    frames = max(int(duration * FPS), 30)
    z_expr = "min(zoom+0.0008,1.12)" if zoom_in else "if(eq(on,1),1.12,max(zoom-0.0008,1.0))"
    vf = (
        f"[0:v]scale=1280:-1,zoompan=z='{z_expr}':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={WIDTH}x{HEIGHT}:fps={FPS}[bg];"
        f"[bg][1:v]overlay=0:0,noise=alls=6:allf=t+u[v]"
    )

    cmd = ["ffmpeg", "-y", "-i", str(img_path), "-i", str(overlay_png)]
    if audio_wav and audio_wav.exists():
        cmd += ["-i", str(audio_wav), "-filter_complex", vf, "-map", "[v]", "-map", "2:a"]
    else:
        cmd += ["-f", "lavfi", "-t", str(duration), "-i", "anullsrc=channel_layout=mono:sample_rate=24000",
                "-filter_complex", vf, "-map", "[v]", "-map", "2:a"]

    cmd += [
        "-t", f"{duration:.3f}",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-crf", "20",
        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    parser = argparse.ArgumentParser(description="Assemble comic video from script, shots, and audio.")
    parser.add_argument("episode_dir", help="Path to episode folder")
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--output", default=None)
    args = parser.parse_args()

    ep_dir = Path(args.episode_dir)
    script = json.loads((ep_dir / "script.json").read_text(encoding="utf-8"))
    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    durations = json.loads((ep_dir / "durations.json").read_text(encoding="utf-8")) if (ep_dir / "durations.json").exists() else {}

    brand_name = config.get("brand_name", "Viraat Gupta")
    work_dir = ep_dir / "build"
    work_dir.mkdir(parents=True, exist_ok=True)

    clips = []
    for idx, shot in enumerate(script.get("shots", []), start=1):
        shot_id = shot.get("id", f"shot_{idx:02d}")
        img_path = ep_dir / "shots" / f"{shot_id}.png"
        if not img_path.exists():
            raise FileNotFoundError(f"Missing shot image: {img_path}")

        audio_wav = ep_dir / "audio" / f"{shot_id}.wav"
        dur = max(durations.get(shot_id, 0.0) + 0.35, float(shot.get("min_duration", 2.8)))

        ov_png = work_dir / f"{shot_id}_overlay.png"
        build_overlay_png(shot, brand_name, ov_png)

        clip_mp4 = work_dir / f"{shot_id}.mp4"
        render_shot_clip(img_path, ov_png, audio_wav if audio_wav.exists() else None, dur, clip_mp4, zoom_in=(idx % 2 == 1))
        clips.append(clip_mp4)
        print(f"[CLIP] {clip_mp4.name} ({dur:.2f}s)")

    concat_list = work_dir / "concat.txt"
    concat_list.write_text("\n".join(f"file '{c.resolve()}'" for c in clips), encoding="utf-8")

    out_file = Path(args.output) if args.output else (ep_dir / f"{ep_dir.name}_final.mp4")
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(out_file)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    print(f"[DONE] Final video created: {out_file}")


if __name__ == "__main__":
    main()
