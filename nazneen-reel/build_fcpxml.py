#!/usr/bin/env python3
"""Build Nazneen_Intro_Reel.fcpxml (FCPXML 1.11, 1080x1920 @ 30fps).

The voiceover drives everything: VO pieces are re-spaced with intentional
pauses, captions are generated from word timestamps, and the music bed gets
volume keyframes that duck under speech and swell in the pauses.

Footage is read from clips.json (beat -> file path + source in-point). Beats
without a file become labelled gaps, so the project imports before the edit
is filled.  Run:  python3 build_fcpxml.py [clips.json] > Nazneen_Intro_Reel.fcpxml
"""
import json, os, sys
from fractions import Fraction as F
from xml.sax.saxutils import escape

FPS = 30
HOME = os.path.expanduser("~")
ROOT = os.path.join(HOME, "Desktop", "Nazneem")
VO_PATH = os.path.join(ROOT, "Voice Over", "Voice Over Clean.wav")
VO_DUR = 42.133333

def fr(t):  # snap seconds to the 30fps frame grid
    return F(round(t * FPS), FPS)

def ts(t):
    n = int(fr(float(t)) * FPS)
    return "0s" if n == 0 else f"{n}/{FPS}s"

# ---- 1. Voiceover pieces: (src_in, src_out, pause_after, note) -------------
HEAD = 0.50  # tea-pour + music hit before first word
VO_PIECES = [
    (0.62, 2.47, 0.45, "Hi, I'm Chef Nazneen."),
    (3.20, 6.78, 0.45, "For the past two and a half years… here in Jaipur."),
    (7.20, 12.97, 0.70, "When I started the café… with the world."),
    (13.72, 19.30, 1.10, "I was busy… process of building.  >> PIVOT swell"),
    (19.82, 21.76, 0.70, "But this time, I'm starting something new  >> beat drop"),
    (22.45, 22.78, 0.12, "and"),
    (23.10, 24.64, 0.75, "love to share it with all of you."),
    (25.58, 37.28, 1.00, "As for me… a little adventure.  >> personality list"),
    (38.38, 39.66, 2.40, "Welcome to my world.  >> payoff + CTA tail"),
]

def layout():
    out, t = [], fr(HEAD)
    for a, b, pause, note in VO_PIECES:
        a, b = fr(a), fr(b)
        out.append(dict(src=a, dur=b - a, off=t, note=note))
        t = t + (b - a) + fr(pause)
    return out, t

def src_to_tl(pieces, s):
    for p in pieces:
        if p["src"] <= fr(s) <= p["src"] + p["dur"]:
            return p["off"] + (fr(s) - p["src"])
    return None

# ---- 2. Captions (word timings from the VO transcript) --------------------
# (src_start, src_end, text, highlight-words)
CAPTIONS = [
    (0.72, 1.94, "Hi, I'm Chef", []),
    (1.94, 2.44, "Nazneen.", ["Nazneen."]),
    (3.28, 4.50, "For the past two and a half years,", ["two", "and", "a", "half", "years,"]),
    (4.50, 5.92, "I've been running a tea house", ["tea", "house"]),
    (5.92, 6.74, "here in Jaipur.", ["Jaipur."]),
    (7.24, 8.26, "When I started the café,", ["café,"]),
    (8.60, 10.82, "I never really thought about documenting", []),
    (10.82, 12.98, "the journey or sharing it with the world.", ["journey"]),
    (13.70, 15.56, "I was busy figuring out things,", []),
    (16.32, 17.48, "learning as I went", ["learning"]),
    (17.48, 19.26, "and enjoying the process of building.", ["building."]),
    (19.80, 20.50, "But this time,", []),
    (20.62, 21.76, "I'm starting something new", ["something", "new"]),
    (22.45, 24.64, "and I'd love to share it with all of you.", ["you."]),
    (25.58, 26.28, "As for me,", []),
    (26.62, 27.18, "I'm a chef,", ["chef,"]),
    (27.82, 28.36, "a foodie,", ["foodie,"]),
    (28.36, 29.64, "a fitness enthusiast.", ["fitness"]),
    (30.02, 31.56, "I also happen to love skiing,", ["skiing,"]),
    (32.20, 32.78, "mountaineering,", ["mountaineering,"]),
    (33.32, 35.14, "pretty much everything and anything", []),
    (35.14, 37.26, "that involves a little adventure.", ["adventure."]),
    (38.38, 39.66, "Welcome to my world.", ["world."]),
]

# ---- 3. Visual beats (timeline anchored to VO source words) ---------------
# beat id, VO source time the cut lands on, description of the shot wanted
BEATS = [
    ("hook_pour",      0.00, "Tea pour, hero macro (Tea House)"),
    ("intro_portrait", 1.80, "Nazneen smiling to camera, café behind (Tea House)"),
    ("cafe_wide",      4.90, "Café ambience wide / Jaipur arches (Tea House)"),
    ("jaipur_detail",  6.16, "Jaipur exterior or detail (Tea House)"),
    ("started_cafe",   7.38, "Early-days / working the counter (Tea House)"),
    ("prep_hands",     9.46, "Hands: masala, grinding, prep (Tea House)"),
    ("customers",     11.32, "Customers / serving moment (Tea House)"),
    ("busy_kitchen",  13.94, "Busy kitchen, movement (Tea House)"),
    ("learning",      16.32, "Notebook / recipe testing (Tea House)"),
    ("building",      17.86, "Nazneen tasting chai, satisfied (Tea House)"),
    ("pivot_new",     19.45, "PIVOT: R&D – new ingredients, ice-cream base (New Venture)"),
    ("rnd_taste",     21.10, "R&D tasting / first scoop (New Venture)"),
    ("share",         23.10, "Nazneen to camera, warm, inviting (New Venture)"),
    ("as_for_me",     25.58, "Portrait / transition into pillars"),
    ("chef",          26.98, "Cooking / plating (Chef)"),
    ("foodie",        27.82, "Eating / food close-up (Foodie)"),
    ("fitness",       28.70, "Gym / training (Fitness)"),
    ("skiing",        30.94, "Skiing action (Skiing)"),
    ("mountain",      32.20, "Mountaineering / summit (Mountaineering)"),
    ("adventure",     33.80, "Biggest adventure wide (Mountain)"),
    ("hero_close",    37.40, "Closing hero portrait – Welcome to my world (end)"),
]

PILLAR_LABELS = {"chef": "CHEF", "foodie": "FOODIE", "fitness": "TRAINING",
                 "skiing": "SKIING", "mountain": "MOUNTAINEERING"}

BASIC_TITLE = ".../Titles.localized/Bumper:Opener.localized/Basic Title.localized/Basic Title.moti"
CROSS_DISSOLVE = "FxPlug:4731E73A-8DAC-4113-9A30-AE85B1761265"

def text_title(i, off, dur, text, highlights, lane, y, size, name="Caption", role="titles.Captions"):
    words = text.split(" ")
    spans, styles = [], []
    for j, w in enumerate(words):
        sid = f"ts{i}_{j}"
        hl = w in highlights
        color = "0.957 0.651 0.157 1" if hl else "1 1 1 1"
        spans.append(f'<text-style ref="{sid}">{escape(w + (" " if j < len(words) - 1 else ""))}</text-style>')
        styles.append(f'<text-style-def id="{sid}"><text-style font="Poppins" fontSize="{size}" fontFace="{"ExtraBold" if hl else "Bold"}" '
                      f'fontColor="{color}" alignment="center" strokeColor="0 0 0 0.35" strokeWidth="-2" '
                      f'shadowColor="0 0 0 0.55" shadowOffset="4 315" shadowBlurRadius="6"/></text-style-def>')
    return (off, f'<title ref="r_title" lane="{lane}" offset="{{OFF}}" name="{escape(name)}: {escape(text)}" start="3600s" duration="{ts(dur)}" role="{role}">'
            f'<param name="Position" key="9999/999166631/999166633/1/100/101" value="0 {y}"/>'
            f'<param name="Alignment" key="9999/999166631/999166633/2/354/999169573/401" value="1 (Center)"/>'
            f'<text>{"".join(spans)}</text>{"".join(styles)}</title>')

def build(clips_cfg):
    pieces, vo_end = layout()
    total = vo_end
    beats = [(bid, (fr(0) if s == 0 else src_to_tl(pieces, s) or nearest(pieces, s)), d) for bid, s, d in BEATS]
    beats.append(("END", total, ""))

    assets, asset_ids, res = [], {}, []
    res.append('<format id="r_fmt" name="FFVideoFormat1080x1920p30" frameDuration="1/30s" width="1080" height="1920" colorSpace="1-1-1 (Rec. 709)"/>')
    res.append(f'<effect id="r_title" name="Basic Title" uid="{BASIC_TITLE}"/>')
    res.append(f'<effect id="r_xd" name="Cross Dissolve" uid="{CROSS_DISSOLVE}"/>')

    def asset(path, has_video, dur, name=None):
        if path in asset_ids:
            return asset_ids[path]
        aid = f"a{len(asset_ids) + 1}"
        asset_ids[path] = aid
        url = "file://" + path.replace(" ", "%20")
        res.append(f'<asset id="{aid}" name="{escape(name or os.path.basename(path))}" start="0s" duration="{ts(dur)}" '
                   f'hasVideo="{1 if has_video else 0}" hasAudio="1" audioSources="1" audioChannels="2" audioRate="48000"'
                   f'{" format=\"r_fmt\"" if has_video else ""}><media-rep kind="original-media" src="{escape(url)}"/></asset>')
        return aid

    vo_id = asset(VO_PATH, False, fr(VO_DUR), "Voice Over Clean")
    music = clips_cfg.get("_music")
    sfx = clips_cfg.get("_sfx", {})

    spine, conn, sp_meta = [], [], []
    # --- primary storyline: footage per beat (or labelled gap) ----------
    for (bid, start, desc), (_, nxt, _) in zip(beats, beats[1:]):
        dur = nxt - start
        c = clips_cfg.get(bid)
        sp_meta.append((bid, start, fr(c.get("in", 0)) if c and c.get("path") else F(3600), dur))
        if c and c.get("path"):
            aid = asset(c["path"], True, fr(c.get("asset_dur", 600)))
            vol = '<adjust-volume amount="-96dB"/>' if c.get("mute", True) else '<adjust-volume amount="-18dB"/>'
            spine.append(f'<asset-clip ref="{aid}" offset="{ts(start)}" name="{bid} – {escape(os.path.basename(c["path"]))}" '
                         f'start="{ts(c.get("in", 0))}" duration="{ts(dur)}" format="r_fmt" tcFormat="NDF" audioRole="effects.Natural Sound">'
                         f'<adjust-transform scale="{c.get("scale", "1 1")}" position="{c.get("pos", "0 0")}"/>{vol}__CONN_{bid}__</asset-clip>')
        else:
            spine.append(f'<gap name="PLACE: {escape(bid)} – {escape(desc)}" offset="{ts(start)}" start="3600s" duration="{ts(dur)}">__CONN_{bid}__</gap>')

    # connected items are attached to the first spine element (gap/clip 0)
    i = 0
    for p in pieces:  # Dialogue
        conn.append((p["off"], f'<asset-clip ref="{vo_id}" lane="-1" offset="{{OFF}}" name="VO – {escape(p["note"])}" '
                    f'start="{ts(p["src"])}" duration="{ts(p["dur"])}" audioRole="dialogue.Voiceover">'
                    f'<adjust-volume amount="0dB"/></asset-clip>'))
    for k, (a, b, text, hl) in enumerate(CAPTIONS):  # Titles
        off = src_to_tl(pieces, a) or nearest(pieces, a)
        end = src_to_tl(pieces, b) or nearest(pieces, b)
        nxt = (src_to_tl(pieces, CAPTIONS[k + 1][0]) or nearest(pieces, CAPTIONS[k + 1][0])) if k + 1 < len(CAPTIONS) else total
        end = min(max(end + fr(0.15), off + fr(0.5)), nxt)
        size = 96 if any(w.strip(",.") in ("Nazneen", "new", "world") for w in hl) else 72
        conn.append(text_title(k, off, end - off, text, hl, 1, -360, size))
    # pillar tags (the reference's pill labels) during the list section
    for bid, label in PILLAR_LABELS.items():
        b0 = next(x for x in beats if x[0] == bid)
        b1 = beats[beats.index(b0) + 1]
        conn.append(text_title(f"p_{bid}", b0[1], b1[1] - b0[1], label, [label], 2, 520, 56, name="Pillar", role="titles.Graphics"))
    # Big pivot card "Something New." + end card
    piv = next(x for x in beats if x[0] == "rnd_taste")[1]
    conn.append(text_title("piv", piv - fr(0.2), fr(2.4), "Something New.", ["Something"], 2, 420, 120, name="Pivot", role="titles.Graphics"))
    hero = next(x for x in beats if x[0] == "hero_close")[1]
    conn.append(text_title("cta", hero + fr(2.2), total - hero - fr(2.2), "Follow the journey →", ["journey"], 2, -560, 54, name="CTA", role="titles.Graphics"))

    # Music bed with ducking keyframes
    if music:
        mid = asset(music["path"], False, fr(music.get("dur", 180)))
        kf = duck_keyframes(pieces, total, music.get("bed_db", -12.0), music.get("duck_db", -24.0), shift=fr(music.get("in", 0)))
        conn.append((fr(0), f'<asset-clip ref="{mid}" lane="-2" offset="{{OFF}}" name="Music – {escape(os.path.basename(music["path"]))}" '
                    f'start="{ts(music.get("in", 0))}" duration="{ts(total)}" audioRole="music.Music">'
                    f'<adjust-volume><param name="amount"><fadeIn type="easeIn" duration="{ts(0.3)}"/><fadeOut type="easeOut" duration="{ts(1.5)}"/>'
                    f'<keyframeAnimation>{kf}</keyframeAnimation></param></adjust-volume></asset-clip>'))
    for name, (path, at, gain) in sfx.items():
        sid = asset(path, False, fr(30))
        t = beat_time(beats, at) if isinstance(at, str) else fr(at)
        conn.append((t, f'<asset-clip ref="{sid}" lane="-3" offset="{{OFF}}" name="SFX – {escape(name)}" start="0s" duration="{ts(2.0)}" '
                    f'audioRole="effects.SFX"><adjust-volume amount="{gain}dB"/></asset-clip>'))

    buckets = {m[0]: [] for m in sp_meta}
    for t, xml in sorted(conn, key=lambda x: x[0]):
        parent = max((m for m in sp_meta if m[1] <= t), key=lambda m: m[1])
        buckets[parent[0]].append(xml.replace("{OFF}", ts(parent[2] + (t - parent[1]))))
    spine = [x.replace(f"__CONN_{m[0]}__", "".join(buckets[m[0]])) for x, m in zip(spine, sp_meta)]

    return f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE fcpxml>
<fcpxml version="1.11">
  <resources>
    {chr(10).join("    " + r for r in res).strip()}
  </resources>
  <library>
    <event name="Nazneen Intro Reel">
      <project name="Nazneen_Intro_Reel">
        <sequence format="r_fmt" duration="{ts(total)}" tcStart="0s" tcFormat="NDF" audioLayout="stereo" audioRate="48k">
          <spine>
            {chr(10).join("            " + s for s in spine).strip()}
          </spine>
        </sequence>
      </project>
    </event>
  </library>
</fcpxml>
'''

def nearest(pieces, s):
    """Source time inside a removed/re-spaced pause -> same fraction of the new timeline pause."""
    s = fr(s)
    for p, q in zip(pieces, pieces[1:]):
        a, b = p["src"] + p["dur"], q["src"]
        if a <= s <= b:
            ta, tb = p["off"] + p["dur"], q["off"]
            return fr(float(ta + (tb - ta) * ((s - a) / (b - a))))
    return pieces[0]["off"] if s < pieces[0]["src"] else pieces[-1]["off"] + pieces[-1]["dur"]

def beat_time(beats, bid):
    return next(b[1] for b in beats if b[0] == bid)

def duck_keyframes(pieces, total, bed, duck, ramp=0.25, shift=F(0)):
    """Music sits at `bed` dB in pauses >0.6s and the intro/outro, `duck` dB under speech."""
    pts = [(fr(0), bed)]
    for p in pieces:
        a, b = p["off"], p["off"] + p["dur"]
        pts += [(max(a - fr(ramp), pts[-1][0] + fr(1 / 30)), pts[-1][1]), (a, duck), (b, duck)]
        nxt = next((q["off"] for q in pieces if q["off"] > a), total)
        if nxt - b > fr(0.6):  # breathing room → swell
            pts += [(b + fr(ramp), bed), (max(nxt - fr(ramp), b + fr(ramp) + fr(1 / 30)), bed)]
    pts.append((total, bed))
    clean = []
    for t, v in pts:
        if clean and t <= clean[-1][0]:
            continue
        clean.append((t, v))
    return "".join(f'<keyframe time="{ts(t + shift)}" value="{v}dB"/>' for t, v in clean)

if __name__ == "__main__":
    cfg = json.load(open(sys.argv[1])) if len(sys.argv) > 1 and os.path.exists(sys.argv[1]) else {}
    if "--plan" in sys.argv:
        pieces, total = layout()
        for p in pieces:
            print(f'{float(p["off"]):6.2f}–{float(p["off"] + p["dur"]):6.2f}  (src {float(p["src"]):5.2f})  {p["note"]}')
        print(f"TOTAL {float(total):.2f}s")
        for bid, s, d in BEATS:
            t = 0 if s == 0 else src_to_tl(pieces, s) or nearest(pieces, s)
            print(f"  cut @ {float(t):6.2f}  {bid:15s} {d}")
    else:
        sys.stdout.write(build(cfg))
