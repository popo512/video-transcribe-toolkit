#!/usr/bin/env python3
"""Turn transcript.json into one searchable HTML page with clickable timestamps.

Usage:
    python gen_transcript_html.py WORKDIR --title "Lecture 3" [--youtube-id ID]
                                  [--lang en] [-o transcript.html]

With --youtube-id, every timestamp links to that second of the YouTube video.
Without it, timestamps are plain text. The page is a single self-contained file
with a live search box.
"""
import argparse
import html
import json
import sys

TEMPLATE = """<!doctype html>
<html lang="@@LANG@@"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>@@TITLE@@</title>
<style>
  :root { --ink:#1a1a1a; --mut:#8a8a8a; --line:#eee; --accent:#4f46e5; --bg:#fbfbfa; }
  * { box-sizing:border-box; }
  body { font:16px/1.6 -apple-system,Segoe UI,Roboto,sans-serif; color:var(--ink); background:var(--bg); margin:0; }
  .wrap { max-width:820px; margin:0 auto; padding:40px 24px 80px; }
  h1 { font-size:24px; margin:0 0 4px; }
  .sub { color:var(--mut); margin:0 0 16px; }
  .search { position:sticky; top:0; background:var(--bg); padding:12px 0; border-bottom:1px solid var(--line); }
  .search input { width:100%; padding:10px 12px; font-size:15px; border:1px solid #ddd; border-radius:8px; }
  .seg { display:flex; gap:12px; padding:5px 0; border-bottom:1px solid var(--line); }
  .seg.hide { display:none; }
  .ts { flex:0 0 72px; color:var(--accent); text-decoration:none; font-variant-numeric:tabular-nums; font-size:13px; padding-top:2px; }
  a.ts:hover { text-decoration:underline; }
  .tx { flex:1; }
  mark { background:#ffe58a; }
</style></head>
<body><div class="wrap">
<h1>@@TITLE@@</h1>
<p class="sub">@@COUNT@@ segments. Machine transcript: names and technical terms may be wrong.</p>
<div class="search"><input id="q" placeholder="Search the transcript..."></div>
<div id="list">
@@ROWS@@
</div>
<script>
var q=document.getElementById('q'), segs=[].slice.call(document.querySelectorAll('.seg'));
q.addEventListener('input',function(){
  var v=q.value.trim().toLowerCase();
  segs.forEach(function(s){
    var tx=s.querySelector('.tx'), t=tx.textContent;
    if(!v){ s.classList.remove('hide'); tx.textContent=t; return; }
    var i=t.toLowerCase().indexOf(v);
    if(i<0){ s.classList.add('hide'); return; }
    s.classList.remove('hide');
    tx.textContent='';
    var pos=0;
    while(i>=0){
      tx.appendChild(document.createTextNode(t.slice(pos,i)));
      var m=document.createElement('mark'); m.textContent=t.slice(i,i+v.length); tx.appendChild(m);
      pos=i+v.length; i=t.toLowerCase().indexOf(v,pos);
    }
    tx.appendChild(document.createTextNode(t.slice(pos)));
  });
});
</script>
</div></body></html>
"""


def hms(seconds):
    s = int(seconds)
    return f"{s // 3600:02d}:{(s % 3600) // 60:02d}:{s % 60:02d}"


def build_rows(segments, youtube_id=None):
    rows = []
    for seg in segments:
        text = seg["text"].strip()
        if not text:
            continue
        sec = int(seg["start"])
        if youtube_id:
            url = html.escape(f"https://youtu.be/{youtube_id}?t={sec}", quote=True)
            stamp = f'<a class="ts" href="{url}">{hms(sec)}</a>'
        else:
            stamp = f'<span class="ts">{hms(sec)}</span>'
        rows.append(f'<div class="seg">{stamp}<span class="tx">{html.escape(text)}</span></div>')
    return rows


def render(segments, title, youtube_id=None, lang="en"):
    rows = build_rows(segments, youtube_id)
    page = (TEMPLATE
            .replace("@@LANG@@", html.escape(lang, quote=True))
            .replace("@@TITLE@@", html.escape(title))
            .replace("@@COUNT@@", str(len(rows)))
            .replace("@@ROWS@@", "\n".join(rows)))
    return page, len(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("workdir")
    ap.add_argument("--title", required=True)
    ap.add_argument("--youtube-id")
    ap.add_argument("--lang", default="en", help="value of the html lang attribute")
    ap.add_argument("-o", "--output", help="default: WORKDIR/transcript.html")
    args = ap.parse_args(argv)

    with open(f"{args.workdir}/transcript.json", encoding="utf-8") as f:
        segments = json.load(f)
    out = args.output or f"{args.workdir}/transcript.html"
    page, n = render(segments, args.title, args.youtube_id, args.lang)
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"[done] wrote {out} ({n} segments)", file=sys.stderr)


if __name__ == "__main__":
    main()
