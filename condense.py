#!/usr/bin/env python3
"""Print transcript.json as one line per N-second block, for skimming.

Usage:
    python condense.py WORKDIR [--block-seconds 120]

Reads WORKDIR/transcript.json (made by transcribe.py) and prints lines like
    [0:02:00] text of every segment that started in that block ...
"""
import argparse
import json


def hms(seconds):
    s = int(seconds)
    return f"{s // 3600}:{(s % 3600) // 60:02d}:{s % 60:02d}"


def condense(segments, block):
    """Group segments into blocks of about `block` seconds; return one string per block."""
    lines, cur, buf = [], 0, []
    for seg in segments:
        if seg["start"] >= cur + block and buf:
            lines.append(f"[{hms(cur)}] " + " ".join(buf))
            buf = []
            cur = (int(seg["start"]) // block) * block
        text = seg["text"].strip()
        if text:
            buf.append(text)
    if buf:
        lines.append(f"[{hms(cur)}] " + " ".join(buf))
    return lines


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("workdir")
    ap.add_argument("--block-seconds", type=int, default=120)
    args = ap.parse_args(argv)
    if args.block_seconds < 1:
        ap.error("--block-seconds must be at least 1")
    with open(f"{args.workdir}/transcript.json", encoding="utf-8") as f:
        segments = json.load(f)
    for line in condense(segments, args.block_seconds):
        print(line)


if __name__ == "__main__":
    main()
