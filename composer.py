"""Video composition: generate frames with Pillow, combine with FFmpeg."""
import subprocess
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 1080, 1920  # Vertical short video format
FONT_PATH = "/System/Library/Fonts/PingFang.ttc"
FONT_PATH_FALLBACK = "/System/Library/Fonts/STHeiti Light.ttc"


def _get_font(size):
    for p in [FONT_PATH, FONT_PATH_FALLBACK]:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            continue
    return ImageFont.load_default()


def _wrap_text(text, font, max_width, draw):
    lines, line = [], ""
    for char in text:
        test = line + char
        w = draw.textlength(test, font=font)
        if w <= max_width:
            line = test
        else:
            lines.append(line)
            line = char
    if line:
        lines.append(line)
    return lines


def generate_frame(scene: dict, index: int, title: str, output_path: str) -> str:
    """Generate a single scene frame image."""
    img = Image.new("RGB", (WIDTH, HEIGHT), color=(15, 15, 22))
    draw = ImageDraw.Draw(img)

    # Gradient-like top bar
    for y in range(300):
        r = int(15 + (40 - 15) * y / 300)
        b = int(22 + (60 - 22) * y / 300)
        draw.line([(0, y), (WIDTH, y)], fill=(r, 15, b))

    # Scene number
    num_font = _get_font(120)
    draw.text((80, 200), f"{index + 1:02d}", font=num_font, fill=(100, 100, 180, 128))

    # Title
    title_font = _get_font(52)
    draw.text((80, 380), title, font=title_font, fill=(200, 200, 220))

    # Divider
    draw.line([(80, 460), (WIDTH - 80, 460)], fill=(60, 60, 80), width=2)

    # Visual description tag
    tag_font = _get_font(32)
    visual = scene.get("visual", "")
    if visual:
        draw.rounded_rectangle([(80, 500), (80 + draw.textlength(visual, font=tag_font) + 30, 548)],
                               radius=6, fill=(40, 40, 70))
        draw.text((95, 506), visual, font=tag_font, fill=(150, 150, 200))

    # Narration text (main content)
    body_font = _get_font(58)
    narration = scene.get("narration", "")
    lines = _wrap_text(narration, body_font, WIDTH - 160, draw)
    y = 650
    for line in lines:
        draw.text((80, y), line, font=body_font, fill=(230, 230, 240))
        y += 85

    # Bottom bar
    small_font = _get_font(28)
    draw.text((80, HEIGHT - 120), "ContentFactory · AI自动内容工厂", font=small_font, fill=(80, 80, 100))

    img.save(output_path, quality=95)
    return output_path


def generate_all_frames(scenes: list[dict], title: str, output_dir: str) -> list[str]:
    """Generate frame images for all scenes."""
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    paths = []
    for idx, scene in enumerate(scenes):
        path = str(Path(output_dir) / f"frame_{idx:02d}.png")
        generate_frame(scene, idx, title, path)
        paths.append(path)
    return paths


def compose_video(frame_paths: list[str], audio_paths: list[str], output_path: str, srt_paths: list[str] | None = None) -> str:
    """Combine frame images + audio files into a single MP4 video using FFmpeg.
    If srt_paths is provided, burn subtitles into each segment."""
    work_dir = Path(output_path).parent
    concat_file = work_dir / "concat.txt"

    sub_style = (
        "FontSize=40,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
        "Outline=2,BorderStyle=1,Alignment=2,MarginV=100,FontName=PingFang SC"
    )

    segments = []
    for i, (frame, audio) in enumerate(zip(frame_paths, audio_paths)):
        seg_path = str(work_dir / f"seg_{i:02d}.mp4")
        # Build video filter chain
        vf = f"scale={WIDTH}:{HEIGHT}"
        if srt_paths and i < len(srt_paths) and os.path.exists(srt_paths[i]):
            # Escape path for FFmpeg filter
            esc_srt = srt_paths[i].replace("'", r"\'").replace(":", r"\:")
            vf += f",subtitles='{esc_srt}':force_style='{sub_style}'"

        result = subprocess.run([
            "ffmpeg", "-y", "-loop", "1", "-i", frame, "-i", audio,
            "-c:v", "libx264", "-tune", "stillimage", "-c:a", "aac",
            "-b:a", "192k", "-pix_fmt", "yuv420p", "-shortest",
            "-vf", vf, seg_path
        ], capture_output=True)
        if result.returncode != 0:
            raise RuntimeError(f"ffmpeg segment failed: {result.stderr.decode()[:500]}")
        segments.append(seg_path)

    # Concatenate all segments
    with open(concat_file, "w") as f:
        for seg in segments:
            f.write(f"file '{seg}'\n")

    result = subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file),
        "-c:v", "libx264", "-c:a", "aac", "-movflags", "+faststart", output_path
    ], capture_output=True)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg concat failed: {result.stderr.decode()[:500]}")

    # Cleanup temp segments
    for seg in segments:
        try:
            os.remove(seg)
        except OSError:
            pass
    try:
        os.remove(concat_file)
    except OSError:
        pass

    return output_path
