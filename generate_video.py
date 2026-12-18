"""Generate a one-minute animated kids video with Pillow, numpy and ffmpeg."""

import argparse
import math
import subprocess
import tempfile
import wave
from pathlib import Path

import imageio
import numpy as np
from imageio_ffmpeg import get_ffmpeg_exe
from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 1280, 720
FPS = 30

SKY_TOP = (110, 190, 255)
SKY_BOTTOM = (200, 240, 255)
GRASS = (110, 200, 90)
GRASS_DARK = (85, 175, 70)
SUN_YELLOW = (255, 210, 60)
SUN_ORANGE = (255, 170, 40)
WHITE = (255, 255, 255)
DUCK_BODY = (255, 220, 70)
DUCK_BEAK = (255, 130, 40)
WATER = (90, 160, 235)
WATER_DARK = (70, 140, 215)
TEXT_BROWN = (110, 60, 20)


def font(size):
    try:
        return ImageFont.truetype("DejaVuSans-Bold.ttf", size)
    except OSError:
        return ImageFont.load_default(size)


def lerp(a, b, t):
    return a + (b - a) * t


def sky(draw, top=SKY_TOP, bottom=SKY_BOTTOM):
    for y in range(HEIGHT):
        t = y / (HEIGHT - 1)
        color = tuple(int(lerp(c1, c2, t)) for c1, c2 in zip(top, bottom))
        draw.line([(0, y), (WIDTH, y)], fill=color)


def hills(draw):
    draw.ellipse([-300, 560, 700, 980], fill=GRASS)
    draw.ellipse([400, 590, 1500, 1020], fill=GRASS_DARK)
    draw.ellipse([-100, 620, 1400, 1100], fill=GRASS)


def sun(draw, cx, cy, r, spin):
    for i in range(12):
        angle = spin + i * math.pi / 6
        x1 = cx + math.cos(angle) * (r + 14)
        y1 = cy + math.sin(angle) * (r + 14)
        x2 = cx + math.cos(angle) * (r + 46)
        y2 = cy + math.sin(angle) * (r + 46)
        draw.line([(x1, y1), (x2, y2)], fill=SUN_ORANGE, width=10)
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=SUN_YELLOW, outline=SUN_ORANGE, width=6)
    eye = r * 0.16
    for dx in (-0.35, 0.35):
        ex = cx + dx * r
        draw.ellipse([ex - eye, cy - r * 0.2 - eye, ex + eye, cy - r * 0.2 + eye], fill=TEXT_BROWN)
    draw.arc([cx - r * 0.4, cy, cx + r * 0.4, cy + r * 0.55], 20, 160, fill=TEXT_BROWN, width=8)


def cloud(draw, x, y, s):
    puffs = [(-60, 0, 40), (0, -25, 50), (60, 0, 40), (0, 5, 55)]
    for dx, dy, r in puffs:
        draw.ellipse([x + (dx - r) * s, y + (dy - r) * s, x + (dx + r) * s, y + (dy + r) * s], fill=WHITE)


def centered_text(draw, text, y, size, color, stroke=(255, 255, 255)):
    f = font(size)
    box = draw.textbbox((0, 0), text, font=f, stroke_width=6)
    x = (WIDTH - (box[2] - box[0])) / 2 - box[0]
    draw.text((x, y), text, font=f, fill=color, stroke_width=6, stroke_fill=stroke)


def scene_intro(img, draw, t, dur):
    sky(draw)
    sun(draw, 1080, 130, 60, t * 0.8)
    for i, (cx, speed, s) in enumerate([(200, 60, 1.0), (700, 40, 0.7), (1050, 75, 1.2)]):
        cloud(draw, (cx + speed * t) % (WIDTH + 300) - 150, 110 + i * 70, s)
    hills(draw)
    bob = math.sin(t * 3) * 10
    centered_text(draw, "Happy Sunny Day!", 240 + bob, 90, TEXT_BROWN)


def scene_duck(img, draw, t, dur):
    sky(draw, (130, 200, 255), (215, 245, 255))
    sun(draw, 200, 120, 55, t * 0.8)
    cloud(draw, (600 + t * 30) % 1500 - 150, 140, 0.8)
    hills(draw)
    draw.rectangle([0, 480, WIDTH, HEIGHT], fill=WATER)
    for i in range(6):
        wy = 520 + i * 40
        for wx in range(-100, WIDTH + 100, 260):
            off = (wx + t * 90 + i * 60) % (WIDTH + 200) - 100
            draw.arc([off, wy, off + 140, wy + 34], 200, 340, fill=WATER_DARK, width=6)
    travel = (t / dur) * (WIDTH + 300) - 150
    bob = math.sin(t * 4) * 8
    dx, dy = travel, 545 + bob
    draw.ellipse([dx - 90, dy - 45, dx + 70, dy + 45], fill=DUCK_BODY, outline=(230, 180, 40), width=4)
    draw.ellipse([dx + 20, dy - 105, dx + 95, dy - 30], fill=DUCK_BODY, outline=(230, 180, 40), width=4)
    draw.ellipse([dx + 48, dy - 92, dx + 60, dy - 80], fill=TEXT_BROWN)
    draw.polygon([(dx + 88, dy - 78), (dx + 130, dy - 66), (dx + 88, dy - 58)], fill=DUCK_BEAK)
    wing = math.sin(t * 8) * 10
    draw.ellipse([dx - 60, dy - 30 + wing * 0.3, dx + 20, dy + 25], fill=(250, 200, 50))
    speech = "Quack!" if (t % 3) < 2 else ""
    if speech:
        draw.ellipse([dx + 110, dy - 200, dx + 250, dy - 130], fill=WHITE, outline=TEXT_BROWN, width=4)
        draw.polygon([(dx + 130, dy - 132), (dx + 150, dy - 105), (dx + 165, dy - 134)], fill=WHITE)
        f = font(34)
        draw.text((dx + 143, dy - 185), speech, font=f, fill=TEXT_BROWN)
    centered_text(draw, "Little Duck Says Hello", 40, 60, WHITE, stroke=DUCK_BEAK)


def scene_balloons(img, draw, t, dur):
    sky(draw)
    sun(draw, 1100, 120, 55, t * 0.8)
    hills(draw)
    colors = [(255, 90, 90), (90, 160, 255), (255, 190, 60), (150, 220, 110), (220, 120, 230)]
    for i, color in enumerate(colors):
        speed = 120 + i * 35
        bx = 150 + i * 220 + math.sin(t * 1.5 + i) * 40
        by = HEIGHT + 150 - ((t * speed + i * 260) % (HEIGHT + 500))
        r = 62
        draw.line([(bx, by + r), (bx, by + r + 90)], fill=TEXT_BROWN, width=4)
        draw.ellipse([bx - r, by - r, bx + r, by + r], fill=color, outline=(255, 255, 255), width=4)
        draw.ellipse([bx - r * 0.45, by - r * 0.55, bx - r * 0.05, by - r * 0.15], fill=(255, 255, 255))
        draw.polygon([(bx - 14, by + r), (bx + 14, by + r), (bx, by + r + 20)], fill=color)
        face = r * 0.16
        for dx in (-0.3, 0.3):
            ex = bx + dx * r
            draw.ellipse([ex - face, by - face, ex + face, by + face], fill=TEXT_BROWN)
        draw.arc([bx - r * 0.35, by, bx + r * 0.35, by + r * 0.45], 20, 160, fill=TEXT_BROWN, width=6)
    centered_text(draw, "Balloons Fly Up, Up, Up!", 40, 60, TEXT_BROWN)


def scene_rainbow(img, draw, t, dur):
    sky(draw)
    hills(draw)
    cx, cy = WIDTH / 2, 760
    bands = [(255, 70, 70), (255, 150, 50), (255, 220, 70), (110, 210, 90), (80, 150, 255), (150, 100, 230)]
    appear = min(1.0, t / 2.5)
    for i, color in enumerate(bands):
        r = 560 - i * 32
        draw.arc([cx - r, cy - r, cx + r, cy + r], 180 + 180 * (1 - appear), 360, fill=color, width=30)
    for i in range(24):
        seed = (i * 97 + int(t * 2)) % 17
        sx = (seed * 173) % WIDTH
        sy = 60 + (seed * 89) % 320
        tw = 0.5 + 0.5 * math.sin(t * 6 + i * 1.3)
        s = 8 + 10 * tw
        draw.regular_polygon((sx, sy, s), 4, rotation=45, fill=(255, 250, 180))
    centered_text(draw, "Over the Rainbow!", 40, 60, WHITE, stroke=(150, 100, 230))


def scene_outro(img, draw, t, dur):
    sky(draw)
    sun(draw, WIDTH / 2, 200, 90 + math.sin(t * 2) * 6, t * 0.8)
    hills(draw)
    for i, (cx, speed, s) in enumerate([(250, 50, 0.9), (900, 65, 1.1)]):
        cloud(draw, (cx + speed * t) % (WIDTH + 300) - 150, 100 + i * 60, s)
    centered_text(draw, "The End!", 430, 100, TEXT_BROWN)
    centered_text(draw, "See you next time!", 560, 46, WHITE, stroke=GRASS_DARK)


SKIN = (255, 224, 196)
SKIN_OUTLINE = (225, 180, 150)
HAIR_BROWN = (115, 70, 40)
SHIRT_TEAL = (70, 195, 210)
OVERALL_BLUE = (80, 125, 225)
CHEEK_PINK = (255, 155, 150)
BALL_RED = (240, 80, 80)
FLOWER_PINK = (255, 130, 180)
FLOWER_PURPLE = (180, 120, 240)
FLOWER_YELLOW = (255, 215, 80)


def draw_kid(draw, cx, gy, t):
    jump = abs(math.sin(t * 4))
    hop = jump * 70
    squash = 1.0 - 0.12 * (1.0 - jump)
    s = squash
    hip = gy - 14 - 80 * s - hop
    draw.line([(cx - 24, hip + 12), (cx - 30, gy - 10)], fill=OVERALL_BLUE, width=18)
    draw.line([(cx + 24, hip + 12), (cx + 30, gy - 10)], fill=OVERALL_BLUE, width=18)
    for sx in (cx - 30, cx + 30):
        draw.ellipse([sx - 20, gy - 16, sx + 20, gy], fill=(90, 90, 100))
    draw.ellipse([cx - 52, hip - 105 * s, cx + 52, hip + 24], fill=SHIRT_TEAL)
    draw.rounded_rectangle([cx - 32, hip - 82 * s, cx + 32, hip + 24], 12, fill=OVERALL_BLUE)
    for sx in (-1, 1):
        draw.line([(cx + sx * 26, hip - 82 * s), (cx + sx * 44, hip - 98 * s)], fill=OVERALL_BLUE, width=10)
    draw.line([(cx - 46, hip - 92 * s), (cx - 82, hip - 142 * s)], fill=SKIN, width=16)
    wave = math.sin(t * 10) * 10
    draw.line([(cx + 46, hip - 92 * s), (cx + 82, hip - 142 * s + wave)], fill=SKIN, width=16)
    draw.ellipse([cx - 96, hip - 152 * s - 10, cx - 68, hip - 152 * s + 18], fill=SKIN, outline=SKIN_OUTLINE, width=3)
    draw.ellipse([cx + 68, hip - 152 * s + wave - 10, cx + 96, hip - 152 * s + wave + 18], fill=SKIN, outline=SKIN_OUTLINE, width=3)
    hy = hip - 105 * s - 62
    r = 62
    for sx in (-r, r):
        draw.ellipse([cx + sx - 12, hy - 10, cx + sx + 12, hy + 16], fill=SKIN, outline=SKIN_OUTLINE, width=3)
    draw.ellipse([cx - r, hy - r, cx + r, hy + r], fill=SKIN, outline=SKIN_OUTLINE, width=4)
    draw.pieslice([cx - r, hy - r - 6, cx + r, hy + 26], 195, 345, fill=HAIR_BROWN)
    draw.arc([cx - 14, hy - r - 26, cx + 14, hy - r + 6], 90, 360, fill=HAIR_BROWN, width=7)
    draw.line([(cx, hy - r + 2), (cx, hy - r - 12)], fill=HAIR_BROWN, width=7)
    if (t % 3.2) < 0.15:
        for sx in (-22, 22):
            draw.line([(cx + sx - 12, hy - 6), (cx + sx + 12, hy - 6)], fill=TEXT_BROWN, width=5)
    else:
        for sx in (-22, 22):
            draw.ellipse([cx + sx - 14, hy - 24, cx + sx + 14, hy + 10], fill=WHITE)
            draw.ellipse([cx + sx - 8, hy - 16, cx + sx + 8, hy + 4], fill=(90, 60, 35))
            draw.ellipse([cx + sx + 1, hy - 14, cx + sx + 6, hy - 9], fill=WHITE)
    for sx in (-42, 42):
        draw.ellipse([cx + sx - 10, hy + 14, cx + sx + 10, hy + 30], fill=CHEEK_PINK)
    draw.arc([cx - 24, hy + 4, cx + 24, hy + 34], 20, 160, fill=TEXT_BROWN, width=6)


def scene_kid(img, draw, t, dur):
    sky(draw)
    sun(draw, 160, 130, 55, t * 0.8)
    for i, (cx0, speed, s) in enumerate([(500, 45, 0.8), (1000, 60, 1.1)]):
        cloud(draw, (cx0 + speed * t) % (WIDTH + 300) - 150, 110 + i * 70, s)
    hills(draw)
    for i, fx in enumerate([70, 190, 330, 950, 1090, 1220]):
        sway = math.sin(t * 2 + i) * 4
        color = [FLOWER_PINK, FLOWER_YELLOW, FLOWER_PURPLE][i % 3]
        draw.line([(fx, 690), (fx + sway, 640)], fill=GRASS_DARK, width=6)
        for px, py in ((0, 0), (-10, -8), (10, -8), (0, -14), (-7, 4), (7, 4)):
            draw.ellipse([fx + sway + px - 8, 632 + py - 8, fx + sway + px + 8, 632 + py + 8], fill=color)
    draw_kid(draw, 560, 640, t)
    ball_phase = abs(math.sin(t * 4 + math.pi))
    by = 640 - 36 - ball_phase * 120
    draw.ellipse([820, by - 36, 892, by + 36], fill=BALL_RED, outline=(190, 50, 50), width=4)
    draw.arc([828, by - 28, 884, by + 28], 200, 340, fill=WHITE, width=6)
    draw.ellipse([836, by - 24, 852, by - 10], fill=(255, 200, 200))
    centered_text(draw, "Little Lou Loves to Jump!", 40, 60, TEXT_BROWN)


TIMELINE = [
    ("Sunny intro", 10, scene_intro),
    ("Duckling", 12, scene_duck),
    ("Little Lou", 14, scene_kid),
    ("Balloons", 11, scene_balloons),
    ("Rainbow", 8, scene_rainbow),
    ("Outro", 5, scene_outro),
]

MELODY = [
    (0.0, 523.25, 0.45), (0.5, 587.33, 0.45), (1.0, 659.25, 0.45), (1.5, 783.99, 0.9),
    (2.5, 659.25, 0.45), (3.0, 587.33, 0.45), (3.5, 523.25, 0.9),
    (4.5, 587.33, 0.45), (5.0, 659.25, 0.45), (5.5, 587.33, 0.45), (6.0, 523.25, 0.9),
    (7.0, 440.00, 0.45), (7.5, 523.25, 1.4),
]


def make_music(duration):
    rate = 44100
    total = int(duration * rate)
    audio = np.zeros(total, dtype=np.float32)
    bar = 8.0
    reps = int(math.ceil(duration / bar))
    for rep in range(reps):
        for start, freq, length in MELODY:
            t0 = rep * bar + start
            if t0 >= duration:
                break
            n = int(length * rate)
            i0 = int(t0 * rate)
            n = min(n, total - i0)
            if n <= 0:
                continue
            tt = np.arange(n) / rate
            envelope = np.minimum(1.0, tt * 30) * np.exp(-tt * 2.2)
            tone = 0.28 * np.sin(2 * np.pi * freq * tt)
            tone += 0.10 * np.sin(2 * np.pi * freq * 2 * tt)
            audio[i0:i0 + n] += (tone * envelope).astype(np.float32)
    bass_period = 1.0
    tt = np.arange(total) / rate
    bass = 0.10 * np.sin(2 * np.pi * 130.81 * tt) * (0.6 + 0.4 * np.sin(2 * np.pi * tt / bass_period))
    audio += bass.astype(np.float32)
    audio = np.clip(audio, -1.0, 1.0)
    fade = int(1.5 * rate)
    audio[:fade] *= np.linspace(0, 1, fade)
    audio[-fade:] *= np.linspace(1, 0, fade)
    return audio, rate


def write_music(path, duration):
    audio, rate = make_music(duration)
    pcm = (audio * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(pcm.tobytes())


def render(duration, fps, out_path, mute=False):
    frames_total = int(duration * fps)
    scale = duration / sum(d for _, d, _ in TIMELINE)
    events = []
    cursor = 0.0
    for name, dur, fn in TIMELINE:
        events.append((cursor, cursor + dur * scale, fn))
        cursor += dur * scale

    tmp = Path(tempfile.mkdtemp(prefix="kidsvideo-"))
    silent = tmp / "video.mp4"
    writer = imageio.get_writer(str(silent), fps=fps, codec="libx264", quality=8, macro_block_size=1)
    try:
        for frame_index in range(frames_total):
            t = frame_index / fps
            img = Image.new("RGB", (WIDTH, HEIGHT))
            draw = ImageDraw.Draw(img)
            for start, end, fn in events:
                if start <= t < end or (frame_index == frames_total - 1 and end == cursor):
                    local = min(max(t - start, 0.0), end - start)
                    fn(img, draw, local, end - start)
                    break
            writer.append_data(np.asarray(img))
    finally:
        writer.close()

    if mute:
        Path(out_path).write_bytes(silent.read_bytes())
    else:
        music = tmp / "music.wav"
        write_music(music, duration)
        subprocess.run(
            [get_ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(silent), "-i", str(music),
             "-c:v", "copy", "-c:a", "aac", "-shortest", str(out_path)],
            check=True,
        )
    return out_path


def main():
    parser = argparse.ArgumentParser(description="Render a one-minute animated kids video.")
    parser.add_argument("-o", "--output", default="kids_video.mp4")
    parser.add_argument("--duration", type=float, default=60.0)
    parser.add_argument("--fps", type=int, default=FPS)
    parser.add_argument("--mute", action="store_true", help="skip the background music")
    args = parser.parse_args()
    path = render(args.duration, args.fps, args.output, mute=args.mute)
    print(f"Wrote {path}")


if __name__ == "__main__":
    main()
