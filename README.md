# kids-video-generator

Generates a one-minute animated kids video (1280x720, 30 fps, MP4 with background music) using only Python — no system ffmpeg required.

## Scenes

| Time | Scene |
|------|-------|
| 0:00–0:10 | Sunny intro with smiling sun, drifting clouds, "Happy Sunny Day!" title |
| 0:10–0:22 | Little duckling swims across a pond, quacking speech bubble |
| 0:22–0:36 | Little Lou, a toddler with a bouncy hair curl, jumps and waves next to a bouncing ball, flowers swaying |
| 0:36–0:47 | Smiling balloons float up over the hills |
| 0:47–0:55 | Rainbow grows over the hills with twinkling stars |
| 0:55–1:00 | Smiling sun outro, "The End!" |

The soundtrack is a synthesized pentatonic melody (C major pentatonic) with a soft bass line, generated with numpy and muxed in as AAC audio.

## Usage

```bash
pip install -r requirements.txt
python generate_video.py                 # writes kids_video.mp4 (60 s)
python generate_video.py -o my_video.mp4 # custom output path
python generate_video.py --duration 30   # shorter render (scenes scale down)
python generate_video.py --mute          # video only, no music
```

## Customization

Everything lives in `generate_video.py`:

- `TIMELINE` — scene order and durations; scenes scale to fit `--duration`.
- Scene functions (`scene_intro`, `scene_duck`, `scene_kid`, ...) — each draws one frame with Pillow; edit shapes, colors, and text freely. `draw_kid` renders the toddler character (squash-and-stretch bounce, blinking eyes, waving hand).
- `MELODY` — note events as `(start_seconds_within_bar, frequency_hz, length_seconds)`; bars are 8 s and loop for the whole video.
- `WIDTH`, `HEIGHT`, `FPS` — output format.
