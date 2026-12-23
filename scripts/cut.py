#!/usr/bin/env python3
"""Assemble a local short on a frame grid, verify the encode and inspect its cuts."""

import argparse
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

RATE = 48000
FF = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-n"]
# Restrict every input, including files that look like playlists or URLs in disguise.
LOCAL = [
    "-protocol_whitelist",
    "file",
    "-format_whitelist",
    "mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,wav,aiff,flac,ogg,mp3,aac,image2",
]
IMAGE = ["-f", "image2", "-pattern_type", "none"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run(args):
    p = subprocess.run(args, capture_output=True, text=True, errors="replace")
    if p.returncode or p.stderr.strip():
        raise ValueError(f"{args[0]} failed. {p.stderr.strip() or p.returncode}")
    return p.stdout


def fields(obj, allowed, where):
    require(isinstance(obj, dict), f"{where} must be an object")
    extra = set(obj).difference(allowed.split())
    require(not extra, f"{where} has unknown fields {', '.join(sorted(extra))}")


def integer(value, name, minimum=0):
    require(
        type(value) is int and (minimum is None or value >= minimum),
        f"Invalid {name} {value!r} (integer required)",
    )
    return value


def plan(path):
    spec = json.loads(path.read_text(encoding="utf-8"))
    fields(spec, "width height fps shots audio", "Edit")
    for key in ("width", "height"):
        require(integer(spec.get(key), key, 2) % 2 == 0, f"{key} must be even")
    integer(spec.get("fps"), "fps", 1)
    shots = spec.get("shots")
    require(isinstance(shots, list) and shots, "Supply at least one shot")
    require(isinstance(spec.get("audio", []), list), "audio must be a list")
    cuts = [0]
    for i, shot in enumerate(shots):
        fields(shot, "src frames in_frame fit", f"Shot {i}")
        require(shot.get("fit", "cover") in ("cover", "contain"), f"Invalid shot {i} fit")
        integer(shot.get("in_frame", 0), "in_frame")
        cuts.append(cuts[-1] + integer(shot.get("frames"), f"shot {i} frames", 1))
    for i, cue in enumerate(spec.get("audio", [])):
        fields(cue, "src at_frame hit_seconds gain_db", f"Cue {i}")
        integer(cue.get("at_frame", 0), "at_frame", None)
        for key in ("hit_seconds", "gain_db"):
            v = cue.get(key, 0)
            require(type(v) in (float, int) and math.isfinite(v), f"Invalid cue {i} {key}")
        require(cue.get("hit_seconds", 0) >= 0, "hit_seconds must be nonnegative")
    return spec, cuts


def local(name, root):
    require(isinstance(name, str) and name, "Every shot and cue needs a local src")
    require(
        not re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", name) or Path(name).drive,
        f"Local files only ({name})",
    )
    path = (root / name).resolve(strict=True)
    require(path.is_file(), f"Expected a file at {path}")
    return path


@lru_cache(maxsize=128)
def probe(path, still=False, decode=False):
    entries = (
        "stream=codec_type,codec_name,duration,start_time,time_base,avg_frame_rate,"
        "width,height,pix_fmt,channels,sample_rate:stream_disposition=attached_pic"
    )
    if decode:
        entries += ":frame=media_type,best_effort_timestamp,nb_samples"
    return json.loads(
        run(
            [
                "ffprobe",
                "-v",
                "error",
                "-threads",
                "1",
                *LOCAL,
                *(IMAGE if still else []),
                "-show_entries",
                entries,
                "-of",
                "json",
                path,
            ]
        )
    )


def filter_graph(path, spec, total_frames):
    w, h, fps = (spec[k] for k in ("width", "height", "fps"))
    total = round(RATE * total_frames / fps)
    args = [*FF, "-filter_complex_threads", "2"]
    chains = []
    video = ""
    audio = "[bed]"
    index = 0

    def add(item, stream):
        nonlocal index
        src = local(item.get("src"), path.parent)
        still = src.suffix.lower() in (".png", ".jpeg", ".jpg")
        tracks = probe(src, still).get("streams", [])
        tracks = [
            t
            for t in tracks
            if t["codec_type"] == stream and not t.get("disposition", {}).get("attached_pic")
        ]
        require(tracks, f"No usable {stream} stream in {src}")
        args.extend([*LOCAL, "-threads", "1"])
        if still:
            args.extend([*IMAGE, "-framerate", str(fps)])
        args.extend(["-i", src])
        index += 1
        return index - 1, still, float(tracks[0].get("duration", 0))

    for shot in spec["shots"]:
        i, still, duration = add(shot, "video")
        first, count = shot.get("in_frame", 0), shot["frames"]
        last = first + count
        if still:
            require(first == 0, "Omit in_frame on stills")
            timing = f"tpad=stop_mode=clone:stop={count - 1}"
        else:
            available = math.floor((duration + 0.000001) * fps + 0.5)
            require(
                not duration or last <= available,
                f"Shot {i} needs {last} frames but has about {available}",
            )
            timing = f"setpts=PTS-STARTPTS,fps={fps},trim=start_frame={first}:end_frame={last}"
        cover = shot.get("fit", "cover") == "cover"
        # Work in display aspect ratio so anamorphic footage keeps its shape.
        bound = "max" if cover else "min"
        width = f"'max(2,2*round({bound}({w},{h}*dar)/2))'"
        height = f"'max(2,2*round({bound}({h},{w}/dar)/2))'"
        size = f"crop={w}:{h}" if cover else f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2"
        chains.append(
            f"[{i}:V:0]{timing},setpts=PTS-STARTPTS,"
            f"scale={width}:{height}:flags=lanczos:out_range=tv:out_color_matrix=bt709,"
            f"{size},setsar=1,format=yuv420p[v{i}]"
        )
        video += f"[v{i}]"

    chains.append(f"{video}concat=n={index}:v=1:a=0,settb=1/{fps},setpts=N[v]")
    # A finite silent bed fixes runtime, including edits with no sound cues.
    chains.append(f"anullsrc=r={RATE}:cl=stereo,atrim=end_sample={total}[bed]")
    cues = spec.get("audio", [])
    for cue in cues:
        i, _, duration = add(cue, "audio")
        hit = cue.get("hit_seconds", 0)
        start = round(cue.get("at_frame", 0) * RATE / fps) - round(hit * RATE)
        require(not duration or hit < duration, f"Hit past end of {cue['src']}")
        require(
            start < total and (not duration or start + round(duration * RATE) > 0),
            f"Cue outside timeline ({cue['src']})",
        )
        chains.append(
            f"[{i}:a:0]aresample={RATE},aformat=sample_fmts=fltp:channel_layouts=stereo,"
            f"atrim=start_sample={max(0, -start)}:end_sample={total - start},"
            f"asetpts=N/SR/TB,volume={cue.get('gain_db', 0)}dB,"
            f"adelay={max(0, start)}S:all=1[a{i}]"
        )
        audio += f"[a{i}]"
    chains.append(
        f"{audio}amix=inputs={len(cues) + 1}:duration=first:normalize=0,"
        f"alimiter=limit=0.84:level=0:latency=1,atrim=end_sample={total}[a]"
    )
    return [
        *args,
        "-filter_complex",
        ";".join(chains),
        "-map",
        "[v]",
        "-map",
        "[a]",
        "-map_metadata",
        "-1",
        "-map_chapters",
        "-1",
        "-r",
        str(fps),
        "-fps_mode",
        "cfr",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-crf",
        "16",
        "-colorspace",
        "bt709",
        "-color_trc",
        "bt709",
        "-color_primaries",
        "bt709",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movie_timescale",
        str(RATE),
        "-movflags",
        "+faststart",
    ]


def verify(path, spec, cuts):
    info = probe(path, decode=True)
    tracks = info.get("streams", [])
    video = [s for s in tracks if s["codec_type"] == "video"]
    audio = [s for s in tracks if s["codec_type"] == "audio"]
    require(len(video) == len(audio) == 1, "Expected one video and one audio stream")
    v, a = video[0], audio[0]
    require(v["codec_name"] == "h264" and v["pix_fmt"] == "yuv420p", "Expected H.264 yuv420p")
    require(
        (a["codec_name"], a["channels"], a["sample_rate"]) == ("aac", 2, str(RATE)),
        "Expected 48 kHz stereo AAC",
    )
    samples = sum(f["nb_samples"] for f in info["frames"] if f["media_type"] == "audio")
    require(samples, "No decodable audio")
    pts = [f["best_effort_timestamp"] for f in info["frames"] if f["media_type"] == "video"]
    count = len(pts)
    fps = Fraction(v["avg_frame_rate"])
    require(count and fps > 0 and fps.denominator == 1, "Expected an integral frame rate")
    fps = int(fps)
    tick = Fraction(v["time_base"]) * fps
    require(all(t * tick == i for i, t in enumerate(pts)), "Video is not CFR starting at zero")
    # An AAC decoder can return padding through the end of one final packet.
    require(
        abs(float(a["start_time"])) < 1 / RATE
        and abs(samples - round(count * RATE / fps)) <= 1024
        and abs(float(a["duration"]) - count / fps) <= 1024 / RATE,
        "Audio timing mismatch",
    )
    w, h = v["width"], v["height"]
    if spec:
        require(
            (w, h, fps) == (spec["width"], spec["height"], spec["fps"]),
            "Dimensions or frame rate differ from the edit",
        )
        require(count == cuts[-1], f"Expected {cuts[-1]} frames but decoded {count}")
    units = "frame" if count == 1 else "frames"
    return (
        count,
        fps,
        f"{w}×{h} · {count} {units} at {fps} fps · {count / fps:.3f}s · stereo 48 kHz",
    )


def sheet(path, dest, frames, fps):
    select = "+".join(f"eq(n,{f})" for f in frames)
    cols = min(4, len(frames))
    rows = math.ceil(len(frames) / cols)
    graph = (
        f"select='{select}',scale=384:384:force_original_aspect_ratio=decrease:"
        "force_divisible_by=2,setsar=1,format=rgb24"
    )
    if " drawtext " in run(["ffmpeg", "-v", "error", "-filters"]):
        graph += (
            ",pad=iw:ih+24:0:0:color=0x171719,"
            rf"drawtext=text='f %{{eif\:round(t*{fps})\:d}}':fontsize=14:"
            "fontcolor=white:x=8:y=h-19"
        )
    graph += f",tile={cols}x{rows}:nb_frames={len(frames)}:padding=3:margin=3:color=0x101010"
    run(
        [
            *FF,
            *LOCAL,
            "-threads",
            "1",
            "-i",
            path,
            "-vf",
            graph,
            "-frames:v",
            "1",
            "-threads",
            "1",
            "-update",
            "1",
            dest,
        ]
    )
    require(dest.is_file(), "No contact sheet produced")
    print("Sheet frames", *frames)


def destination(path, ext):
    require(path.suffix.lower() == ext, f"Expected a {ext} destination")
    require(not os.path.lexists(path), f"Will not overwrite {path}")
    path.parent.mkdir(parents=True, exist_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    render = modes.add_parser("render", help="Assemble an edit and verify the MP4")
    inspect = modes.add_parser("inspect", help="Decode and verify an existing MP4")
    render.add_argument("edit", type=Path)
    inspect.add_argument("--edit", type=Path, help="Compare against this timeline")
    for cmd in (render, inspect):
        cmd.add_argument("mp4", type=Path)
        cmd.add_argument("--sheet", type=Path, help="Write a contact sheet as PNG")
        cmd.add_argument("--frames", type=int, nargs="+", help="Extra zero-based frames to inspect")
    args = parser.parse_args()
    require(not args.frames or args.sheet, "--frames requires --sheet")
    spec, cuts = plan(args.edit) if args.edit else (None, [])
    if args.frames and cuts:
        require(
            min(args.frames) >= 0 and max(args.frames) < cuts[-1],
            f"Frames must be 0 to {cuts[-1] - 1}",
        )
    if args.sheet:
        destination(args.sheet, ".png")
    if args.mode == "render":
        destination(args.mp4, ".mp4")
        command = filter_graph(args.edit, spec, cuts[-1])
        with tempfile.TemporaryDirectory(dir=args.mp4.parent) as tmp:
            out = Path(tmp) / "render.mp4"
            run([*command, out])
            count, fps, status = verify(out, spec, cuts)
            args.mp4.touch(exist_ok=False)  # Reserve the name even on filesystems without links.
            out.replace(args.mp4)
    else:
        count, fps, status = verify(local(str(args.mp4), Path.cwd()), spec, cuts)
    print(f"{args.mp4} · {status}")
    if args.sheet:
        points = set(args.frames or [])
        points.update([0, count - 1])
        if cuts:
            for start, end in zip(cuts, cuts[1:]):
                points.update([start, (start + end) // 2, end - 1])
        elif not args.frames:
            points.update(i * count // 4 for i in (1, 2, 3))
        require(min(points) >= 0 and max(points) < count, f"Frames must be 0 to {count - 1}")
        sheet(args.mp4.resolve(), args.sheet.resolve(), sorted(points), fps)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, ArithmeticError) as error:
        sys.exit(f"cut: {error}")
