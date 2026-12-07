"""Make a silent side-by-side motion proof, reference left and candidate right."""

import argparse
import math
import shutil
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--reference-start", type=float, default=0, help="seconds into the reference")
    parser.add_argument("--candidate-start", type=float, default=0, help="seconds into the candidate")
    parser.add_argument("--duration", type=float, required=True, help="comparison length in seconds")
    parser.add_argument("--fps", type=Fraction, required=True, help="target comp rate, e.g. 25 or 30000/1001")
    parser.add_argument("--out", type=Path, required=True, help="new MP4 path")
    args = parser.parse_args()
    times = (args.reference_start, args.candidate_start, args.duration)
    if any(not math.isfinite(time) or time < 0 for time in times) or args.fps <= 0:
        parser.error("supply nonnegative finite times and a positive frame rate")
    if args.duration * args.fps < 1:
        parser.error("select at least one preview frame")
    if not all(file.is_file() for file in (args.reference, args.candidate)):
        parser.error("both input videos must exist")
    if args.out.exists() or args.out.suffix.lower() != ".mp4":
        parser.error("--out must be a new .mp4 file")
    if not all(shutil.which(tool) for tool in ("ffmpeg", "ffprobe")):
        parser.error("ffmpeg and ffprobe are required on PATH")

    # Match height while preserving display aspect ratio, including anamorphic inputs.
    panel = f"setpts=PTS-STARTPTS,fps={args.fps},scale=w='max(2,2*round(270*dar))':h=540,setsar=1"
    graph = f"[0:V:0]{panel}[left];[1:V:0]{panel}[right];[left][right]hstack=shortest=1[v]"
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as temp:
        stage = Path(temp) / "comparison.mp4"
        command = ["ffmpeg", "-nostdin", "-v", "error"]
        for source, start in ((args.reference, args.reference_start), (args.candidate, args.candidate_start)):
            command.extend(["-ss", str(start), "-t", str(args.duration), "-i", str(source.resolve())])
        command.extend([
            "-filter_complex", graph, "-map", "[v]", "-an", "-c:v", "libx264",
            "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(stage),
        ])
        subprocess.run(command, check=True)
        frame_count = subprocess.check_output([
            "ffprobe", "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream=nb_frames", "-of", "csv=p=0", str(stage),
        ], text=True).strip()
        min_frames = max(1, math.ceil(Fraction(str(args.duration)) * args.fps) - 1)
        if not frame_count.isdigit() or int(frame_count) < min_frames:
            raise SystemExit("Insufficient frames. Check both start times and the requested duration.")
        dest = args.out.open("xb")
        try:
            with dest, stage.open("rb") as src:
                shutil.copyfileobj(src, dest)
        except OSError:
            args.out.unlink(missing_ok=True)
            raise
    print(f"{args.out} ({frame_count} frames at {args.fps} fps; reference left, candidate right)")


if __name__ == "__main__":
    main()
