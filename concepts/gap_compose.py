# Compose exp_fixit (JUST FIX IT) reels: 3 attempts (gap_sim.py json + gap_render.py frames), each trimmed to its own outcome,
# 1 title line + 'ATTEMPT n/3 · FIX: …' label, one outcome call-out per attempt (from the sim), 3-line end card (D94).
# usage: SIMS=a1.json,a2.json,a3.json SRCS=r1,r2,r3 FIXES='NO FIX|…|…' python3 gap_compose.py OUT.mp4  (env TITLE ENDW FOLL TAIL)
import os, sys, json, math, subprocess, wave, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
E = os.environ.get; OUT = sys.argv[1]; FPS = 24; W, H = 1080, 1920
SIMS = [json.load(open(p)) for p in E('SIMS').split(',')]; SRCS = E('SRCS').split(','); FIX = E('FIXES').split('|')
WK = '/tmp/fx/comp/'; os.makedirs(WK, exist_ok=True); TAIL = float(E('TAIL', .6))
FB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
def txt(d, y, s, size, fill=(255, 255, 255), stroke=10):
    f = ImageFont.truetype(FB, size); w = d.textlength(s, font=f)
    while w > W - 60: size -= 4; f = ImageFont.truetype(FB, size); w = d.textlength(s, font=f)
    d.text(((W - w) / 2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
def look(im): return ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.15)).enhance(1.06)
def upside(S):
    c = S['cart'][-1]; w, y = c[3], c[5]; return abs(math.degrees(2 * math.atan2(y, w))) % 360 > 120 and abs(math.degrees(2 * math.atan2(y, w))) % 360 < 240
seq = []   # (attempt, frame)
for a, S in enumerate(SIMS):
    n = len(S['cart']) if a == len(SIMS) - 1 else min(len(S['cart']), int((S['tres'] + TAIL) * FPS))
    seq += [(a, f) for f in range(n)]
k = 0; aud = []
for i, (a, f) in enumerate(seq):
    S = SIMS[a]; t = f / FPS
    im = look(Image.open('%s/f%04d.jpg' % (SRCS[a], f)).convert('RGB').resize((W, H), Image.LANCZOS)); d = ImageDraw.Draw(im)
    txt(d, 90, E('TITLE', 'CAN IT CROSS THE GAP?'), 92, fill=(255, 215, 60), stroke=12)
    pop = 1 + .25 * max(0, 1 - t / .2)
    txt(d, 215, 'ATTEMPT %d/%d' % (a + 1, len(SIMS)), int(70 * pop), stroke=9)
    txt(d, 310, FIX[a], 52, fill=(140, 230, 255), stroke=7)
    if S['tres'] is not None and t >= S['tres']:
        if S['result'] == 'FAIL': txt(d, 1420, 'FELL IN!', 150, fill=(255, 90, 70), stroke=14)
        elif S['result'] == 'EDGE':   # nose caught the far edge: tumbled onto the far ledge (env EDGE1/EDGE2 texts)
            txt(d, 1400, E('EDGE1', 'HIT THE EDGE!'), 130, fill=(255, 190, 90), stroke=14)
            if t >= S['tres'] + .6: txt(d, 1580, E('EDGE2', '...FLIPPED ONTO THE LEDGE'), 76, fill=(255, 190, 90), stroke=10)
        else:
            txt(d, 1400, 'MADE IT!', 150, fill=(120, 255, 140), stroke=14)
            if upside(S) and f >= len(S['cart']) - 30: txt(d, 1590, '...UPSIDE DOWN', 90, fill=(255, 190, 90), stroke=11)
            elif not upside(S) and E('WHEELS'): txt(d, 1590, 'ON ITS WHEELS!', 90, fill=(120, 255, 140), stroke=11)
    im.save(WK + 'c%04d.png' % k); k += 1
endc = Image.open('%s/f%04d.jpg' % (SRCS[-1], len(SIMS[-1]['cart']) - 1)).convert('RGB').resize((W, H), Image.LANCZOS)
endc = ImageEnhance.Brightness(endc.filter(ImageFilter.GaussianBlur(8))).enhance(.45); d = ImageDraw.Draw(endc)
txt(d, 380, E('ENDW', 'ACROSS... UPSIDE DOWN'), 120, fill=tuple(int(v) for v in E('ENDC', '255,190,90').split(',')), stroke=13)
txt(d, 760, 'FOLLOW @CRUSH.MULTIPLY', 84, fill=(255, 215, 60), stroke=11); txt(d, 880, E('FOLL', 'next fix: land it on its wheels'), 56, stroke=7)
for _ in range(int(2.4 * FPS)): endc.save(WK + 'c%04d.png' % k); k += 1
TOT = k / FPS; SR = 44100; A = np.zeros(int(TOT * SR) + SR); rng = np.random.default_rng(3)
def add(t, s):
    i = int(t * SR); A[i:i + len(s)] += s[:max(0, len(A) - i)]
L = int(SR / FPS)
for i, (a, f) in enumerate(seq):   # rolling rumble from the real speed while on a surface, impact thuds from real vertical-velocity jumps
    C = SIMS[a]['cart']; v = abs(C[f][-1]); onground = f == 0 or abs(C[f][2] - C[f - 1][2]) < .01
    add(i / FPS, np.convolve(rng.standard_normal(L), np.ones(40) / 40, 'same') * 5 * min(1, v / 10) * (.6 if onground else .1))
    if 1 < f < len(C) - 1:
        vz0 = (C[f][2] - C[f - 1][2]) * FPS; vz1 = (C[f + 1][2] - C[f][2]) * FPS
        if vz1 - vz0 > 2.5:
            tt = np.arange(int(SR * .5)) / SR; add(i / FPS, min(1, (vz1 - vz0) / 8) * (np.sin(2 * np.pi * 55 * tt) + .6 * np.convolve(rng.standard_normal(len(tt)), np.ones(6) / 6, 'same')) * np.exp(-tt * 10))
    if f == 0 and i > 0:
        tt = np.arange(int(SR * .08)) / SR; add(i / FPS, .4 * np.sin(2 * np.pi * 900 * tt) * np.exp(-tt * 40))
t3 = np.arange(int(SR * 2.2)) / SR; add(len(seq) / FPS + .1, .12 * sum(np.sin(2 * np.pi * f0 * t3) for f0 in (261.6, 329.6, 392.0)) * np.exp(-t3 * 1.2))
A = A[:int(TOT * SR)]; A /= np.max(np.abs(A)) + 1e-9; A *= .9
with wave.open(WK + 'a.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((A * 32767).astype(np.int16).tobytes())
m = subprocess.run(['ffmpeg', '-hide_banner', '-i', WK + 'a.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
I = float([l for l in m.splitlines() if 'I:' in l][-1].split()[1]); G = -15 - I
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', WK + 'c%04d.png', '-i', WK + 'a.wav',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', '30',
                '-af', 'volume=%.1fdB,alimiter=limit=0.89:level=false' % G, '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-shortest', OUT], check=True)
print('OUT', OUT, 'dur %.1f' % TOT, 'frames', len(seq), 'gain', round(G, 1), 'upside', upside(SIMS[-1]))
