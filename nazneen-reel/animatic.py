#!/usr/bin/env python3
"""Render a timing animatic (1080x1920, 30fps) from the same edit data as build_fcpxml.py.

- Voiceover re-spaced exactly as in the FCPXML.
- Kinetic captions (ASS) with saffron keywords, pillar tags, "Something New." card, CTA.
- Each footage slot is a coloured card naming the shot it needs (bucket colour), with a
  reference-frame thumbnail where one exists.  Swap cards for real clips via clips.json.

Usage: python3 animatic.py VO.wav OUT.mp4 [reference.mov] [clips.json]
"""
import json, os, subprocess, sys, tempfile
import build_fcpxml as B

VO, OUT = sys.argv[1], sys.argv[2]
REF = sys.argv[3] if len(sys.argv) > 3 else None
CLIPS = json.load(open(sys.argv[4])) if len(sys.argv) > 4 else {}
W, H, FPS = 1080, 1920, 30
tmp = tempfile.mkdtemp(prefix="anim_")

pieces, total = B.layout()
beats = [(bid, (B.fr(0) if s == 0 else B.src_to_tl(pieces, s) or B.nearest(pieces, s)), d) for bid, s, d in B.BEATS]
beats.append(("END", total, ""))

BUCKET = {"Tea House": "0x5a2e1e", "New Venture": "0x2f4a3a", "Chef": "0x6b3b1f", "Foodie": "0x7a4a12",
          "Fitness": "0x2b2b33", "Skiing": "0x2a4660", "Mountaineering": "0x3b4a5a", "Mountain": "0x3b4a5a"}
REF_T = {"hook_pour": 0.6, "intro_portrait": 2.4, "cafe_wide": 4.6, "jaipur_detail": 6.6, "started_cafe": 7.3,
         "prep_hands": 8.6, "customers": 11.2, "busy_kitchen": 13.0, "learning": 10.1, "building": 12.4,
         "pivot_new": 16.6, "rnd_taste": 23.8, "share": 21.6, "as_for_me": 28.1, "chef": 22.8, "foodie": 23.9,
         "fitness": 24.7, "skiing": 25.7, "mountain": 26.9, "adventure": 27.6, "hero_close": 30.5}

def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

def esc(t):
    return t.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’").replace("%", "\\%")

# ---- 1. re-spaced voiceover --------------------------------------------------
parts, labels = [], []
for i, p in enumerate(pieces):
    a, d, off = float(p["src"]), float(p["dur"]), float(p["off"])
    ms = int(round(off * 1000))
    parts.append(f"[0:a]atrim={a}:{a + d},asetpts=PTS-STARTPTS,afade=t=in:d=0.015,afade=t=out:st={d - 0.02}:d=0.02,"
                 f"volume=9dB,adelay={ms}|{ms}[v{i}]")
    labels.append(f"[v{i}]")
fc = ";".join(parts) + f";{''.join(labels)}amix=inputs={len(labels)}:normalize=0,alimiter=limit=0.89,apad=whole_dur={float(total)}[vo]"
vo_wav = os.path.join(tmp, "vo.wav")
run(["ffmpeg", "-y", "-i", VO, "-filter_complex", fc, "-map", "[vo]", "-ar", "48000", "-ac", "2", vo_wav])

# ---- 2. footage-slot cards ---------------------------------------------------
segs = []
for (bid, start, desc), (_, nxt, _) in zip(beats, beats[1:]):
    dur = float(nxt - start)
    seg = os.path.join(tmp, f"{bid}.mp4")
    c = CLIPS.get(bid)
    if c and c.get("path") and os.path.exists(c["path"]):
        run(["ffmpeg", "-y", "-ss", str(c.get("in", 0)), "-t", f"{dur:.4f}", "-i", c["path"], "-vf",
             f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},setsar=1", "-an",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", seg])
    else:
        bucket = desc[desc.rfind("(") + 1:-1] if "(" in desc else ""
        col = BUCKET.get(bucket, "0x3a3a3a")
        title = desc.split(" (")[0]
        vf = [f"drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='{esc(bid.upper())}':"
              f"x=(w-tw)/2:y=150:fontsize=44:fontcolor=white@0.85",
              f"drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='{esc(title[:46])}':"
              f"x=(w-tw)/2:y=215:fontsize=34:fontcolor=white@0.7",
              f"drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='{esc(bucket.upper() or 'TRANSITION')}  ·  {dur:.2f}s':"
              f"x=(w-tw)/2:y=265:fontsize=28:fontcolor=0xF4A628"]
        if REF and bid in REF_T:
            fl = (f"[1:v]scale=780:-2,format=yuv420p,eq=brightness=-0.05[t];[0:v][t]overlay=(W-w)/2:320,"
                  + ",".join(vf) + ",drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:"
                  "text='temp ref frame':x=(w-tw)/2:y=320+730:fontsize=24:fontcolor=white@0.5")
            thumb = os.path.join(tmp, f"{bid}.png")
            run(["ffmpeg", "-y", "-ss", str(REF_T[bid]), "-i", REF, "-vf", "crop=iw:ih*0.56:0:0", "-frames:v", "1", thumb])
            fl = fl.replace("overlay=(W-w)/2:320", "overlay=(W-w)/2:320:shortest=1")
            run(["ffmpeg", "-y", "-f", "lavfi", "-i", f"color=c={col}:s={W}x{H}:r={FPS}:d={dur + 1:.4f}",
                 "-loop", "1", "-framerate", str(FPS), "-i", thumb, "-filter_complex", fl,
                 "-frames:v", str(round(dur * FPS)), "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", seg])
        else:
            run(["ffmpeg", "-y", "-f", "lavfi", "-i", f"color=c={col}:s={W}x{H}:r={FPS}:d={dur + 1:.4f}", "-vf", ",".join(vf),
                 "-frames:v", str(round(dur * FPS)), "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", seg])
    segs.append(seg)
lst = os.path.join(tmp, "list.txt")
open(lst, "w").write("".join(f"file '{s}'\n" for s in segs))
pic = os.path.join(tmp, "pic.mp4")
run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", pic])

# ---- 3. captions + graphics as ASS ------------------------------------------
def at(t):
    t = float(t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

SAFFRON = r"{\c&H28A6F4&}"
WHITE = r"{\c&HFFFFFF&}"
ass = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 0", "",
       "[V4+ Styles]",
       "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
       "Style: Cap,Inter ExtraBold,74,&H00FFFFFF,&H00FFFFFF,&H64000000,&H8C000000,-1,0,0,0,100,100,0,0,1,3,4,2,140,180,560,1",
       "Style: Big,Inter Display Black,112,&H00FFFFFF,&H00FFFFFF,&H64000000,&H8C000000,-1,0,0,0,100,100,0,0,1,3,4,2,120,160,560,1",
       "Style: Pill,Inter ExtraBold,46,&H00222222,&H00222222,&H00FFFFFF,&H00F0F6FB,-1,0,0,0,100,100,3,0,3,18,0,8,0,0,330,1",
       "Style: Card,Inter Display Black,128,&H002A2AC8,&H002A2AC8,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,6,5,60,60,0,1",
       "Style: CTA,Inter ExtraBold,52,&H00111111,&H00111111,&H0028A6F4,&H0028A6F4,-1,0,0,0,100,100,1,0,3,22,0,2,0,0,420,1",
       "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
for k, (a, b, text, hl) in enumerate(B.CAPTIONS):
    off = B.src_to_tl(pieces, a) or B.nearest(pieces, a)
    end = B.src_to_tl(pieces, b) or B.nearest(pieces, b)
    nxt = (B.src_to_tl(pieces, B.CAPTIONS[k + 1][0]) or B.nearest(pieces, B.CAPTIONS[k + 1][0])) if k + 1 < len(B.CAPTIONS) else total
    end = min(max(end + B.fr(0.15), off + B.fr(0.5)), nxt)
    big = any(w.strip(",.") in ("Nazneen", "new", "world") for w in hl)
    words = "".join((SAFFRON if w in hl else WHITE) + w + " " for w in text.split(" ")).strip()
    pop = r"{\fad(60,80)\fscx86\fscy86\t(0,140,\fscx100\fscy100)}"
    ass.append(f"Dialogue: 2,{at(off)},{at(end)},{'Big' if big else 'Cap'},,0,0,0,,{pop}{words}")
for bid, label in B.PILLAR_LABELS.items():
    b0 = next(x for x in beats if x[0] == bid); b1 = beats[beats.index(b0) + 1]
    ass.append(f"Dialogue: 1,{at(b0[1])},{at(b1[1])},Pill,,0,0,0,,{{\\fad(80,60)}}★ {label}")
piv = next(x for x in beats if x[0] == "rnd_taste")[1]
ass.append(f"Dialogue: 1,{at(piv - B.fr(0.2))},{at(piv + B.fr(2.2))},Card,,0,0,0,,"
           r"{\fad(100,150)\fscx70\fscy70\t(0,220,\fscx100\fscy100)\pos(540,520)}Something {\c&H222222&}New.")
hero = next(x for x in beats if x[0] == "hero_close")[1]
ass.append(f"Dialogue: 1,{at(hero + B.fr(2.2))},{at(total)},CTA,,0,0,0,,{{\\fad(150,0)}}  Follow the journey →  ")
assf = os.path.join(tmp, "caps.ass")
open(assf, "w").write("\n".join(ass) + "\n")

# ---- 4. mux ------------------------------------------------------------------
run(["ffmpeg", "-y", "-i", pic, "-i", vo_wav, "-vf", f"subtitles={assf}", "-map", "0:v", "-map", "1:a",
     "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
     "-shortest", "-movflags", "+faststart", OUT])
print("wrote", OUT, f"{float(total):.2f}s")
