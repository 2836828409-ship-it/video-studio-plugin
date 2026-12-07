# /// script
# requires-python = ">=3.11"
# dependencies = ["Pillow>=10,<14"]
# ///
"""Compare display-referred PNG crops at native resolution without scoring similarity."""

import argparse
import io
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw


def crop_frame(path, xy, size):
    with path.open("rb") as source:
        header = source.read(25)
        if header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR" or header[24:25] != b"\x08":
            raise ValueError(f"{path}: supply an 8-bit display PNG")
        source.seek(0)
        with Image.open(source) as image:
            return opaque_crop(image, path, xy, size)


def opaque_crop(image, path, xy, size):
    x, y = xy
    w, h = size
    if min(x, y) < 0 or x + w > image.width or y + h > image.height:
        raise ValueError(f"{path}: crop extends outside the frame")
    crop = image.convert("RGBA").crop((x, y, x + w, y + h))
    if crop.getchannel("A").getextrema()[0] != 255:
        raise ValueError(f"{path}: composite on the intended background first")
    return crop.convert("RGB"), image.size


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--region", nargs=4, type=int, required=True, metavar=("X", "Y", "W", "H"))
    parser.add_argument("--reference-xy", nargs=2, type=int, metavar=("X", "Y"),
                        help="matching reference origin if subject placement differs")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    x, y, width, height = args.region
    if min(width, height) <= 0 or args.out.suffix.lower() != ".png":
        parser.error("supply a positive crop size and a new PNG output path")
    try:
        ref, _ = crop_frame(args.reference, args.reference_xy or (x, y), (width, height))
        before, before_size = crop_frame(args.before, (x, y), (width, height))
        after, after_size = crop_frame(args.after, (x, y), (width, height))
        if before_size != after_size:
            raise ValueError("before and after renders must have matching frame dimensions")
        difference = ImageChops.difference(before, after)
        max_delta = max(high for low, high in difference.getextrema())
        panels = (("Reference", ref), ("Before", before), ("After", after),
                  ("Change x4", difference.point([min(255, i * 4) for i in range(256)] * 3)))
        cell = max(width, 80)
        sheet = Image.new("RGB", (4 * cell + 12, height + 24), (32, 32, 32))
        draw = ImageDraw.Draw(sheet)
        for i, (label, crop) in enumerate(panels):
            left = i * (cell + 4)
            draw.text((left + 2, 4), label, fill="white")
            sheet.paste(crop, (left, 24))
        data = io.BytesIO()
        sheet.save(data, format="PNG")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("xb") as dest:
            dest.write(data.getbuffer())
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    print(f"Before/after maximum 8-bit channel change in this crop: {max_delta}/255")


if __name__ == "__main__":
    main()
