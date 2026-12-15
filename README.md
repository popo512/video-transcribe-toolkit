# video-transcribe-toolkit

Four small Python scripts for working with long recordings (lectures, meetings, workshops):

| Script | What it does |
|---|---|
| `transcribe.py` | Transcribes an audio file with [faster-whisper](https://github.com/SYSTRAN/faster-whisper), in resumable 15-minute chunks so a long file never has to fit in memory. |
| `condense.py` | Prints the transcript as one line per N-second block, for quick skimming. |
| `gen_transcript_html.py` | Builds a single self-contained HTML page with a search box and clickable timestamps (optionally linking to the same second on YouTube). |
| `montage.py` | Grabs frames from a video at the timestamps you give and tiles them into one labelled image, to check what was on screen at several moments at once. |

The scripts are plain files with no package to install. Each one has `--help`.

## Requirements

- Python 3
- [ffmpeg](https://ffmpeg.org/) on your `PATH`
- `pip install -r requirements.txt` (faster-whisper and Pillow)

Tested on macOS with Python 3.13.18, faster-whisper 1.2.1, Pillow 12.2.0 and ffmpeg 9.0.2. Other versions are untested.

`transcribe.py` tries the GPU first and falls back to CPU (int8) if CUDA is not available. The model (`large-v3` by default) is downloaded by faster-whisper on first use.

## Example

```bash
# 1. pull the audio out of a video
ffmpeg -i talk.mp4 -vn -c:a aac work/audio.m4a

# 2. transcribe (--language is optional; omit it to auto-detect)
python transcribe.py work --language en

# 3. skim it in 2-minute blocks
python condense.py work --block-seconds 120

# 4. or build a searchable page; timestamps link to YouTube if you pass the video id
python gen_transcript_html.py work --title "Talk, 2026-12-01" --youtube-id VIDEO_ID

# 5. check what was on screen at a few moments
python montage.py talk.mp4 frames.jpg --cols 3 60 300 900 1500
```

If `transcribe.py` is interrupted, run the same command again: finished chunks (`part_NNN.json`) are skipped.

## Known limits

- Audio is cut into fixed-length chunks, so a word that straddles a chunk boundary can come out split or garbled (in a 7-second test with 4-second chunks, one word was transcribed as "sec-" and "Consentence"). With the default 15-minute chunks there is one such boundary every 15 minutes, so check the text around those marks, or raise `--chunk-seconds` if you have the memory.
- Timestamps in the transcript come from Whisper and are approximate.
- Whisper makes mistakes on names and technical terms. The HTML page says so, and you should proofread anything you plan to quote.
- Only the offline parts (`condense`, `gen_transcript_html`, `montage`) have automated tests. `transcribe.py` was checked by hand on a short synthetic clip, not in CI.

## Tests

```bash
python -m unittest discover -s tests -v
```

`montage` tests need ffmpeg and Pillow and are skipped otherwise. No Whisper model is needed.

## License

MIT, see [LICENSE](LICENSE).
