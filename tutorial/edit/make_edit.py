#!/usr/bin/env python3
"""Render the full tutorial from edl.py: one encode per segment with captions burned in, then concat.
Usage: python3 make_edit.py [outdir]   (needs ffmpeg with libass and the Inter font)"""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from edl import EDL
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT + "/seg", exist_ok=True)
HEAD = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter Display SemiBold,46,&H00FFFFFF,&H00FFFFFF,&H00000000,&H40101010,0,0,0,0,100,100,0,0,3,14,0,2,60,60,46,1
Style: Badge,Inter Display Bold,34,&H0000C8FF,&H00FFFFFF,&H00000000,&H40101010,0,0,0,0,100,100,0,0,3,10,0,9,40,40,30,1
Style: Title,Inter Display Bold,92,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,80,80,0,1
Style: Sub,Inter Display Medium,42,&H00D0D0D0,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,8,80,80,600,1
Style: Accent,Inter Display Bold,42,&H0000A5FF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,2,80,80,600,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
def ts(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"
def esc(s): return s.replace("\n", "\\N").replace("{", "(").replace("}", ")")
def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: print(r.stderr[-2000:]); raise SystemExit(cmd)
COMMON = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-r", "30", "-an"]
timeline, t, chapter, n = [], 0.0, "", 0
only = os.environ.get("ONLY")  # render a single segment index for testing
for item in EDL:
    if item[0] == "chapter":
        chapter = item[1]; timeline.append({"chapter": chapter, "start": round(t, 2)}); continue
    seg = f"{OUT}/seg/{n:03d}.mp4"; ass = f"{OUT}/seg/{n:03d}.ass"
    if item[0] == "card":
        _, dur, title, sub = item
        ev = [f"Dialogue: 0,{ts(0)},{ts(dur)},Title,,0,0,0,,{{\\fad(300,300)}}{esc(title)}",
              f"Dialogue: 0,{ts(0.3)},{ts(dur)},Sub,,0,0,0,,{{\\fad(300,300)}}{esc(sub)}"]
        open(ass, "w").write(HEAD + "\n".join(ev) + "\n")
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c=0x0f1216:s=1920x1080:r=30:d={dur}",
               "-vf", f"subtitles={ass}"] + COMMON + [seg]
        entry = {"n": n, "start": round(t, 2), "end": round(t + dur, 2), "card": title, "sub": sub}
        t += dur
    else:
        src, a, b, sp, caps = item
        dur = (b - a) / sp
        ev = []
        for c0, c1, text in caps:
            ev.append(f"Dialogue: 0,{ts((c0 - a) / sp)},{ts((c1 - a) / sp)},Cap,,0,0,0,,{esc(text)}")
        if sp != 1:
            ev.append(f"Dialogue: 0,{ts(0)},{ts(dur)},Badge,,0,0,0,,{sp:g}x speed")
        open(ass, "w").write(HEAD + "\n".join(ev) + "\n")
        vf = f"setpts=(PTS-STARTPTS)/{sp},fps=30,subtitles={ass}"
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-ss", str(a), "-t", str(b - a), "-i", src, "-vf", vf] + COMMON + [seg]
        entry = {"n": n, "start": round(t, 2), "end": round(t + dur, 2), "src": os.path.basename(src), "in": a, "out": b,
                 "speed": sp, "captions": [[round(t + (c0 - a) / sp, 2), round(t + (c1 - a) / sp, 2), x] for c0, c1, x in caps]}
        t += dur
    entry["chapter"] = chapter
    timeline.append(entry)
    if only is None or int(only) == n:
        if not (os.path.exists(seg) and os.environ.get("KEEP")):
            print(f"seg {n:03d} {entry.get('src', 'card')} -> {entry['start']:.1f}s", flush=True); run(cmd)
    n += 1
json.dump(timeline, open(f"{OUT}/timeline.json", "w"), indent=1)
if only is None:
    with open(f"{OUT}/concat.txt", "w") as f:
        for i in range(n): f.write(f"file 'seg/{i:03d}.mp4'\n")
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{OUT}/concat.txt",
         "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-shortest", "-c:v", "copy", "-c:a", "aac", "-b:a", "96k",
         "-movflags", "+faststart", f"{OUT}/tutorial_no_voice.mp4"])
    print("done", t)
