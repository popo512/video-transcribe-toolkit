"""Tests for the offline parts of the toolkit (no Whisper model needed).

Run from the repo root:  python -m unittest discover -s tests -v
montage tests are skipped when ffmpeg or Pillow is missing.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import condense  # noqa: E402
import gen_transcript_html  # noqa: E402

SEGMENTS = [
    {"start": 0.0, "end": 4.0, "text": "hello world"},
    {"start": 30.0, "end": 35.0, "text": "second line"},
    {"start": 130.0, "end": 140.0, "text": "next block"},
    {"start": 135.0, "end": 140.0, "text": "   "},
    {"start": 400.0, "end": 410.0, "text": "<script>alert(1)</script> & done"},
]


class CondenseTests(unittest.TestCase):
    def test_groups_segments_into_blocks(self):
        lines = condense.condense(SEGMENTS, 120)
        self.assertEqual(lines, [
            "[0:00:00] hello world second line",
            "[0:02:00] next block",
            # blocks are aligned to multiples of the block size: 400 s falls in the block at 360 s
            "[0:06:00] <script>alert(1)</script> & done",
        ])

    def test_blank_segments_are_dropped(self):
        for line in condense.condense(SEGMENTS, 120):
            self.assertNotIn("   ", line)

    def test_empty_input(self):
        self.assertEqual(condense.condense([], 120), [])

    def test_hms(self):
        self.assertEqual(condense.hms(3725), "1:02:05")


class HtmlTests(unittest.TestCase):
    def test_youtube_links_and_escaping(self):
        page, n = gen_transcript_html.render(SEGMENTS, "A <b>title</b>", "abc123", "en")
        self.assertEqual(n, 4)  # the whitespace-only segment is skipped
        self.assertIn('href="https://youtu.be/abc123?t=130"', page)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt; &amp; done", page)
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertIn("A &lt;b&gt;title&lt;/b&gt;", page)

    def test_without_youtube_id_timestamps_are_plain(self):
        page, _ = gen_transcript_html.render(SEGMENTS, "t")
        self.assertNotIn("youtu.be", page)
        self.assertIn('<span class="ts">00:02:10</span>', page)

    def test_hostile_video_id_cannot_break_out_of_href(self):
        page, _ = gen_transcript_html.render(SEGMENTS, "t", 'x"><img src=x onerror=alert(1)>')
        self.assertNotIn('"><img', page)

    def test_cli_writes_file(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "transcript.json"), "w", encoding="utf-8") as f:
                json.dump(SEGMENTS, f)
            gen_transcript_html.main([d, "--title", "T"])
            self.assertTrue(os.path.exists(os.path.join(d, "transcript.html")))


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not installed")
class MontageTests(unittest.TestCase):
    def test_montage_builds_grid(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow not installed")
        import montage
        with tempfile.TemporaryDirectory() as d:
            video = os.path.join(d, "v.mp4")
            subprocess.run(
                ["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                 "testsrc=duration=4:size=320x180:rate=10", "-pix_fmt", "yuv420p", video],
                check=True)
            out = os.path.join(d, "m.jpg")
            montage.main([video, out, "--cols", "2", "--width", "200", "0", "1", "2"])
            with Image.open(out) as im:
                # 2 columns x 2 rows; each tile is 200 wide and about 113 + 26 (label bar) tall
                # (ffmpeg rounds the scaled frame height, so allow a pixel or two)
                self.assertEqual(im.width, 400)
                self.assertTrue(274 <= im.height <= 280, im.height)


if __name__ == "__main__":
    unittest.main()
