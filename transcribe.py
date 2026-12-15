#!/usr/bin/env python3
"""Transcribe a long audio file with faster-whisper, in resumable chunks.

Usage:
    python transcribe.py WORKDIR [--audio FILE] [--model large-v3]
                         [--language vi] [--threads 6] [--chunk-seconds 900]

WORKDIR holds all working files. The audio defaults to WORKDIR/audio.m4a
(extract it from a video with: ffmpeg -i video.mp4 -vn -c:a aac audio.m4a).

The audio is cut into chunks so only one chunk is in memory at a time.
Output:
    WORKDIR/chunks/chunk_NNN.<ext>   audio chunks
    WORKDIR/part_NNN.json            one file per chunk; reruns skip finished chunks
    WORKDIR/transcript.json          all segments: [{"start", "end", "text"}, ...]
"""
import argparse
import glob
import json
import os
import subprocess
import sys


def split_audio(audio, chunk_dir, chunk_seconds):
    """Cut `audio` into chunk_NNN files (stream copy, no re-encode). Skips if chunks exist."""
    ext = os.path.splitext(audio)[1] or ".m4a"
    os.makedirs(chunk_dir, exist_ok=True)
    pattern = os.path.join(chunk_dir, "chunk_%03d" + ext)
    existing = sorted(glob.glob(os.path.join(chunk_dir, "chunk_*" + ext)))
    if not existing:
        print(f"[seg] splitting into {chunk_seconds}s chunks...", flush=True)
        subprocess.run(
            ["ffmpeg", "-y", "-i", audio, "-f", "segment",
             "-segment_time", str(chunk_seconds), "-c", "copy", pattern],
            check=True, stderr=subprocess.DEVNULL)
    chunks = sorted(glob.glob(os.path.join(chunk_dir, "chunk_*" + ext)))
    print(f"[seg] {len(chunks)} chunks", flush=True)
    return chunks


def load_model(name, threads):
    """Try CUDA first; fall back to CPU int8 when CUDA libraries are missing."""
    from faster_whisper import WhisperModel
    try:
        model = WhisperModel(name, device="cuda", compute_type="float16")
        print(f"[asr] {name} on cuda/float16", flush=True)
    except Exception as e:  # no CUDA, or missing cuBLAS/cuDNN
        print(f"[asr] cuda unavailable ({type(e).__name__}), using cpu/int8", flush=True)
        model = WhisperModel(name, device="cpu", compute_type="int8", cpu_threads=threads)
    return model


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("workdir")
    ap.add_argument("--audio", help="audio file (default: WORKDIR/audio.m4a)")
    ap.add_argument("--model", default=os.environ.get("FW_MODEL", "large-v3"),
                    help="faster-whisper model name (default: $FW_MODEL or large-v3)")
    ap.add_argument("--language", default=None,
                    help="language code such as vi or en (default: auto-detect per chunk)")
    ap.add_argument("--threads", type=int, default=6, help="CPU threads when running on CPU")
    ap.add_argument("--chunk-seconds", type=int, default=900)
    args = ap.parse_args(argv)

    workdir = args.workdir
    audio = args.audio or os.path.join(workdir, "audio.m4a")
    if not os.path.exists(audio):
        sys.exit(f"audio not found: {audio}")

    chunks = split_audio(audio, os.path.join(workdir, "chunks"), args.chunk_seconds)
    if not chunks:
        sys.exit("ffmpeg produced no chunks")
    model = load_model(args.model, args.threads)

    for i, chunk in enumerate(chunks):
        part = os.path.join(workdir, f"part_{i:03d}.json")
        if os.path.exists(part):
            print(f"[skip] part {i} exists", flush=True)
            continue
        print(f"[asr] chunk {i} ...", flush=True)
        segs, _info = model.transcribe(chunk, language=args.language,
                                       beam_size=2, vad_filter=True)
        offset = i * args.chunk_seconds
        out = [{"start": round(s.start + offset, 1), "end": round(s.end + offset, 1),
                "text": s.text.strip()} for s in segs]
        with open(part, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False)
        print(f"[asr] chunk {i} done: {len(out)} segments", flush=True)

    allsegs = []
    for i in range(len(chunks)):
        with open(os.path.join(workdir, f"part_{i:03d}.json"), encoding="utf-8") as f:
            allsegs.extend(json.load(f))
    with open(os.path.join(workdir, "transcript.json"), "w", encoding="utf-8") as f:
        json.dump(allsegs, f, ensure_ascii=False)
    print(f"[done] {workdir}: {len(allsegs)} segments total", flush=True)


if __name__ == "__main__":
    main()
