#!/usr/bin/env python3
"""Build a labelled contact sheet from a video at the given timestamps.

Usage:
    python montage.py VIDEO OUT.jpg --cols 3 SECONDS [SECONDS ...]

Grabs one frame at each timestamp (needs ffmpeg), scales it to --width pixels,
labels it with h:mm:ss and the raw second count, and tiles the frames into one
image. Handy for checking which slide is on screen at several moments at once.
"""
import argparse
import io
import subprocess
import sys

from PIL import Image, ImageDraw


def hms(s):
    return f"{s // 3600}:{(s % 3600) // 60:02d}:{s % 60:02d}"


def grab_frame(video, t, width):
    """Return the frame at second `t` as an RGB image; a grey placeholder if ffmpeg got nothing."""
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", str(t), "-i", video, "-frames:v", "1",
         "-vf", f"scale={width}:-1", "-f", "image2pipe", "-vcodec", "png", "-"],
        capture_output=True)
    if p.stdout:
        return Image.open(io.BytesIO(p.stdout)).convert("RGB")
    return Image.new("RGB", (width, int(width * 9 / 16)), (40, 40, 40))


def labelled(frame, t):
    bar = Image.new("RGB", (frame.width, 26), (0, 0, 0))
    ImageDraw.Draw(bar).text((6, 6), f"{hms(t)}  ({t}s)", fill=(0, 255, 120))
    tile = Image.new("RGB", (frame.width, frame.height + 26), (0, 0, 0))
    tile.paste(bar, (0, 0))
    tile.paste(frame, (0, 26))
    return tile


def build_grid(tiles, cols):
    tw = tiles[0].width
    th = max(t.height for t in tiles)
    rows = (len(tiles) + cols - 1) // cols
    grid = Image.new("RGB", (tw * cols, th * rows), (20, 20, 20))
    for i, tile in enumerate(tiles):
        r, c = divmod(i, cols)
        grid.paste(tile, (c * tw, r * th))
    return grid


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("video")
    ap.add_argument("out")
    ap.add_argument("--cols", type=int, default=3)
    ap.add_argument("--width", type=int, default=520, help="width of each frame in pixels")
    ap.add_argument("seconds", nargs="+", type=int)
    args = ap.parse_args(argv)
    if args.cols < 1:
        ap.error("--cols must be at least 1")

    tiles = [labelled(grab_frame(args.video, t, args.width), t) for t in args.seconds]
    grid = build_grid(tiles, args.cols)
    grid.save(args.out, quality=80)
    print(f"[montage] {args.out}  {len(tiles)} frames  {grid.width}x{grid.height}",
          file=sys.stderr)


if __name__ == "__main__":
    main()
