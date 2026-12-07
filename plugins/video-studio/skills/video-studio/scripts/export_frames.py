"""Export consecutive source frames and their presentation timestamps with FFmpeg."""

import argparse
import csv
import re
import shutil
import subprocess
import tempfile
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--first", type=int, default=0, help="zero-based first frame")
    parser.add_argument("--last", type=int, help="inclusive last frame, default through EOF")
    parser.add_argument("--out", required=True, type=Path, help="new output directory")
    args = parser.parse_args()
    if args.first < 0 or (args.last is not None and args.last < args.first):
        parser.error("expected 0 <= first <= last")
    if not args.source.is_file() or args.out.exists():
        parser.error("supply an existing video and a new output directory")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        parser.error("ffmpeg was not found on PATH")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    trim = f"trim=start_frame={args.first}"
    if args.last is not None:
        trim += f":end_frame={args.last + 1}"

    with tempfile.TemporaryDirectory(dir=args.out.parent) as temp:
        result_dir = Path(temp) / "frames"
        result_dir.mkdir()
        command = [
            ffmpeg, "-nostdin", "-hide_banner", "-nostats", "-loglevel", "info",
            "-copyts", "-i", str(args.source.resolve()), "-map", "0:V:0",
            "-vf", f"{trim},showinfo=checksum=0", "-fps_mode", "passthrough",
            "-start_number", str(args.first), str(result_dir / "%08d.png"),
        ]
        run = subprocess.run(command, stderr=subprocess.PIPE, encoding="utf-8", errors="replace")
        if run.returncode:
            raise SystemExit(run.stderr[-2000:])
        time_base = re.search(r"config in time_base:\s*(\d+/\d+)", run.stderr)
        records = re.findall(r"showinfo[^\n]*?\bn:\s*(\d+)\s+pts:\s*(-?\d+)\s+pts_time:\s*(\S+)", run.stderr)
        if not records or not time_base:
            raise SystemExit("No frames with presentation timestamps found in the requested range.")
        if args.last is not None and len(records) != args.last - args.first + 1:
            raise SystemExit(f"Range exceeds the source. Found {len(records)} frames from index {args.first}.")
        with (result_dir / "frames.tsv").open("w", newline="", encoding="utf-8") as manifest:
            writer = csv.writer(manifest, delimiter="\t")
            writer.writerow(("source_frame", "pts", "time_base", "source_seconds", "file"))
            for offset, (sequence, pts, seconds) in enumerate(records):
                index = args.first + offset
                name = f"{index:08d}.png"
                if int(sequence) != offset or not (result_dir / name).is_file():
                    raise SystemExit(f"Frame sequence mismatch at {index}.")
                writer.writerow((index, pts, time_base.group(1), seconds, name))
        result_dir.rename(args.out)
    print(f"Exported {len(records)} frames to {args.out}")


if __name__ == "__main__":
    main()
