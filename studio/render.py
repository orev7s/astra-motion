#!/usr/bin/env python3
"""Render a still, one scene or a range of the example with local assets."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
SOURCES = ROOT / "src"
DEMO = ROOT.parent / "assets" / "build-me-a-world.mp4"
BOARD = json.loads((ROOT / "ledger.json").read_text())
FPS = BOARD["fps"]
FRAMES = BOARD["frames"]
KEYS = [s["id"] for s in BOARD["seams"]]
IN = [s["frame"] for s in BOARD["seams"]] + [FRAMES]
EDITABLE = (
    "prompt",
    "news",
    "all",
    "eye",
    "planet",
    "gemini",
    "sky",
    "claude",
    "history",
    "xai",
    "inside",
    "twist",
    "credit",
)


def parse():
    cli = argparse.ArgumentParser(description=__doc__)
    target = cli.add_mutually_exclusive_group(required=True)
    target.add_argument("--list", action="store_true", help="Show scene IDs and ranges, then quit")
    target.add_argument("--scene", choices=KEYS, help="Render one named scene to MP4")
    target.add_argument(
        "--range",
        nargs=2,
        dest="span",
        type=int,
        metavar=("START", "STOP"),
        help="Render [START, STOP) to MP4. STOP is exclusive",
    )
    target.add_argument("--frame", type=int, help="Render a single zero-based frame to PNG")
    cli.add_argument("-o", "--out", type=Path, help="New .png or .mp4 file")
    cli.add_argument(
        "--pages",
        nargs="+",
        type=Path,
        metavar="IMAGE",
        help="1–8 PNG or JPEGs for the loop, title and terrain",
    )
    cli.add_argument(
        "--eye", type=Path, help="Replace the demo eye shot with a local close-up still"
    )
    cli.add_argument(
        "--word", help="Retype the window sculpture with a short uppercase word containing a hole"
    )
    cli.add_argument(
        "--text",
        action="append",
        default=[],
        metavar="ID=WORDS",
        help="Repeat to replace short lines. IDs: " + ", ".join(EDITABLE),
    )
    audio = cli.add_mutually_exclusive_group()
    audio.add_argument(
        "--demo-audio",
        action="store_true",
        help="Match the corresponding excerpt of the included demo",
    )
    audio.add_argument(
        "--audio", type=Path, help="Use a local WAV starting at the first exported frame"
    )
    args = cli.parse_args()
    if args.list:
        for i, k in enumerate(KEYS):
            print(f"{k:11}  {IN[i]:3} .. {IN[i + 1] - 1:3}   {IN[i + 1] - IN[i]:2} frames")
        cli.exit()
    if args.scene:
        i = KEYS.index(args.scene)
        args.span = IN[i : i + 2]
    if args.frame is not None:
        args.span = (args.frame, args.frame + 1)
        if args.audio or args.demo_audio:
            cli.error("A still image has no sound")
    first, last = args.span
    if not 0 <= first < last <= FRAMES:
        cli.error(f"Choose frames between 0 and {FRAMES - 1} inclusive")
    ext = ".png" if args.frame is not None else ".mp4"
    if not args.out or args.out.suffix.lower() != ext:
        cli.error("Set --out to a new " + ext + " path")
    if os.path.lexists(args.out):
        cli.error(f"Will not overwrite {args.out}")
    if args.pages and len(args.pages) > 8:
        cli.error("Give up to eight --pages")
    if args.audio and (not args.audio.is_file() or args.audio.suffix.lower() != ".wav"):
        cli.error("--audio expects a local WAV file")
    if args.demo_audio and not DEMO.is_file():
        cli.error(f"Missing demo at {DEMO}")
    args.labels = {}
    for pair in args.text:
        key, _, value = pair.partition("=")
        if key not in EDITABLE or not value.strip() or "\n" in value or len(value) > 80:
            cli.error("Use --text ID='short line' with an editable ID. See --help")
        args.labels[key] = value
    if "eye" in args.labels and not args.eye:
        cli.error("Supply --eye with a replacement image to change this composited shot")
    return args


def movie(args, render, out):
    first, stop = args.span
    frames = stop - first
    samples = round(48000 * frames / FPS)
    command = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-n",
        "-f",
        "rawvideo",
        "-s",
        "1920x1080",
        "-pixel_format",
        "rgb24",
        "-framerate",
        str(FPS),
        "-i",
        "pipe:0",
    ]
    if args.audio or args.demo_audio:
        start = round(48000 * first / FPS) if args.demo_audio else 0
        source = DEMO if args.demo_audio else args.audio.resolve()
        command += [
            "-protocol_whitelist",
            "file",
            "-format_whitelist",
            "mov,mp4,m4a,3gp,3g2,mj2" if args.demo_audio else "wav",
            "-i",
            str(source),
        ]
    else:
        start = 0
        command += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
    command += [
        "-map",
        "0:v",
        "-map",
        "1:a:0",
        "-map_metadata",
        "-1",
        "-map_chapters",
        "-1",
        "-af",
        f"aresample=48000,atrim=start_sample={start}:end_sample={start + samples},asetpts=N/SR/TB,apad=whole_len={samples}",
        "-vf",
        "scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p,setsar=1",
        "-color_primaries",
        "bt709",
        "-colorspace",
        "bt709",
        "-color_trc",
        "bt709",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "15",
        "-threads",
        "2",
        "-c:a",
        "aac",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-b:a",
        "256k",
        "-movie_timescale",
        "48000",
        "-movflags",
        "+faststart",
        str(out),
    ]
    proc = subprocess.Popen(command, stdin=subprocess.PIPE)
    try:
        for i in range(first, stop):
            image = render(i)
            if image.shape != (1080, 1920, 3) or str(image.dtype) != "uint8":
                raise ValueError(f"Bad image at frame {i}")
            proc.stdin.write(image.tobytes())
            if i == first or i == stop - 1 or (i - first + 1) % 24 == 0:
                print(f"Rendered {i - first + 1} / {frames}", flush=True)
    finally:
        try:
            proc.stdin.close()
        finally:
            status = proc.wait()
    if status:
        raise RuntimeError(f"FFmpeg exited {status}")
    sys.path.insert(0, str(ROOT.parent / "scripts"))
    from cut import verify

    count, _, summary = verify(out, None, [])
    if count != frames:
        raise ValueError(f"Expected {frames} frames, decoded {count}")
    print(summary)


def main():
    args = parse()
    sys.path.insert(0, str(SOURCES))
    from base import imwrite
    from edit import render
    from customize import apply

    apply(args)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
        result = Path(tmp) / ("frame.png" if args.frame is not None else "shot.mp4")
        if args.frame is not None:
            if not imwrite(result, render(args.frame)):
                raise OSError("PNG encoding failed")
        else:
            movie(args, render, result)
        args.out.touch(exist_ok=False)
        result.replace(args.out)
    print(args.out)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, ImportError) as error:
        sys.exit(f"Render failed. {error}")
