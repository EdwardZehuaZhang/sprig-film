# Builds the Sprig dry-run film: index.html plus one scene per shot in
# compositions/. Timings, voice lines and captions all live here, so a change
# to the cut is one edit and one re-run:  python3 build.py
#
# Shot list: the "Sprig: the 3 minute film" plan (S01 to S15, 3:00).

import json, re, html, subprocess, os
from pathlib import Path

# final: Edward reads the script live over the film, with his lines as captions to read along (28 Oct).
# live: the same with no captions. voiced: the ElevenLabs voiceover and captions of the first draft.
MODE = os.environ.get("SPRIG_MODE", "final")
# hybrid: the AI voice through S12, then Edward speaks the rest live from "So, does it work?" (29 Oct).
VOICED = MODE in ("voiced", "hybrid")

# Cues that follow the narrator in the voiced cut (word times from the read, plus its 0.4 s lead).
EVEN_AT = 8.6 if VOICED else 10.2           # S03 "Even friends and memories"
SAY_A, SAY_B, Q_AT = (9.4, 12.6, 15.6) if MODE == "voiced" else (6.6, 8.3, 12.1)   # S14

ROOT = Path(__file__).parent
COMP = ROOT / "compositions"
COMP.mkdir(exist_ok=True)

def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(ROOT / p)]).decode())

# Shot lengths. The tutor found parts slow, so S06 to S15 were cut down (22 Oct): the film runs
# about 2:43 and leaves 20 to 30 s of the 3 minutes for Edward to open or close live.
# 28 Oct: more time to read S03's figures, S04 rebuilt in three beats, gentler cuts in S09 and
# S12, the throw demo in S11, and a thank-you card (S16).
LENGTHS = [("s01", 8), ("s02", 12), ("s03", 20), ("s04", 16), ("s05", 10), ("s06", 8), ("s07", 15), ("s08", 8),
           ("s09", 16), ("s10", 10), ("s11", 9), ("s12", 10), ("s13", 8), ("s14", 15), ("s15", 8), ("s16", 4.5)]
if MODE == "voiced":   # the read S14 needs room for its two big lines (29 Oct)
    LENGTHS = [(sid, 18.5 if sid == "s14" else l) for sid, l in LENGTHS]
SHOTS, _t = [], 0
for _s, _l in LENGTHS:
    SHOTS.append((_s, _t, _l)); _t += _l
TOTAL = _t
START = {s: a for s, a, _ in SHOTS}

# Voice lines (ElevenLabs via Magnific, voice "Desmond Emmett Hartley"), placed a beat into their shot.
VO = {
    "s02": (0.4, "This is Ines. She plays football every week, keeps her friends close, and likes a quiet day alone. Those days are getting harder to find."),
    "s03": (0.4, "I asked her what a good life looks like, and she gave me six answers. Being online all the time helps two of them, meeting people and making memories. It quietly works against three."),
    "s04": (0.6, "Thirty years from now it gets louder. Your phone knows you're sad before your friends do. Everything is saved, so nothing is worth keeping. And going quiet starts to look like a warning."),
    "s05": (0.6, "So I took the oldest thing on her bed and gave it a job."),
    "s06": (0.6, "This is Sprig. He lives on her laptop like a pet, and his only job is to get her off it."),
    "s07": (0.5, "When she's been working for a while, he drags in a focus timer. She picks how long, or says not now. Then he takes the card away and leaves her alone."),
    "s08": (0.4, "When time's up, he brings it back. Stand up. Look out of the window for a bit."),
    "s09": (0.6, "Her best friend has a Sprig too. When she sends a photo, Sprig carries it in, then fetches the camera so Ines can send one back."),
    "s10": (0.4, "Once a week he digs out one old photo. Print it for the pinboard, or let it go."),
    "s11": (0.4, "He doesn't keep score. You can throw him, though. He gets over it."),
    "s12": (0.4, "On Saturday she shuts the laptop, and he waves her off."),
    "s14": (0.5, "So does it work? Being online all the time helped two of her six. Sprig serves all six. Every app on her laptop wants her to stay. Sprig is the one that wants her to leave. Can she disappear for an afternoon?"),
}

TAGS = {  # which of Ines's values each moment serves
    "s07": "Private Peace · Independence", "s08": "Private Peace", "s09": "Authentic Relations · Making Memories",
    "s10": "Active Curation · Authentic Relations", "s11": "Self-Acceptance",
}

STATUS = {  # how each shot is made in this draft
    "s01": "generated, Seedance", "s02": "generated, Seedance", "s03": "graphic", "s04": "graphic", "s05": "app + drawings",
    "s06": "real app", "s07": "real app", "s08": "real app", "s09": "real app", "s10": "mock-up",
    "s11": "stand-in", "s12": "animation", "s13": "animation", "s14": "graphic", "s15": "graphic",
}

def tc(t):
    return f"{int(t // 60)}:{int(t % 60):02d}"

E = html.escape

BASE_CSS = """
  #root { position: absolute; inset: 0; overflow: hidden; font-family: Inter, sans-serif; }
  .shot-tag { position: absolute; right: 112px; top: 64px; font: 500 28px 'JetBrains Mono', monospace; color: var(--tag-ink, #2f6b4c);
    background: var(--tag-bg, rgba(246,251,248,0.92)); padding: 6px 12px; border-radius: 8px; letter-spacing: 0.02em; }
  .value-tag { position: absolute; left: 112px; top: 64px; font: 600 28px Nunito, sans-serif; color: #14201a;
    background: #96d0b3; padding: 8px 16px; border-radius: 999px; }
  .note-tag { position: absolute; left: 112px; top: 126px; font: 500 28px 'JetBrains Mono', monospace; color: #8a4b12;
    background: rgba(255,242,224,0.95); padding: 6px 12px; border-radius: 8px; }
  .full { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; }
"""

def overlay(sid, note=None):
    # Only the value tag shows. Shot numbers, stand-in notes and speed labels were
    # taken off the picture (Edward, 22 Oct); STATUS and the notes stay here as a record.
    out = ""
    if sid in TAGS:
        out += f'<div class="value-tag" id="{sid}-value">{E(TAGS[sid])}</div>'
    return out

def scene(sid, body, css="", js="", length=None, dark=False):
    length = length or dict((s, l) for s, _, l in SHOTS)[sid]
    tag_vars = "--tag-ink:#96d0b3; --tag-bg:rgba(20,32,26,0.85);" if dark else ""
    (COMP / f"{sid}.html").write_text(f"""<template>
  <style>
{BASE_CSS}
  #root {{ {tag_vars} }}
{css}
  </style>
  <div id="root" data-composition-id="{sid}" data-width="1920" data-height="1080">
{body}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
{js}
    window.__timelines["{sid}"] = tl;
  </script>
</template>
""")

# ---- placeholders: shots that need real footage of Ines, not filmed yet ------------------
PH_CSS = """
  #root { background: #14201a; color: #e3ece7; }
  .ph-frame { position: absolute; inset: 120px 160px; border: 3px dashed rgba(150,208,179,0.5); border-radius: 28px; }
  .ph-label { position: absolute; left: 200px; top: 168px; font: 500 22px 'JetBrains Mono', monospace; color: #96d0b3; letter-spacing: 0.08em; }
  .ph-text { position: absolute; left: 200px; right: 200px; top: 380px; font: 700 64px/1.18 Nunito, sans-serif; color: #f3f7f5; }
  .ph-sub { position: absolute; left: 200px; right: 520px; top: 700px; font: 400 30px/1.45 Inter, sans-serif; color: #9babA2; }
  .ph-toy { position: absolute; right: 250px; bottom: 170px; width: 260px; opacity: 0.9; }
"""

def placeholder(sid, what, how, toy=False):
    body = f"""    <div class="ph-frame"></div>
    <div class="ph-label" id="{sid}-label">TO FILM ON SATURDAY</div>
    <div class="ph-text" id="{sid}-text">{E(what)}</div>
    <div class="ph-sub" id="{sid}-sub">{E(how)}</div>
    {f'<img class="ph-toy" id="{sid}-toy" src="assets/sprig/sprig-s.png" />' if toy else ''}
    {overlay(sid)}"""
    L = dict((s, l) for s, _, l in SHOTS)[sid]
    js = f"""    tl.fromTo("#{sid}-text", {{ opacity: 0, y: 24 }}, {{ opacity: 1, y: 0, duration: 0.6, ease: "power3.out" }}, 0.2);
    tl.fromTo("#{sid}-sub", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.6 }}, 0.7);
    tl.fromTo("#{sid}-text", {{ scale: 1 }}, {{ scale: 1.02, duration: {L - 0.4}, ease: "none", transformOrigin: "left center" }}, 0.8);"""
    if toy:
        js += f"""\n    tl.fromTo("#{sid}-toy", {{ opacity: 0, y: 20 }}, {{ opacity: 0.9, y: 0, duration: 0.8, ease: "power2.out" }}, 0.5);"""
    scene(sid, body, PH_CSS, js, dark=True)

# ---- S01, S02: generated with Seedance 2.5 (480p draft) until the real shots are filmed -----------
GEN_CSS = """
  #root { background: #000; }
  .vidwrap { position: absolute; inset: 0; }
  .vidwrap video { object-fit: cover; }
"""

def gen_scene(sid, src, volume, note, fade_in=True):
    L = dict((s, l) for s, _, l in SHOTS)[sid]
    sound = f'data-has-audio="true" data-volume="{volume}"' if volume else "muted"
    body = f"""    <div id="{sid}-wrap" class="vidwrap"><video id="{sid}-v" class="clip full" data-start="0" data-duration="{L}" {sound} playsinline src="{src}"></video></div>
    {overlay(sid, note)}"""
    js = (f'    tl.fromTo("#{sid}-wrap", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.6 }}, 0);\n' if fade_in else "") + \
         f'    tl.to("#{sid}-wrap", {{ opacity: 0, duration: 0.4 }}, {L - 0.4});'
    scene(sid, body, GEN_CSS, js, dark=True)

# Seedance read part of the prompt aloud in S01's sound, so its audio is muted and a
# generated phone-buzz effect plays instead (root audio "sfx-buzz").
gen_scene("s01", "assets/gen/s01.mp4", 0, "AI stand-in for the real toy shot", fade_in=False)
# S02: the laptop at night from s02.mp4, then her football boots by the door from the same
# clip, slowed to half speed with blended frames (assets/gen/s02-boots-slow.mp4) so the shot
# holds instead of cutting away after 2 s. Edward preferred the boots to the pinboard (29 Oct).
S02_CUTS = [("assets/gen/s02.mp4", 0, 6.8, 0, 0.735), ("assets/gen/s02-boots-slow.mp4", 6.0, 5.43, 0, 1)]

def s02_scene():
    body = ['    <audio id="s02-sound" data-start="0" data-duration="12" data-volume="0.35" src="assets/gen/s02-sound.mp3"></audio>']
    js = []
    for i, (src, a, L, m, rate) in enumerate(S02_CUTS):
        rate_attr = f' data-playback-rate="{rate}"' if rate != 1 else ""
        body.append(f'    <div id="s02-w{i}" class="vidwrap"><video id="s02-v{i}" class="clip full" data-start="{a}" data-duration="{L}" data-media-start="{m}"{rate_attr} muted playsinline src="{src}"></video></div>')
        if i:
            # crossfade over the laptop, which keeps playing underneath, while the push-in carries on
            js.append(f'    tl.fromTo("#s02-w{i}", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.8, ease: "power1.inOut" }}, {a});')
    js.append('    tl.fromTo("#s02-w0", { opacity: 0 }, { opacity: 1, duration: 0.6 }, 0);')
    # One slow push-in across both shots (29 Oct: smoother than a cut): the laptop creeps in,
    # and the boots arrive a little wide and keep creeping in at the same pace.
    js.append('    tl.fromTo("#s02-w0", { scale: 1.0 }, { scale: 1.12, duration: 7.2, ease: "none", transformOrigin: "50% 55%" }, 0);')
    js.append('    tl.fromTo("#s02-w1", { scale: 1.08 }, { scale: 1.16, duration: 5.6, ease: "none", transformOrigin: "40% 65%" }, 6.0);')
    # a pale wash over the boots at the end, into the ground the values chart in S03 sits on
    body.append('    <div id="s02-wash" class="full" style="background:#f3f7f5;opacity:0"></div>')
    js.append('    tl.to("#s02-wash", { opacity: 1, duration: 0.6, ease: "power1.inOut" }, 10.8);')
    body.append(f"    {overlay('s02')}")
    scene("s02", "\n".join(body), GEN_CSS, "\n".join(js), dark=True)

s02_scene()
# ---- S03: her six values, and what being online does to them --------------------------------
# Cued to the voice line (word times from the transcript, plus the 0.4 s lead-in):
# "six" 3.6, "helps two" 6.2, "meeting people" 7.1, "making memories" 8.1, "works against three" 9.7.
VALUES = ["Independence", "Self-Acceptance", "Making Memories", "Private Peace", "Authentic Relations", "Active Curation"]
# Being online all the time works against all six of her values (Edward, 29 Oct: it does not
# help friendships or memories either). The two people expect it to help are called out.
HELP = []
HURT = ["Independence", "Self-Acceptance", "Making Memories", "Private Peace", "Authentic Relations", "Active Curation"]
EVEN = ["Authentic Relations", "Making Memories"]
import math
cx, cy, rad = 600, 500, 250
def ring(ks):
    pts = []
    for i, k in enumerate(ks):
        a = -math.pi / 2 + i * math.pi / 3
        pts.append(f"{cx + rad * k * math.cos(a):.1f},{cy + rad * k * math.sin(a):.1f}")
    return " ".join(pts)
base = [0.62] * 6
helped = [0.62 if v not in HELP else 0.98 for v in VALUES]
hurt = [0.18 if v in EVEN else 0.30 for v in VALUES]
chips, spokes = [], []
for i, v in enumerate(VALUES):
    a = -math.pi / 2 + i * math.pi / 3
    x, y = cx + (rad + 92) * math.cos(a), cy + (rad + 62) * math.sin(a)
    cls = "help" if v in HELP else ("hurt" if v in HURT else "")
    chips.append(f'<div id="s03-c{i}" class="chip {cls}" style="left:{x:.0f}px;top:{y:.0f}px"><span>{E(v)}</span></div>')
    spokes.append(f'<line x1="{cx}" y1="{cy}" x2="{cx + rad * math.cos(a):.0f}" y2="{cy + rad * math.sin(a):.0f}" />')
rings = "".join(f'<polygon points="{ring([k] * 6)}" />' for k in (0.33, 0.66, 1.0))
s03 = f"""    <svg class="full" viewBox="0 0 1920 1080">
      <g id="s03-grid" class="grid">{rings}{''.join(spokes)}</g>
      <polygon id="s03-shape" class="shape" points="{ring([0.02] * 6)}" />
    </svg>
    {''.join(chips)}
    <div id="s03-q" class="q"><span class="w">Is</span> <span class="w">being</span> <span class="w">always</span> <span class="w">online</span> <span class="w">a</span> <span class="w">sign</span> <span class="w">of</span> <span class="w">a</span> <span class="w">good</span> <span class="w">life?</span></div>
    <div id="s03-stats" class="stats">
      <div class="stat" id="s03-s0"><div class="big"><span id="s03-h">0</span> h <span id="s03-m">00</span> min</div><div class="lab">a day on social media in Singapore</div></div>
      <div class="stat" id="s03-s1"><div class="mid">about <span id="s03-d">0</span> days a year</div></div>
      <div class="row2">
        <div class="stat" id="s03-s2"><div class="mid"><span id="s03-p">0.0</span></div><div class="lab">social platforms a month</div></div>
        <div class="stat" id="s03-s3"><div class="mid"><span id="s03-o">0.0</span>%</div><div class="lab">of Singapore online</div></div>
      </div>
      <div class="src">Digital 2025: Singapore, We Are Social &amp; Meltwater; DataReportal (Kepios), Feb 2025</div>
    </div>
    {overlay("s03")}"""
s03_css = """
  #root { background: #f3f7f5; }
  .grid polygon, .grid line { stroke: #cdd8d3; stroke-width: 2; fill: none; }
  .shape { fill: rgba(150,208,179,0.38); stroke: #4e9671; stroke-width: 4; stroke-linejoin: round; }
  .chip { position: absolute; transform: translate(-50%, -50%); }
  .chip span { display: inline-block; white-space: nowrap; font: 700 28px Nunito, sans-serif; color: #14201a; background: #ffffff;
    padding: 10px 18px; border-radius: 999px; box-shadow: 0 4px 14px rgba(20,50,35,0.10); }
  .q { position: absolute; left: 1190px; right: 120px; top: 150px; font: 800 54px/1.12 Nunito, sans-serif; color: #14201a; }
  .q .w { display: inline-block; }
  .stats { position: absolute; left: 1190px; right: 120px; top: 420px; display: grid; gap: 22px; }
  .stat { opacity: 0; }
  .big { font: 800 92px/1 Nunito, sans-serif; color: #2f7a55; font-variant-numeric: tabular-nums; }
  .mid { font: 800 52px/1.05 Nunito, sans-serif; color: #14201a; font-variant-numeric: tabular-nums; }
  .lab { font: 500 28px Inter, sans-serif; color: #58675f; margin-top: 6px; }
  .row2 { display: grid; grid-template-columns: 1fr 1fr; gap: 24px; }
  .src { font: 500 20px/1.35 'JetBrains Mono', monospace; color: #7c8a83; opacity: 0; }
"""
j = [
    '    tl.fromTo("#s03-grid", { opacity: 0, scale: 0.85, transformOrigin: "600px 500px" }, { opacity: 1, scale: 1, duration: 0.9, ease: "expo.out" }, 0.2);',
    '    tl.fromTo("#s03-q .w", { opacity: 0, filter: "blur(6px)" }, { opacity: 1, filter: "blur(0px)", duration: 0.13, stagger: 0.067 }, 0.6);',
    f'    tl.to("#s03-shape", {{ attr: {{ points: "{ring(base)}" }}, duration: 0.9, ease: "expo.out" }}, 3.6);',
]
# the six answers pop in round the ring on "six"
for i in range(6):
    j.append(f'    tl.fromTo("#s03-c{i} span", {{ opacity: 0, scale: 0.6 }}, {{ opacity: 1, scale: 1, duration: 0.5, ease: "back.out(1.6)" }}, {3.6 + i * 0.12:.2f});')
# all six shrink and grey out, one after another, on "works against every one of them"
j.append(f'    tl.to("#s03-shape", {{ attr: {{ points: "{ring([0.30] * 6)}" }}, duration: 1.4, ease: "power3.inOut" }}, 5.4);')
j.append(f'    tl.to("#s03-shape", {{ fill: "rgba(150,208,179,0.22)", duration: 1.2 }}, 5.4);')
for k in range(6):
    j.append(f'    tl.to("#s03-c{k} span", {{ backgroundColor: "#e4e2de", color: "#8b8680", scale: 0.94, duration: 0.35 }}, {5.6 + k * 0.25:.2f});')
# "even friends and memories": those two pulse and shrink further
for k, v in enumerate(EVEN):
    i = VALUES.index(v)
    j.append(f'    tl.fromTo("#s03-c{i} span", {{ scale: 0.94 }}, {{ scale: 1.12, duration: 0.25, yoyo: true, repeat: 1, ease: "power2.inOut" }}, {EVEN_AT + k * 0.9:.2f});')
j.append(f'    tl.to("#s03-shape", {{ attr: {{ points: "{ring(hurt)}" }}, duration: 0.8, ease: "power3.inOut" }}, {EVEN_AT + 0.2:.2f});')
# the numbers
j += [
    '    tl.to("#s03-q", { y: -40, scale: 0.86, transformOrigin: "0% 0%", duration: 0.6, ease: "power2.inOut" }, 13.0);',
    '    tl.fromTo("#s03-s0", { opacity: 0, y: 30 }, { opacity: 1, y: 0, duration: 0.6, ease: "expo.out" }, 13.2);',
    '    const s03t = { v: 0 }; tl.to(s03t, { v: 122, duration: 1.3, ease: "power2.out", onUpdate: () => { const m = Math.round(s03t.v); document.getElementById("s03-h").textContent = Math.floor(m / 60); document.getElementById("s03-m").textContent = String(m % 60).padStart(2, "0"); } }, 13.3);',
    '    tl.fromTo("#s03-s1", { opacity: 0, y: 20 }, { opacity: 1, y: 0, duration: 0.5, ease: "expo.out" }, 14.6);',
    '    const s03d = { v: 0 }; tl.to(s03d, { v: 31, duration: 0.9, ease: "power2.out", onUpdate: () => { document.getElementById("s03-d").textContent = Math.round(s03d.v); } }, 14.65);',
    '    tl.fromTo("#s03-s2", { opacity: 0, y: 20 }, { opacity: 1, y: 0, duration: 0.5, ease: "expo.out" }, 15.6);',
    '    const s03p = { v: 0 }; tl.to(s03p, { v: 7.2, duration: 0.8, ease: "power2.out", onUpdate: () => { document.getElementById("s03-p").textContent = s03p.v.toFixed(1); } }, 15.65);',
    '    tl.fromTo("#s03-s3", { opacity: 0, y: 20 }, { opacity: 1, y: 0, duration: 0.5, ease: "expo.out" }, 16.0);',
    '    const s03o = { v: 0 }; tl.to(s03o, { v: 95.8, duration: 0.8, ease: "power2.out", onUpdate: () => { document.getElementById("s03-o").textContent = s03o.v.toFixed(1); } }, 16.05);',
    '    tl.fromTo("#root .src", { opacity: 0 }, { opacity: 1, duration: 0.4 }, 16.4);',
]
s03_js = "\n".join(j)
scene("s03", s03, s03_css, s03_js)

# ---- shared: her laptop on the desk, built in CSS 3D so the lid really hinges --------------------
LAPTOP_CSS = """
  .stage3d { position: absolute; inset: 0; perspective: 2400px; perspective-origin: 50% 18%; }
  .laptop { position: absolute; left: 380px; top: 150px; width: 1160px; height: 730px; transform-style: preserve-3d; }
  .lid { position: absolute; left: 0; top: 0; width: 1160px; height: 730px; transform-origin: 50% 100%; transform-style: preserve-3d; }
  .lid-front { position: absolute; inset: 0; border-radius: 30px 30px 8px 8px; background: linear-gradient(180deg, #dfe3e7, #c5cad0);
    padding: 18px; box-sizing: border-box; backface-visibility: hidden; box-shadow: inset 0 0 0 2px rgba(255,255,255,0.55); }
  .bezel { width: 100%; height: 100%; background: #0b0d10; border-radius: 18px 18px 6px 6px; padding: 14px 14px 20px; box-sizing: border-box; }
  .screen { position: relative; width: 100%; height: 100%; overflow: hidden; border-radius: 6px; background: #dcd8d1; }
  .screen video { position: absolute; left: 0; top: 0; width: 100%; height: 100%; object-fit: cover; }
  .screen-dim { position: absolute; inset: 0; background: #000; opacity: 0; }
  .glare { position: absolute; inset: 0; background: linear-gradient(115deg, rgba(255,255,255,0.10) 0%, rgba(255,255,255,0) 38%); pointer-events: none; }
  .lid-back { position: absolute; inset: 0; border-radius: 30px 30px 8px 8px; background: linear-gradient(180deg, #d3d8dd, #b8bec5); backface-visibility: hidden;
    transform: rotateX(180deg); }
  .deck { position: absolute; left: -50px; top: 730px; width: 1260px; height: 640px; transform-origin: 50% 0; transform: rotateX(90deg);
    border-radius: 4px 4px 40px 40px; background: linear-gradient(180deg, #c4c9cf 0%, #e1e5e9 100%); box-shadow: 0 0 0 2px rgba(255,255,255,0.4) inset; }
  .keys { position: absolute; left: 150px; top: 46px; width: 960px; height: 300px; border-radius: 12px;
    background: repeating-linear-gradient(90deg, #26292d 0 64px, #b9bec4 64px 70px), #26292d; opacity: 0.92; }
  .keys::after { content: ""; position: absolute; inset: 0; background: repeating-linear-gradient(180deg, transparent 0 54px, #b9bec4 54px 60px); }
  .pad { position: absolute; left: 440px; top: 380px; width: 380px; height: 220px; border-radius: 16px; background: rgba(0,0,0,0.07); }
  .laptop-shadow { position: absolute; left: 260px; top: 860px; width: 1400px; height: 120px; border-radius: 50%;
    background: radial-gradient(closest-side, rgba(40,30,20,0.28), rgba(40,30,20,0)); }
  .wall { position: absolute; inset: 0; }
  .desk { position: absolute; left: 0; right: 0; top: 760px; bottom: 0; }
"""

def laptop(pid, screen_inner):
    return f"""<div id="{pid}-laptop" class="laptop">
          <div id="{pid}-lid" class="lid">
            <div class="lid-front"><div class="bezel"><div class="screen" id="{pid}-screen">{screen_inner}<div class="glare"></div><div class="screen-dim" id="{pid}-dim"></div></div></div></div>
            <div class="lid-back" id="{pid}-back"></div>
          </div>
          <div class="deck"><div class="keys"></div><div class="pad"></div></div>
        </div>"""

# ---- S04: 2056, four lines, each with its own little world ------------------------------------
# Three beats, one per thing he says; each little world comes in on its caption (28 Oct).
LINES56 = ["It knows before her friends do.", "Every photo saved. None special.", "Offline? Her friends get told."]
CUES56 = [2.6, 5.1, 8.6] if VOICED else [2.4, 6.6, 10.8]   # voiced: on the read lines
WORLDS56 = ["v0", "v1", "v3"]
def words(pid, text):
    return " ".join(f'<span class="w">{E(w)}</span>' for w in text.split())
lines_html = "\n".join(f'    <div id="s04-l{i}" class="l56">{words(f"s04-l{i}", t)}</div>' for i, t in enumerate(LINES56))
notes = ["We noticed you seem down today.", "Mood score down 12% since Monday.", "Mia hasn't messaged in 9 days. Say hi?", "A playlist for feeling low, just for you."]
notes_html = "\n".join(f'          <div id="s04-n{i}" class="note"><b>Phone</b><span>{E(n)}</span></div>' for i, n in enumerate(notes))
tiles = []
for r in range(6):
    for c in range(9):
        k = r * 9 + c
        col = ["#2f4a3c", "#3d5c4b", "#56786a", "#8fb5a0", "#c9d6cf", "#4b5d55"][(k * 7 + r) % 6]
        tiles.append(f'<div class="tile" style="left:{c * 74}px;top:{r * 74}px;background:{col}"></div>')
s04 = f"""    <div class="grid-bg"></div>
    <div id="s04-year" class="year">20<span class="roll"><span id="s04-tens" class="col"><i>2</i><i>3</i><i>4</i><i>5</i></span></span>6</div>
{lines_html}
    <div class="panel">
      <div id="s04-v0" class="vig">
        <div class="phone"><div class="notch"></div>
{notes_html}
        </div>
      </div>
      <div id="s04-v1" class="vig">
        <div class="tiles">{''.join(tiles)}</div>
        <div class="count"><span id="s04-count">0</span> photos saved</div>
      </div>
      <div id="s04-v3" class="vig">
        <div class="profile"><div class="avatar">I<span id="s04-dot" class="dot"></span></div>
          <div class="pname">Ines</div><div id="s04-status" class="pstatus">Online</div></div>
        <div id="s04-alert" class="alert">Are you OK? We've told 3 of your contacts.</div>
      </div>
    </div>
    {overlay("s04")}"""
s04_css = """
  #root { background: #0e1512; }
  .grid-bg { position: absolute; inset: 0; background-image: linear-gradient(rgba(150,208,179,0.06) 1px, transparent 1px), linear-gradient(90deg, rgba(150,208,179,0.06) 1px, transparent 1px); background-size: 60px 60px; }
  .year { position: absolute; left: 160px; top: 150px; font: 600 40px 'JetBrains Mono', monospace; color: #96d0b3; letter-spacing: 0.18em; display: flex; }
  .roll { display: inline-block; height: 48px; overflow: hidden; }
  .col { display: flex; flex-direction: column; }
  .col i { font-style: normal; height: 48px; line-height: 48px; }
  .l56 { position: absolute; left: 160px; width: 840px; font: 800 50px/1.12 Nunito, sans-serif; color: #e3ece7; }
  #s04-l0 { top: 260px; } #s04-l1 { top: 450px; } #s04-l2 { top: 640px; }
  .w { display: inline-block; }
  .panel { position: absolute; left: 1010px; top: 170px; width: 760px; height: 700px; }
  .vig { position: absolute; inset: 0; opacity: 0; display: grid; place-items: center; }
  .phone { position: relative; width: 380px; height: 680px; border-radius: 56px; border: 10px solid #2c3a33; background: #142019; overflow: hidden; }
  .notch { position: absolute; left: 130px; top: 14px; width: 100px; height: 28px; border-radius: 14px; background: #2c3a33; }
  .note { position: absolute; left: 18px; right: 18px; top: 70px; padding: 16px 18px; border-radius: 22px; background: rgba(233,242,237,0.94); display: grid; gap: 4px; }
  .note b { font: 600 28px Inter, sans-serif; color: #58675f; } .note span { font: 600 26px/1.25 Inter, sans-serif; color: #14201a; }
  .tiles { position: relative; width: 660px; height: 438px; }
  .tile { position: absolute; width: 66px; height: 66px; border-radius: 10px; opacity: 0; }
  .count { position: absolute; left: 50px; bottom: 60px; font: 600 34px 'JetBrains Mono', monospace; color: #96d0b3; }
  .event { width: 560px; padding: 34px 36px; border-radius: 30px; background: #e9f2ed; display: grid; gap: 16px; }
  .etitle { font: 800 44px Nunito, sans-serif; color: #14201a; } .etime { font: 500 26px Inter, sans-serif; color: #58675f; }
  .eavatars { display: flex; gap: 10px; } .eavatars i { width: 50px; height: 50px; border-radius: 25px; background: #96d0b3; border: 3px solid #e9f2ed; margin-left: -14px; }
  .eavatars i:first-child { margin-left: 0; }
  .erow { display: flex; justify-content: space-between; align-items: center; font: 600 28px Inter, sans-serif; color: #14201a; }
  .sw { position: relative; width: 84px; height: 46px; border-radius: 23px; background: #b9c4be; }
  .knob { position: absolute; left: 4px; top: 4px; width: 38px; height: 38px; border-radius: 19px; background: #fff; }
  .efoot { font: 600 24px 'JetBrains Mono', monospace; color: #8a4b12; }
  .profile { display: grid; justify-items: center; gap: 14px; }
  .avatar { position: relative; width: 220px; height: 220px; border-radius: 110px; background: #3d5c4b; display: grid; place-items: center; font: 800 96px Nunito, sans-serif; color: #e9f2ed; }
  .dot { position: absolute; right: 14px; bottom: 14px; width: 46px; height: 46px; border-radius: 23px; background: #3ecf7a; border: 6px solid #0e1512; }
  .pname { font: 800 48px Nunito, sans-serif; color: #e3ece7; } .pstatus { font: 600 30px 'JetBrains Mono', monospace; color: #96d0b3; }
  .alert { position: absolute; left: 60px; right: 60px; bottom: 30px; padding: 22px 26px; border-radius: 22px; background: #f6dede; color: #7a1d1d; font: 700 28px/1.3 Inter, sans-serif; opacity: 0; }
"""
j = []
j.append('    tl.fromTo("#s04-year", { opacity: 0, filter: "blur(8px)" }, { opacity: 1, filter: "blur(0px)", duration: 0.2 }, 0.3);')
j.append('    tl.fromTo("#s04-tens", { y: 0 }, { y: -144, duration: 1.4, ease: "power3.inOut" }, 0.7);')
for i, c in enumerate(CUES56):
    j.append(f'    tl.fromTo("#s04-l{i} .w", {{ opacity: 0, filter: "blur(6px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.13, stagger: 0.067 }}, {c});')
    if i:
        j.append(f'    tl.to("#s04-l{i - 1}", {{ opacity: 0.32, duration: 0.3 }}, {c});')
    # blur swap between the little worlds
    if i:
        j.append(f'    tl.to("#s04-{WORLDS56[i - 1]}", {{ opacity: 0, filter: "blur(8px)", duration: 0.18 }}, {c - 0.05});')
    j.append(f'    tl.fromTo("#s04-{WORLDS56[i]}", {{ opacity: 0, filter: "blur(8px)", scale: 1.04 }}, {{ opacity: 1, filter: "blur(0px)", scale: 1, duration: 0.35, ease: "expo.out" }}, {c + 0.1});')
# 1: notifications pile in, faster and faster
for k, t0 in enumerate([0.35, 0.95, 1.4, 1.75]):
    j.append(f'    tl.fromTo("#s04-n{k}", {{ y: -140, opacity: 0 }}, {{ y: {k * 148}, opacity: 1, duration: 0.45, ease: "expo.out" }}, {CUES56[0] + t0});')
    for m in range(k):
        j.append(f'    tl.to("#s04-n{m}", {{ y: {k * 120 - (m) * 0 + (k - m) * 0}, duration: 0.01 }}, {CUES56[0] + t0});' if False else "")
# 2: photo tiles flood in, counter runs up
j.append(f'    tl.to("#root .tile", {{ opacity: 1, duration: 0.12, stagger: {{ each: 0.03, from: "random" }} }}, {CUES56[1] + 0.2});')
j.append(f'    const s04c = {{ v: 0 }}; tl.to(s04c, {{ v: 1204388, duration: 1.9, ease: "power2.in", onUpdate: () => {{ document.getElementById("s04-count").textContent = Math.round(s04c.v).toLocaleString("en-US"); }} }}, {CUES56[1] + 0.2});')
# 3: status dot goes green, grey, red; alert slides in
j.append(f'    tl.to("#s04-dot", {{ backgroundColor: "#8a948f", duration: 0.3 }}, {CUES56[2] + 1.0}); tl.set("#s04-status", {{ textContent: "Away · 40 min" }}, {CUES56[2] + 1.0});')
j.append(f'    tl.to("#s04-dot", {{ backgroundColor: "#e0484f", duration: 0.3 }}, {CUES56[2] + 2.2}); tl.set("#s04-status", {{ textContent: "Offline · 3 h", color: "#f08a8f" }}, {CUES56[2] + 2.2});')
j.append(f'    tl.fromTo("#s04-alert", {{ y: 40, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.5, ease: "expo.out" }}, {CUES56[2] + 3.0});')
s04_js = "\n".join(x for x in j if x)
scene("s04", s04, s04_css, s04_js, dark=True)

# ---- S05: all her objects, into the dragon, through every version ----------------------------
OBJ = [("01-football-boots", "Football"), ("02-dragon-plush", "comfort"), ("03-pinboard", "memories"), ("04-plasters", "Football"),
       ("05-airpods", "on the go"), ("06-hair-tie", "tie my hair up"), ("07-macbook-air", "my work"), ("08-water-bottle", "stay hydrated"),
       ("09-caraval-book", "favourite book"), ("10-toothbrush", "hygiene")]
cards = []
for i, (f, lab) in enumerate(OBJ):
    x = 150 + (i % 5) * 330; y = 30 + (i // 5) * 420   # clear of the captions along the bottom
    cards.append(f'      <div id="s05-o{i}" class="ocard" style="left:{x}px;top:{y}px"><img src="assets/objects/{f}.jpg" /><span>{E(lab)}</span></div>')
EVO = ([(f"design-{l}.jpg", 0.12) for l in "abcdefghj"] + [("design-hero.png", 0.12), ("design-i.jpg", 0.45)] +
       [("gen-meshy.png", 0.16), ("gen-tripo.png", 0.16), ("views-front.png", 0.13), ("v4-s.png", 0.12), ("v5-s.png", 0.12),
        ("v7-qtr.png", 0.13), ("bp-front.png", 0.13)] + [(f"v{v}-front.png", 0.1) for v in [10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 24, 25]] +
       [("v26-front.png", 1.0)])
EVO_START = 2.75
evo_imgs, ej, t = [], [], EVO_START
stage_at = {}
for i, (f, d) in enumerate(EVO):
    evo_imgs.append(f'    <div id="s05-e{i}" class="evo"><img src="assets/evolution/{f}" /></div>')
    ej.append(f'    tl.set("#s05-e{i}", {{ opacity: 1 }}, {t:.2f}); tl.fromTo("#s05-e{i} img", {{ scale: 1.04 }}, {{ scale: 1, duration: {max(d, 0.1):.2f}, ease: "power2.out" }}, {t:.2f});')
    if f in ("design-a.jpg", "gen-meshy.png", "v26-front.png"):
        stage_at[f] = t
        ej.append(f'    tl.set("#s05-flash", {{ opacity: 0.85 }}, {t:.2f}); tl.to("#s05-flash", {{ opacity: 0, duration: 0.25, ease: "power2.out" }}, {t + 0.01:.2f});')
    t += d
    if i < len(EVO) - 1:
        ej.append(f'    tl.set("#s05-e{i}", {{ opacity: 0 }}, {t:.2f});')
evo_end = t
STAGES = [("Her objects", 0.2, 1.35), ("Her dragon", 1.35, EVO_START), ("2D directions", EVO_START, stage_at["gen-meshy.png"]),
          ("3D versions, v1 to v26", stage_at["gen-meshy.png"], evo_end)]
stage_html = "\n".join(f'    <div id="s05-l{k}" class="stage">{E(n)}</div>' for k, (n, a, b) in enumerate(STAGES))
for k, (n, a, b) in enumerate(STAGES):
    ej.append(f'    tl.set("#s05-l{k}", {{ opacity: 1 }}, {a:.2f}); tl.set("#s05-l{k}", {{ opacity: 0 }}, {b:.2f});')
s05 = f"""    <div id="s05-wall" class="wallcam">
{chr(10).join(cards)}
    </div>
{chr(10).join(evo_imgs)}
{stage_html}
    <div id="s05-flash" class="flash"></div>
    <div id="s05-vid" class="vidwrap"><video id="s05-big" class="clip full" data-start="{evo_end + 0.05:.2f}" data-duration="{10 - evo_end - 0.05:.2f}" data-media-start="1.5" muted playsinline src="assets/rec/big.mp4"></video></div>
    <div id="s05-title" class="title">Sprig</div>
    {overlay("s05")}"""
s05_css = """
  #root { background: #ece6dc; }
  .wallcam { position: absolute; inset: 0; }
  .ocard { position: absolute; width: 300px; height: 410px; opacity: 0; }
  .ocard img { width: 300px; height: 360px; object-fit: cover; border-radius: 14px; box-shadow: 0 10px 26px rgba(40,30,20,0.18); }
  .ocard span { position: absolute; left: 0; right: 0; top: 368px; text-align: center; font: 700 26px Nunito, sans-serif; color: #f3f7f5;
    background: #1d1f1e; border-radius: 8px; padding: 4px 0; }
  .evo { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; opacity: 0; background: #eef1ef; }
  .evo img { position: absolute; left: 560px; top: 110px; width: 800px; height: 800px; object-fit: contain; border-radius: 28px; }
  .stage { opacity: 0; position: absolute; left: 112px; top: 30px; font: 600 30px 'JetBrains Mono', monospace; color: #2f6b4c;
    background: rgba(246,251,248,0.92); padding: 6px 14px; border-radius: 8px; }
  .flash { position: absolute; inset: 0; background: #ffffff; opacity: 0; pointer-events: none; }
  .vidwrap { position: absolute; inset: 0; opacity: 0; }
  .title { position: absolute; left: 0; right: 0; top: 110px; text-align: center; font: 800 96px Nunito, sans-serif; color: #14201a; opacity: 0; }
"""
toy_cx, toy_cy = 480 + 150, 30 + 180   # centre of the dragon photo on the wall
z = 1080 / 360 * 0.92                   # the photo nearly fills the height, never cropped
s05_js = "\n".join([
    '    tl.fromTo("#root .ocard", { opacity: 0, y: 40 }, { opacity: 1, y: 0, duration: 0.6, ease: "expo.out", stagger: 0.06 }, 0.05);',
    '    tl.to("#root .ocard:not(#s05-o1)", { opacity: 0.25, duration: 0.4 }, 1.25);',
    f'    tl.to("#s05-wall", {{ scale: {z:.3f}, x: {960 - toy_cx}, y: {540 - toy_cy}, transformOrigin: "{toy_cx}px {toy_cy}px", duration: 1.15, ease: "power2.inOut" }}, 1.35);',
    f'    tl.to("#s05-wall", {{ opacity: 0, duration: 0.05 }}, {EVO_START:.2f});',
] + ej + [
    f'    tl.fromTo("#s05-title", {{ opacity: 0, filter: "blur(8px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.2 }}, {evo_end - 0.9:.2f});',
    f'    tl.set("#s05-e{len(EVO) - 1}", {{ opacity: 0 }}, {evo_end + 0.05:.2f});',
    f'    tl.fromTo("#s05-vid", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.25 }}, {evo_end + 0.05:.2f});',
])
scene("s05", s05, s05_css, s05_js)

# ---- S06: her laptop on the desk; the camera pushes into the screen and Sprig is living there -------
SCR = (380 + 18 + 14, 150 + 18 + 14, 1160 - 2 * 32, 730 - 18 - 14 - 18 - 20)   # screen x, y, w, h on the stage
scx, scy = SCR[0] + SCR[2] / 2, SCR[1] + SCR[3] / 2
zfill = max(1920 / SCR[2], 1080 / SCR[3])
desk_wall = """<div class="wall" style="background: linear-gradient(180deg, #efe7da 0%, #e6dccb 100%)"></div>
        <div class="desk" style="background: linear-gradient(180deg, #c9b18f 0%, #b89c78 100%)"></div>
        <div class="laptop-shadow"></div>
        <svg class="full" viewBox="0 0 1920 1080" style="position:absolute;left:0;top:0">
          <rect x="1630" y="640" width="120" height="140" rx="18" fill="#f3f7f5" /><path d="M1750 670 q50 0 50 40 q0 40 -50 40" fill="none" stroke="#f3f7f5" stroke-width="14" />
          <path d="M170 770 q30 -150 60 -200 q20 60 40 200 z" fill="#6fa47f" /><rect x="150" y="740" width="140" height="70" rx="12" fill="#c98f6b" />
        </svg>"""
s06 = f"""    <div id="s06-cam" class="cam">
      <div class="stage3d">
        {desk_wall}
        {laptop("s06", '<div id="s06-zoom" class="szoom"><video id="s06-v" class="clip" data-start="0" data-duration="8" data-media-start="2" muted playsinline src="assets/rec/desk.mp4"></video></div>')}
      </div>
    </div>
    {overlay("s06")}"""
s06_css = LAPTOP_CSS + """
  #root { background: #efe7da; }
  .cam { position: absolute; inset: 0; }
  .szoom { position: absolute; inset: 0; }
  .szoom video { position: absolute; left: 0; top: 0; width: 100%; height: 100%; object-fit: cover; }
"""
s06_js = "\n".join([
    '    tl.set("#s06-lid", { rotationX: 0 }, 0);',
    '    tl.fromTo("#s06-cam", { scale: 0.94 }, { scale: 1.0, duration: 2.8, ease: "power1.inOut", transformOrigin: "960px 520px" }, 0);',
    f'    tl.to("#s06-cam", {{ scale: {zfill:.3f}, x: {960 - scx:.1f}, y: {540 - scy:.1f}, transformOrigin: "{scx:.1f}px {scy:.1f}px", duration: 1.4, ease: "power3.inOut" }}, 2.8);',
    '    tl.fromTo("#s06-zoom", { scale: 1 }, { scale: 1.22, duration: 3.7, ease: "power1.inOut", transformOrigin: "52% 70%" }, 4.3);',
])
scene("s06", s06, s06_css, s06_js)

# ---- S12, S13: Seedance 2.5 480p, from her own laptop, boots and plush as references (22 Oct) ----------
# The CSS laptop and the SVG illustration they replace read too rough near the end (Edward).
# S12: Sprig walks off her screen (real app), then her hand closes the real laptop in the sun.
s12 = f"""    <div id="s12-w0" class="vidwrap"><video id="s12-v0" class="clip full" data-start="0" data-duration="5.4" data-media-start="0.5" data-playback-rate="1.3" muted playsinline src="assets/rec/leave.mp4"></video></div>
    <div id="s12-w1" class="vidwrap"><video id="s12-v1" class="clip full" data-start="4.6" data-duration="5.4" data-playback-rate="0.93" muted playsinline src="assets/gen/s12-lid.mp4"></video></div>
    <div id="s12-time" class="sat"><span class="w">Saturday,</span> <span class="w">9:00</span></div>
    {overlay("s12")}"""
s12_css = GEN_CSS + """
  .sat { position: absolute; left: 0; right: 0; top: 56px; text-align: center; font: 800 76px Nunito, sans-serif; color: #ffffff;
    text-shadow: 0 2px 18px rgba(0,0,0,0.45); }
  .sat .w { display: inline-block; opacity: 0; }
"""
s12_js = "\n".join([
    '    tl.fromTo("#s12-w0", { opacity: 0 }, { opacity: 1, duration: 0.45 }, 0);',
    '    tl.fromTo("#s12-w0", { scale: 1.0 }, { scale: 1.06, duration: 5.4, ease: "none", transformOrigin: "30% 60%" }, 0);',
    # a slow crossfade from his empty screen into her real laptop (28 Oct: the old 0.2 s swap was abrupt)
    '    tl.fromTo("#s12-w1", { opacity: 0 }, { opacity: 1, duration: 0.8, ease: "power1.inOut" }, 4.6);',
    '    tl.fromTo("#s12-time .w", { opacity: 0, filter: "blur(6px)" }, { opacity: 1, filter: "blur(0px)", duration: 0.15, stagger: 0.08 }, 5.2);',
    '    tl.to("#s12-time", { opacity: 0, filter: "blur(6px)", duration: 0.2 }, 9.6);',
])
scene("s12", s12, s12_css + "\n  #root { background: #dcd8d1; }\n", s12_js, dark=True)

# S13: boots by the door, the pitch with her friends, the plush waiting on her bed (one 3-shot clip).
s13 = f"""    <div id="s13-w" class="vidwrap"><video id="s13-v" class="clip full" data-start="0" data-duration="8" muted playsinline src="assets/gen/s13-out.mp4"></video></div>
    {overlay("s13")}"""
s13_js = """    tl.fromTo("#s13-w", { opacity: 0 }, { opacity: 1, duration: 0.3 }, 0);
    tl.to("#s13-w", { opacity: 0, duration: 0.5 }, 7.5);"""
scene("s13", s13, GEN_CSS, s13_js, dark=True)

# ---- app recordings ---------------------------------------------------------------------
REC_CSS = """
  #root { background: #dcd8d1; }
  .vidwrap { position: absolute; inset: 0; }
  .speed { position: absolute; right: 112px; top: 120px; font: 600 28px 'JetBrains Mono', monospace; color: #14201a; background: #f6fbf8; padding: 4px 10px; border-radius: 6px; }
"""

def rec_scene(sid, clips, note=None, extra_js=""):
    """clips: (src, start_in_scene, length, media_start, rate, zoom, origin_x, origin_y, speed_label)"""
    body, js = [], []
    for i, (src, a, L, m, rate, zoom, ox, oy, label) in enumerate(clips):
        cid = f"{sid}-c{i}"
        rate_attr = f' data-playback-rate="{rate}"' if rate != 1 else ""
        # every clip but the last runs on under the next one's fade-in, so a join never shows the ground
        run = L + (0.45 if i < len(clips) - 1 else 0)
        body.append(f'    <div id="{cid}-wrap" class="vidwrap"><video id="{cid}" class="clip full" data-start="{a}" data-duration="{run}" data-media-start="{m}"{rate_attr} muted playsinline src="assets/rec/{src}"></video></div>')

        # Held still (29 Oct): with a slow zoom each clip drifted differently, so a crossfade
        # between two clips of the same desktop showed it doubled.
        js.append(f'    tl.set("#{cid}-wrap", {{ scale: {zoom}, transformOrigin: "{ox}px {oy}px" }}, 0);')
        # Crossfade only between two clips framed the same; a change of framing is a plain cut.
        if i and clips[i - 1][5:8] == (zoom, ox, oy):
            js.append(f'    tl.fromTo("#{cid}-wrap", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.4, ease: "power1.inOut" }}, {a});')
    body.append("    " + overlay(sid, note))
    scene(sid, "\n".join(body), REC_CSS, "\n".join(js) + extra_js)

# Tightened 22 Oct: the same stretches of each recording, played a little faster.
# Re-recorded 28 Oct with the fixed model; the takes run a little earlier than before, and in
# the friend take Sprig works from the right side of the screen.
rec_scene("s07", [("timer.mp4", 0, 4, 0.3, 4, 1.0, 960, 540, "4x"),
                  ("timer.mp4", 4, 11, 20.5, 1.5, 1.9, 1920, 830, None)])
rec_scene("s08", [("done.mp4", 0, 8, 21.5, 1.25, 1.9, 0, 830, None)])
rec_scene("s09", [("friend.mp4", 0, 8.1, 21.5, 1.6, 1.9, 1920, 830, None),
                  ("friend.mp4", 8.1, 7.9, 44, 2.0, 1.9, 1920, 830, None)],
          note="Mia's photo and Ines's webcam clip are AI-made stand-ins")
# S11: the throw demo (capture/rig.js "throw"): picked up, flung, a bounce, dizzy, twice.
# One shot, no cut (29 Oct): thrown, then picked up again, carried back and set down
# (capture/rig.js "throw", recorded to throw2.mp4).
rec_scene("s11", [("throw2.mp4", 0, 9, 3.0, 1.3, 1.25, 1920, 560, None)])

# ---- S10: old photo card, mocked up --------------------------------------------------------
s10 = f"""    <img class="full" id="s10-bg" src="assets/rec/desk-still.jpg" />
    <div id="s10-card" class="pcard">
      <div class="ptop"><b>Sprig found this</b><span>&times;</span></div>
      <img class="photo" src="assets/gen/match-day.jpg" />
      <p class="pmsg">From March, two years ago.<br/><small>Send it to the team and see how they're doing?</small></p>
      <div class="prow"><div class="pb">Not now</div><div class="pb go" id="s10-print">Send it</div></div>
    </div>
    {overlay("s10", "mock-up: the photo card is not built yet")}"""
s10_css = """
  #root { background: #dcd8d1; }
  .pcard { position: absolute; left: 1180px; top: 250px; width: 520px; height: 620px; background: #f6fbf8; border: 3px solid #96d0b3; border-radius: 36px;
    box-shadow: 0 12px 36px rgba(20,50,35,0.25); padding: 22px 26px; display: flex; flex-direction: column; gap: 18px; }
  .ptop { display: flex; justify-content: space-between; font: 700 28px Inter, sans-serif; color: #4e9671; }
  .photo { flex: 1; min-height: 0; width: 100%; border-radius: 24px; object-fit: cover; }
  .pmsg { font: 500 28px/1.3 Inter, sans-serif; color: #14201a; text-align: center; margin: 0; }
  .pmsg small { font-size: 28px; color: #58675f; }
  .prow { display: flex; gap: 14px; }
  .pb { flex: 1; height: 62px; border-radius: 31px; border: 3px solid #96d0b3; display: grid; place-items: center; font: 700 28px Inter, sans-serif; color: #14201a; }
  .pb.go { background: #96d0b3; }
"""
s10_js = """    tl.fromTo("#s10-card", { x: 900 }, { x: 0, duration: 1.4, ease: "power2.out" }, 0.3);
    tl.fromTo("#s10-print", { scale: 1 }, { scale: 0.94, duration: 0.12, yoyo: true, repeat: 1 }, 3.6);
    tl.to("#s10-print", { backgroundColor: "#4e9671", color: "#ffffff", duration: 0.2 }, 3.7);
    tl.set("#s10-print", { textContent: "Sent" }, 3.9);
    tl.fromTo("#s10-card", { rotation: 0 }, { rotation: -1.5, duration: 2.4, ease: "sine.inOut" }, 4.4);
    tl.to("#s10-card", { y: -40, opacity: 0, duration: 0.6, ease: "power2.in" }, 8.9);"""
scene("s10", s10, s10_css, s10_js)

# ---- S14: the answer. Her values chart from S03 comes back and Sprig fills it in, then the idea
# in one line, then the question over her dragon on the bed. Rebuilt 22 Oct (Edward: the old ending was weak).
FILL = [("Private Peace", "the focus timer"), ("Independence", "Saturday, lid shut"), ("Active Curation", "one old photo a week"),
        ("Self-Acceptance", "he doesn't mind"), ("Authentic Relations", "a photo from Mia"), ("Making Memories", "the match day photo")]
F0, FSTEP = 1.7, 0.55
chips14, subs14 = [], []
for i, v in enumerate(VALUES):
    a = -math.pi / 2 + i * math.pi / 3
    x, y = cx + (rad + 92) * math.cos(a), cy + (rad + 62) * math.sin(a)
    bg, ink = ("#e4e2de", "#8b8680")   # all six start greyed, as S03 left them
    chips14.append(f'<div class="chip" style="left:{x:.0f}px;top:{y:.0f}px"><span id="s14-c{i}" style="background:{bg};color:{ink}">{E(v)}</span></div>')
    sub = dict(FILL)[v]
    sy = y - 84 if math.sin(a) < 0 else y + 34   # top half: label above its chip, clear of the chart
    subs14.append(f'<div class="sub" id="s14-u{i}" style="left:{x:.0f}px;top:{sy:.0f}px">{E(sub)}</div>')
def wspans(text, accent=()):
    return " ".join(f'<span class="w{" acc" if w.strip(".?,") in accent else ""}">{E(w)}</span>' for w in text.split())
s14 = f"""    <div id="s14-chart">
      <svg class="full" viewBox="0 0 1920 1080">
        <g class="grid">{rings}{''.join(spokes)}</g>
        <polygon id="s14-shape" class="shape" points="{ring(hurt)}" />
      </svg>
      {''.join(chips14)}
      {''.join(subs14)}
      <div class="tally">
        <div id="s14-l0" class="tl">Online all the time</div>
        <div id="s14-l1" class="tl">With Sprig</div>
        <div class="tn"><span id="s14-n">0</span> of 6</div>
        <div class="tlab">of her values helped</div>
      </div>
    </div>
    <div id="s14-say" class="say">
      <div class="ln" id="s14-a">{wspans("Every app on her laptop wants her to stay.")}</div>
      <div class="ln" id="s14-b">{wspans("Sprig is the one that wants her to leave.", accent=("leave",))}</div>
    </div>
    <img id="s14-bg" class="full" src="assets/gen/s13-end.jpg" />
    <div id="s14-dim" class="full dim"></div>
    <div id="s14-q" class="bigq"><div>{wspans("When did you last spend")}</div><div>{wspans("an afternoon offline?")}</div></div>
    {overlay("s14")}"""
s14_css = s03_css + """
  #s14-chart { position: absolute; inset: 0; }
  .sub { position: absolute; transform: translate(-50%, 0); white-space: nowrap; font: 600 28px Inter, sans-serif; color: #2f7a55; opacity: 0; }
  .tally { position: absolute; left: 1250px; right: 120px; top: 330px; }
  .tl { position: absolute; top: 0; font: 700 44px Nunito, sans-serif; color: #58675f; }
  #s14-l1 { opacity: 0; color: #2f7a55; }
  .tn { position: absolute; top: 70px; font: 800 170px/1 Nunito, sans-serif; color: #14201a; font-variant-numeric: tabular-nums; }
  .tlab { position: absolute; top: 260px; font: 500 34px Inter, sans-serif; color: #58675f; }
  .say { position: absolute; left: 160px; right: 160px; top: 0; bottom: 0; display: flex; flex-direction: column; justify-content: center; gap: 40px; }
  .ln { font: 800 72px/1.1 Nunito, sans-serif; color: #14201a; }
  #s14-a { color: #8b8680; }
  .w { display: inline-block; opacity: 0; }
  .acc { color: #2f7a55; }
  #s14-bg { object-fit: cover; opacity: 0; }
  .dim { background: rgba(10,16,13,0.45); opacity: 0; }
  .bigq { position: absolute; left: 120px; right: 120px; top: 0; bottom: 0; display: flex; flex-direction: column; justify-content: center;
    text-align: center; font: 800 110px/1.12 Nunito, sans-serif; color: #ffffff; text-shadow: 0 4px 30px rgba(0,0,0,0.35); }
"""
j = [
    '    tl.fromTo("#s14-chart", { opacity: 0, filter: "blur(8px)" }, { opacity: 1, filter: "blur(0px)", duration: 0.35, ease: "power2.out" }, 0.1);',
    '    tl.fromTo("#root .tally", { opacity: 0, x: 30 }, { opacity: 1, x: 0, duration: 0.6, ease: "expo.out" }, 0.4);',
]
state = list(hurt)
for k, (v, sub) in enumerate(FILL):
    t = F0 + k * FSTEP
    i = VALUES.index(v)
    state[i] = 0.96
    j.append(f'    tl.to("#s14-shape", {{ attr: {{ points: "{ring(state)}" }}, duration: 0.45, ease: "power3.out" }}, {t:.2f});')
    j.append(f'    tl.to("#s14-c{i}", {{ backgroundColor: "#96d0b3", color: "#14201a", scale: 1.08, duration: 0.25, ease: "power2.out" }}, {t:.2f});')
    j.append(f'    tl.fromTo("#s14-u{i}", {{ opacity: 0, y: -8 }}, {{ opacity: 1, y: 0, duration: 0.3, ease: "expo.out" }}, {t + 0.05:.2f});')
fend = F0 + 5 * FSTEP
j += [
    f'    tl.to("#s14-shape", {{ fill: "rgba(150,208,179,0.55)", duration: 0.6 }}, {F0:.2f});',
    f'    tl.to("#s14-l0", {{ opacity: 0, duration: 0.2 }}, {F0:.2f}); tl.to("#s14-l1", {{ opacity: 1, duration: 0.25 }}, {F0 + 0.15:.2f});',
    # the count climbs 0 to 6, one for each value as it fills
    f'    const s14n = {{ v: 0 }}; tl.to(s14n, {{ v: 6, duration: {5 * FSTEP + 0.1:.2f}, ease: "none", onUpdate: () => {{ document.getElementById("s14-n").textContent = Math.round(s14n.v); }} }}, {F0:.2f});',
    f'    tl.to("#s14-chart", {{ opacity: 0, filter: "blur(8px)", duration: 0.2 }}, {SAY_A - 0.3:.2f});',
    f'    tl.fromTo("#s14-a .w", {{ opacity: 0, filter: "blur(6px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.13, stagger: 0.067 }}, {SAY_A:.2f});',
    f'    tl.fromTo("#s14-b .w", {{ opacity: 0, filter: "blur(6px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.13, stagger: 0.067 }}, {SAY_B:.2f});',
    f'    tl.to("#s14-say", {{ opacity: 0, filter: "blur(8px)", duration: 0.2 }}, {Q_AT - 0.6:.2f});',
    f'    tl.fromTo("#s14-bg", {{ opacity: 0, scale: 1.04 }}, {{ opacity: 1, scale: 1.0, duration: 1.0, ease: "power2.out" }}, {Q_AT - 0.5:.2f});',
    f'    tl.fromTo("#s14-dim", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.8 }}, {Q_AT - 0.3:.2f});',
    f'    tl.fromTo("#s14-q .w", {{ opacity: 0, filter: "blur(6px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.13, stagger: 0.08 }}, {Q_AT:.2f});',
]
scene("s14", s14, s14_css, "\n".join(j))

# ---- S15: end card with the Concept Format, a still frame Edward closes over live --------------------
s15 = """    <div class="lhs">
      <img id="s15-sprig" class="sp" src="assets/sprig/sprig-s.png" />
      <div id="s15-name" class="nm">Sprig</div>
      <div id="s15-tag" class="tg">a desktop pet whose job is to get her off the laptop</div>
    </div>
    <div class="rhs">
      <div class="q" id="s15-q0"><b>What is it?</b><span>A pet on her laptop that pulls her away from it: a timer, a nudge to stand up, photos with friends, a Saturday off.</span></div>
      <div class="q" id="s15-q1"><b>Why the future?</b><span>By 2056 her devices read her mood and keep everything.</span></div>
      <div class="q" id="s15-q2"><b>Why a good life?</b><span>Being online works against her values. Sprig helps all six.</span></div>
    </div>
    <div id="s15-by" class="by">Signs of Life · Edward Zhang · ID3108 AY26/27</div>"""
s15_css = """
  #root { background: #f3f7f5; }
  .lhs { position: absolute; left: 150px; top: 200px; width: 560px; text-align: center; }
  .sp { width: 300px; height: 278px; }
  .nm { font: 800 128px/1 Nunito, sans-serif; color: #14201a; margin-top: 22px; }
  .tg { font: 500 32px/1.35 Inter, sans-serif; color: #58675f; margin-top: 20px; }
  .rhs { position: absolute; left: 800px; right: 150px; top: 190px; display: grid; gap: 0; }
  .q { padding: 30px 0; border-top: 2px solid #d6e2dc; }
  .q:last-child { border-bottom: 2px solid #d6e2dc; }
  .q b { display: block; font: 800 40px Nunito, sans-serif; color: #2f7a55; }
  .q span { display: block; font: 500 33px/1.4 Inter, sans-serif; color: #14201a; margin-top: 10px; }
  .by { position: absolute; left: 0; right: 0; top: 70px; text-align: center; font: 500 28px Inter, sans-serif; color: #7c8a83; }
"""
s15_js = """    tl.fromTo("#root .lhs", { opacity: 0, y: 30 }, { opacity: 1, y: 0, duration: 0.8, ease: "expo.out" }, 0.1);
    tl.fromTo("#s15-q0", { opacity: 0, x: 30 }, { opacity: 1, x: 0, duration: 0.6, ease: "expo.out" }, 0.4);
    tl.fromTo("#s15-q1", { opacity: 0, x: 30 }, { opacity: 1, x: 0, duration: 0.6, ease: "expo.out" }, 0.55);
    tl.fromTo("#s15-q2", { opacity: 0, x: 30 }, { opacity: 1, x: 0, duration: 0.6, ease: "expo.out" }, 0.7);
    tl.fromTo("#s15-by", { opacity: 0 }, { opacity: 1, duration: 0.6 }, 1.2);"""
scene("s15", s15, s15_css, s15_js)

# ---- S16: thank you -------------------------------------------------------------------------
s16 = """    <img id="s16-sprig" class="sp" src="assets/sprig/sprig-s.png" />
    <div id="s16-t" class="ty">Thank you</div>"""
s16_css = """
  #root { background: #f3f7f5; }
  .sp { position: absolute; left: 846px; top: 250px; width: 228px; height: 211px; }
  .ty { position: absolute; left: 0; right: 0; top: 500px; text-align: center; font: 800 120px Nunito, sans-serif; color: #14201a; }
"""
s16_js = """    tl.fromTo("#s16-sprig", { opacity: 0, y: 24 }, { opacity: 1, y: 0, duration: 0.7, ease: "expo.out" }, 0.1);
    tl.fromTo("#s16-t", { opacity: 0, filter: "blur(8px)" }, { opacity: 1, filter: "blur(0px)", duration: 0.25 }, 0.3);"""
scene("s16", s16, s16_css, s16_js)

# ---- captions: his live lines, each on a fixed cue in its shot (28 Oct) ----------------------
# (start in shot, end in shot, text). The graphics in S03, S04 and S14 are timed to these.
CAPS = {
    "s02": [(0.4, 1.2, "This is Ines."), (1.3, 5.3, "She plays football every week, keeps her friends close, and likes a quiet day alone."),
            (5.6, 9.4, "Those days are getting harder to find.")],
    "s03": [(0.4, 4.2, "I asked her what a good life looks like, and she gave me six answers."),
            (4.6, 9.8, "Being online all the time quietly works against every one of them."),
            (10.0, 12.8, "Even friends and memories: more likes, but fewer real ones."),
            (13.1, 17.6, "In Singapore, people spend about two hours a day on social media. That's a month of every year.")],
    "s04": [(0.3, 2.2, "Now think about 2056."), (2.4, 6.3, "Her phone knows she's sad before her friends do."),
            (6.6, 10.5, "It saves every photo she takes, so none of them feel special."),
            (10.8, 15.6, "And if she goes offline for a few hours, it tells her friends something is wrong.")],
    "s05": [(0.6, 6.0, "So I took the oldest thing on her bed, her toy dragon, and turned it into a pet for her laptop.")],
    "s06": [(0.6, 2.4, "This is Sprig."), (2.5, 7.2, "He lives on her laptop, and his job is to get her off it.")],
    "s07": [(0.5, 5.5, "When she's been working for a while, he pulls in a focus timer."),
            (5.8, 10.3, "She can choose how long to focus, or tell him not now."),
            (10.5, 14.8, "Then he takes the card away and leaves her alone.")],
    "s08": [(0.4, 3.0, "When the time's up, he brings the card back."), (3.2, 7.4, "Time to stand up and look out of the window for a bit.")],
    "s09": [(0.4, 3.0, "Her best friend Mia has a Sprig too."), (3.1, 7.8, "When Mia sends a photo, Sprig carries it in."),
            (8.4, 15.6, "Then he fetches the camera, so Ines can send one back.")],
    "s10": [(0.4, 4.0, "Every so often, he digs out an old photo of her friends."), (4.2, 9.2, "And asks if she wants to send it to them and check in.")],
    "s11": [(0.4, 4.2, "If he gets in her way, she can pick him up and throw him."), (4.4, 8.7, "Or carry him somewhere else. He doesn't mind, though.")],
    "s12": [(0.4, 4.4, "On Saturday morning, he walks off her screen."), (4.6, 9.4, "That's his way of telling her to close the laptop and go out.")],
    "s14": [(0.3, 1.6, "So, does it work?"), (1.7, 4.0, "Being online all the time worked against all six of her values."), (4.1, 6.2, "Sprig helps all six.")],
    "s15": [(0.4, 2.5, "This idea is meant to be argued with."), (2.6, 5.0, "It could happen soon, because our laptops already track how we work."),
            (5.1, 7.9, "And it asks if being online all the time is really a good life.")],
}
# Edward closes over the end card in his own words, so S15 has no captions unless the AI reads it (29 Oct).
NO_CAPTIONS = () if MODE == "voiced" else ("s15",)
groups = [(round(START[sid] + a, 2), round(b - a, 2), t) for sid, cues in CAPS.items() if sid not in NO_CAPTIONS for a, b, t in cues]

# The voiced cut (29 Oct): one ElevenLabs read per shot, like the first dry run (assets/vo3/<shot>.mp3,
# voice 1417, eleven_v3, stability 0.6), each starting 0.4 s into its shot. Reading line by line
# made every sentence sound different. Captions follow the read's word times (<shot>.words.json).
VOICE_LEAD = 0.4
VOICE_EXTRA = {"s14": ["Every app on her laptop wants her to stay.", "Sprig is the one that wants her to leave.",
                       "When did you last spend an afternoon offline?"], "s15": ["Thank you."]}
VOICE_PLAN = []
LIVE_FROM = ("s14", "s15") if MODE == "hybrid" else ()   # shots Edward speaks himself in the hybrid cut
if VOICED:
    groups = []
    for sid, cues in CAPS.items():
        f = ROOT / f"assets/vo3/{sid}.mp3"
        if sid in LIVE_FROM:
            # his own part, from "So, does it work?" on: no AI voice, captions on the live cues
            if sid not in NO_CAPTIONS:
                groups += [(round(START[sid] + a, 2), round(b - a, 2), t) for a, b, t in cues]
            continue
        if not f.exists():
            continue
        L = dur(f"assets/vo3/{sid}.mp3")
        VOICE_PLAN.append((sid, round(START[sid] + VOICE_LEAD, 2), round(L, 2), None))
        words = json.loads((ROOT / f"assets/vo3/{sid}.words.json").read_text())
        texts = [t for _, _, t in cues] + VOICE_EXTRA.get(sid, [])
        counts = [len(t.split()) for t in texts]
        scale = len(words) / max(1, sum(counts))   # the read may split or merge a word or two
        k = 0
        for i, (t, n) in enumerate(zip(texts, counts)):
            a_i = min(len(words) - 1, round(k * scale)); k += n
            b_i = min(len(words) - 1, max(a_i, round(k * scale) - 1))
            if i < len(cues):
                st = START[sid] + VOICE_LEAD + words[a_i]["start"]
                en = START[sid] + VOICE_LEAD + words[b_i]["end"] + 0.3
                groups.append((round(st, 2), round(en - st, 2), t))
    # a caption never overlaps the next one
    groups.sort()
    groups = [(st, round(min(d, groups[i + 1][0] - st - 0.05), 2) if i + 1 < len(groups) else d, t) for i, (st, d, t) in enumerate(groups)]
cap_body = "\n".join(f'    <div id="cap{i}" class="cap clip" data-start="{a}" data-duration="{d}"><span>{E(t)}</span></div>' for i, (a, d, t) in enumerate(groups))
cap_js = "\n".join(f'    tl.fromTo("#cap{i} span", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.12 }}, {a});' for i, (a, d, t) in enumerate(groups))
(COMP / "captions.html").write_text(f"""<template>
  <style>
  #root {{ position: absolute; inset: 0; }}
  .cap {{ position: absolute; left: 0; right: 0; bottom: 96px; text-align: center; }}
  .cap span {{ display: inline-block; max-width: 1500px; font: 600 40px/1.3 Inter, sans-serif; color: #ffffff;
    background: rgba(16,24,20,0.72); padding: 10px 22px; border-radius: 12px; }}
  </style>
  <div id="root" data-composition-id="captions" data-width="1920" data-height="1080">
{cap_body}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
{cap_js}
    window.__timelines["captions"] = tl;
  </script>
</template>
""")

# ---- root ------------------------------------------------------------------------------------------
hosts = "\n".join(
    f'      <div id="{s}" data-composition-id="{s}" data-composition-src="compositions/{s}.html" data-start="{a}" data-duration="{L}" '
    f'data-track-index="1" data-track-kind="graphics" data-width="1920" data-height="1080"></div>' for s, a, L in SHOTS)
vo = "\n".join(f'      <audio id="vo-{n}" class="clip" data-start="{st}" data-duration="{L}" data-track-index="3" data-volume="1" src="assets/vo3/{n}.mp3"></audio>'
               for n, st, L, _ in VOICE_PLAN)
cap_host = (f'      <div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="{TOTAL}"\n'
            f'        data-track-index="2" data-track-kind="captions" data-width="1920" data-height="1080" style="z-index: 10"></div>') if MODE != "live" else ""
music = '      <audio id="sfx-buzz" class="clip" data-start="0.2" data-duration="7.6" data-track-index="6" data-volume="0.9" data-fade-out="0.3" src="assets/sfx/phone-buzz.mp3"></audio>\n'

# under a recorded voice the bed sits at 0.14; with Edward speaking in the room it can come up a little
# Back to the first Lyria loop (Edward preferred it to the 3 min piece, 29 Oct), now looped on
# the bar so the joins line up, with a soft reverb tail through its short rests.
BED_VOL = 0.16 if VOICED else 0.23
# One continuous bed (assets/music/bed-long.mp3: bed.mp3 played once to 22.98 s, then its 8-bar
# stretch from 0.37 s repeated with 30 ms joins, reverb tail, faded at the end).
music += f'      <audio id="bed" class="clip" data-start="0" data-duration="{TOTAL}" data-track-index="4" data-volume="{BED_VOL}" data-fade-in="0.4" src="assets/music/bed-long.mp3"></audio>'
(ROOT / "index.html").write_text(f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: 1920px; height: 1080px; overflow: hidden; background: #f3f7f5; }}
      #root {{ position: relative; width: 100%; height: 100%; }}
    </style>
  </head>
  <body>
    <!-- Sprig: the 3 minute film. Built by build.py; edit there and re-run. -->
    <div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="1920" data-height="1080">
{hosts}
{cap_host}
{vo}
{music}
    </div>
    <script>
      const tl = gsap.timeline({{ paused: true }});
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
""")
print(f"built {len(SHOTS)} scenes, {TOTAL} s, mode {MODE}, {len(groups) if cap_host else 0} caption groups, music: {'yes' if music else 'no'}")
