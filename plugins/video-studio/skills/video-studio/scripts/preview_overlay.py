"""Preview an independent overlay on a plate, with the original on the left."""

import argparse
import json
import math
import shutil
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path


def probe(*options):
    command = ["ffprobe", "-v", "error", *map(str, options), "-of", "json"]
    return json.loads(subprocess.check_output(command))


def inspect_media(path):
    data = probe("-select_streams", "V:0", "-show_streams", "-show_format", path)
    if not data.get("streams"):
        raise ValueError(f"No video stream in {path}")
    stream = data["streams"][0]
    sar = stream.get("sample_aspect_ratio", "1:1")
    aspect = Fraction(stream["width"], stream["height"])
    if sar not in ("N/A", "0:1"):
        aspect *= Fraction(sar.replace(":", "/"))
    for item in stream.get("side_data_list", []):
        if abs(item.get("rotation", 0)) % 180 == 90:
            aspect = 1 / aspect
            break
    fmt = data["format"]["format_name"]
    still = fmt.endswith("_pipe") or fmt == "image2"
    return aspect, still


def fit(aspect, width, height):
    w = min(width, height * aspect)
    return max(2, 2 * round(w / 2)), max(2, 2 * round(w / aspect / 2))


def has_transparency(path, start, fps, frames, still):
    # Palette PNGs and RGBA video can contain a fully opaque alpha plane.
    # Measure decoded alpha before padding introduces transparent pixels.
    graph = ("format=rgba,alphaextract,scale=in_range=full:out_range=full,"
             "format=yuv444p,signalstats,metadata=print:key=lavfi.signalstats.YMIN:file=-")
    if not still:
        graph = f"setpts=PTS-STARTPTS,fps={fps}," + graph
    output = subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-ss", str(start), "-i", str(path),
        "-map", "0:V:0", "-vf", graph, "-frames:v", str(1 if still else frames),
        "-an", "-f", "null", "-",
    ], text=True)
    return any(float(line.split("=")[1]) < 255 for line in output.splitlines()
               if line.startswith("lavfi.signalstats.YMIN="))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plate", type=Path)
    parser.add_argument("element", type=Path)
    parser.add_argument("--mode", choices=["alpha", "screen", "add"], required=True)
    parser.add_argument("--plate-start", type=float, default=0)
    parser.add_argument("--element-start", type=float, default=0)
    parser.add_argument("--fps", type=Fraction, required=True)
    parser.add_argument("--frames", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.frames < 1 or args.fps <= 0:
        parser.error("frames and fps must be positive")
    if not all(math.isfinite(t) and t >= 0 for t in (args.plate_start, args.element_start)):
        parser.error("start times must be finite, nonnegative seconds")
    if args.out.exists() or args.out.suffix.lower() != ".mp4":
        parser.error("use a new .mp4 output path")
    if not all(path.is_file() for path in (args.plate, args.element)):
        parser.error("both input files must exist")
    if not all(shutil.which(name) for name in ("ffmpeg", "ffprobe")):
        parser.error("place ffmpeg and ffprobe on PATH")

    command = ["ffmpeg", "-nostdin", "-v", "error"]
    aspects = []
    for path, start in ((args.plate, args.plate_start), (args.element, args.element_start)):
        aspect, still = inspect_media(path)
        aspects.append(aspect)
        if still:
            if start:
                parser.error(f"start time must be zero for a still: {path}")
            command.extend(["-loop", "1", "-framerate", str(args.fps)])
        else:
            command.extend(["-ss", str(start)])
        command.extend(["-i", str(path.resolve())])

    if args.mode == "alpha" and not has_transparency(
        args.element, args.element_start, args.fps, args.frames, still
    ):
        parser.error("no transparent pixels in the selected element frames; for black-backed light use screen or add")

    w, h = fit(aspects[0], 640, 540)
    ew, eh = fit(aspects[1], w, h)
    clock = f"setpts=PTS-STARTPTS,fps={args.fps}"
    alpha = args.mode == "alpha"
    element_format = "rgba" if alpha else "gbrp"
    graph = [
        f"[0:V:0]{clock},scale={w}:{h},setsar=1,format=gbrp,split[original][base]",
        f"[1:V:0]{clock},scale={ew}:{eh},setsar=1,format={element_format},"
        f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=black@0[element]",
    ]
    if alpha:
        graph.append("[base][element]overlay=alpha=straight:format=rgb:shortest=1[mix]")
    else:
        blend = "screen" if args.mode == "screen" else "addition"
        graph.append(f"[base][element]blend=all_mode={blend}:shortest=1[mix]")
    graph.append("[original][mix]hstack=shortest=1,format=yuv420p[out]")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as temp:
        preview = Path(temp) / "preview.mp4"
        subprocess.run(command + [
            "-filter_complex", ";".join(graph), "-map", "[out]", "-an",
            "-frames:v", str(args.frames), "-c:v", "libx264", "-crf", "16",
            "-movflags", "+faststart", str(preview),
        ], check=True)
        streams = probe("-show_entries", "stream=nb_frames", preview)["streams"]
        if not streams or int(streams[0].get("nb_frames", 0)) != args.frames:
            parser.error("inputs do not cover the requested frame range")
        with preview.open("rb") as src, args.out.open("xb") as dest:
            try:
                shutil.copyfileobj(src, dest)
            except OSError:
                dest.close()
                args.out.unlink(missing_ok=True)
                raise
    print(f"{args.out} ({args.frames} frames at {args.fps} fps, {args.mode})")


if __name__ == "__main__":
    main()
