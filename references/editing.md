# Assemble and inspect a short

Run these commands from the skill folder with Python 3.9+ and FFmpeg 6+ on your path. The script uses the Python standard library, `ffmpeg` with `libx264` and AAC, and `ffprobe`.

```sh
python3 scripts/cut.py render references/remix.json edit.mp4 --sheet edit.png
python3 scripts/cut.py inspect edit.mp4 --edit references/remix.json \
  --sheet detail.png --frames 136 211 277 281 320 365
```

[The sample timeline](remix.json) rebuilds the 438-frame demo in seven editable sections. Its soundtrack stays continuous across the cuts. To test a replacement shot, keep its `frames` count, change `src` and reset `in_frame` to zero. Render to fresh filenames each time. The tool refuses overwrites.

## Make your own timeline

Save a UTF-8 JSON file alongside your media. Paths in the JSON are relative to that file. Output paths are relative to your working directory.

```json
{
  "width": 1920, "height": 1080, "fps": 24,
  "shots": [
    {"src": "launch.mp4", "in_frame": 8, "frames": 48},
    {"src": "hold.png", "frames": 12, "fit": "contain"}
  ],
  "audio": [
    {"src": "score.wav", "gain_db": -6},
    {"src": "impact.wav", "at_frame": 48, "hit_seconds": 0.125, "gain_db": -3}
  ]
}
```

- **Picture** uses even dimensions and a positive integer frame rate. Each shot starts where the previous one ends. The first shot above uses frames 8 through 55 after conversion to 24 fps. Bake any camera move or transition into the shots. Use local SDR video such as MP4 or MOV, or a flattened PNG or JPEG still.
- **Framing** defaults to `cover`, a centered crop. Use `contain` for the whole picture with black padding.
- **Sound** comes only from `audio`. Omit it for silent stereo. Each cue takes the first audio stream of a local recording or video. `gain_db`, `at_frame` and `hit_seconds` default to zero. Measure the impact inside the recording. Here the hit is 125 ms into the file, so playback starts on frame 45 and the impact lands on frame 48. Cues can overlap and extend past either edge of the edit. The mix trims at the edges and uses a lookahead limiter.

## Check the result

Both commands decode the MP4 and check frame timestamps, H.264 picture, stereo 48 kHz AAC and track lengths. Passing an edit also checks dimensions, frame count and rate. With `--sheet`, the PNG shows the first, middle and last frame of every shot plus any requested frames, in timeline order. The terminal prints the indices even when FFmpeg lacks `drawtext`.

Open the sheet. Check both sides of each cut for a jump in position, color or scale. Watch at full speed and listen for early clicks, missing tails and a score that masks the hit. Render and check a new version after each fix.
