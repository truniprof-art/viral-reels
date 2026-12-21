# Compose exp_chime #4 FINAL (V4: V1 settings + lip 25->30 deg, the one change) — adapted from chime3d3_compose.py; end = marble hit the outside of the cup wall (missed); real time 1x, no replay
# Compose exp_chime #1 from chime3d.py frames + sim.json: text, live plate counter, chime notes at the sim's real hit frames.
import os, sys, json, math, subprocess, wave, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
SRC = '/tmp/ch4/'; WK = '/tmp/ch4/comp/'; os.makedirs(WK, exist_ok=True)
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/out/reel.mp4'
os.makedirs(os.path.dirname(OUT), exist_ok=True)
FPS = 24; F1 = int(os.environ.get('F1', 244)); S0 = 1; SPD = 1.0   # real time from frame 1 (marble already rolling)
sim = json.load(open(SRC + 'sim.json')); P = sim['pos']; PL = sim['plates']
FB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
W, H = 1080, 1920
def font(s): return ImageFont.truetype(FB, s)
def txt(d, y, s, size, fill=(255, 255, 255), stroke=10):
    f = font(size); w = d.textlength(s, font=f)
    d.text(((W - w) / 2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))

# hits from the sim (speed jumps); classify plate landing vs wall knock vs ground
v = [math.dist(P[i], P[i - 1]) * FPS for i in range(1, len(P))]
hits = []; top = -1
for i in range(2, F1 - 1):
    if abs(v[i] - v[i - 1]) > .6 and (not hits or i + 1 - hits[-1][0] > 2):
        f = i + 1; x, _, z = P[f - 1]
        kind, k = 'wall', -1
        for j, p in enumerate(PL):
            zs = p['z'] - (x - p['cx']) * math.tan(math.radians(18)) * (1 if p['dir'] > 0 else -1)
            if abs(z - (zs + .04 + .18)) < .12 and j > top: kind, k = 'plate', j
        if kind == 'plate': top = k
        elif z < .3: kind = 'ground'
        elif abs(x) < 1.2 and abs(x) < 1.8: kind = 'lip' if x < -1.5 else 'wall'
        hits.append((f, kind, k))
LAND = next(f for f in range(1, len(P)) if all(math.dist(P[g], P[-1]) < .005 for g in range(f - 1, len(P))))
hits = [h for h in hits if h[0] < LAND]
print('hits', hits, 'land', LAND)
reached = {}   # frame -> plates reached so far
cur = 0
for f in range(1, F1 + 1):
    for h in hits:
        if h[0] == f and h[1] == 'plate': cur = max(cur, h[2] + 1)
    reached[f] = cur

n = 0
def look(im): return ImageEnhance.Contrast(ImageEnhance.Color(ImageEnhance.Brightness(im).enhance(1.15)).enhance(1.35)).enhance(1.1)
cupim = Image.open('/tmp/cup4/f0001.png').convert('RGB').crop((50, 230, 346, 470)).resize((420, 340), Image.LANCZOS)
INS = Image.new('RGB', (432, 352), (255, 205, 50)); INS.paste(cupim, (6, 6))
SEQ = []; q = S0
while q <= F1: SEQ.append(int(round(q))); q += SPD
for f in SEQ + [F1] * 20:
    im = look(Image.open(SRC + 'f%04d.png' % f).convert('RGB').resize((W, H), Image.LANCZOS)); d = ImageDraw.Draw(im)
    if f < LAND:
        im.paste(INS, (W - 432 - 40, 380)); d = ImageDraw.Draw(im)
        fz = font(44); d.text((W - 432 - 40 + 20, 690), 'TARGET', font=fz, fill=(255, 205, 50), stroke_width=7, stroke_fill=(0, 0, 0))
    txt(d, 150, 'WILL IT LAND IN', 74)
    txt(d, 245, 'THE GOLD CUP?', 92, fill=(255, 205, 50))
    if f < LAND:
        txt(d, 1560, 'PLATE %d / 6' % max(1, reached[f]), 96, stroke=12)
    else:
        txt(d, 1500, 'MISSED!', 150, fill=(255, 80, 60), stroke=14)
        txt(d, 1680, 'hit the outside of the cup wall', 52, stroke=8)
    txt(d, 1800, 'V4 FINAL · lip 25° to 30° · real physics · real time', 40, stroke=7)
    im.save(WK + 'c%04d.png' % n); n += 1
live_n = n
last = Image.open(SRC + 'f%04d.png' % F1).convert('RGB').resize((W, H), Image.LANCZOS)
last = ImageEnhance.Brightness(last.filter(ImageFilter.GaussianBlur(6))).enhance(.45); d = ImageDraw.Draw(last)
txt(d, 400, 'CHIME RUN: 4 TRIES', 96, fill=(255, 205, 50))
txt(d, 540, '0 LANDINGS', 110, fill=(255, 90, 70))
txt(d, 740, 'V1 short · V2 stuck · V3 jammed', 54, stroke=7)
txt(d, 815, 'V4: lip 25° to 30° = short again', 54, stroke=7)
txt(d, 890, 'One run each, no tuning. Series closed.', 50, stroke=7)
txt(d, 1060, 'NEXT: NAME THE TUNE', 72)
txt(d, 1150, 'a marble plays a song you know', 54, stroke=7)
txt(d, 1330, 'FOLLOW @CRUSH.MULTIPLY', 68, fill=(255, 205, 50))
txt(d, 1430, 'to guess the first tune', 54, stroke=7)
for i in range(int(2.6 * FPS)): last.save(WK + 'c%04d.png' % n); n += 1
TOT = n / FPS

SR = 44100; a = np.zeros(int(TOT * SR) + SR); rng = np.random.default_rng(3)
def at(t): return int(t * SR)
def add(t, s):
    i = at(t); a[i:i + len(s)] += s[:max(0, len(a) - i)]
NOTES = [1046.5, 880.0, 784.0, 659.3, 587.3, 523.3]   # C6 A5 G5 E5 D5 C5 (pentatonic, plate 1 highest)
def chime(t, f, amp=.6):
    k = np.arange(int(2.0 * SR)) / SR
    s = (np.sin(2 * np.pi * f * k) * np.exp(-k * 2.2) + .35 * np.sin(2 * np.pi * f * 2.76 * k) * np.exp(-k * 6)
         + .15 * np.sin(2 * np.pi * f * 5.4 * k) * np.exp(-k * 12))
    add(t, amp * s * np.minimum(1, k * 800))
def knock(t, amp=.45):
    k = np.arange(int(.12 * SR)) / SR
    add(t, amp * (np.sin(2 * np.pi * 180 * k) + .5 * rng.standard_normal(len(k))) * np.exp(-k * 45))
def thud(t, amp=.8):
    k = np.arange(int(.5 * SR)) / SR
    add(t, amp * (np.sin(2 * np.pi * 70 * k) * np.exp(-k * 9) + .3 * rng.standard_normal(len(k)) * np.exp(-k * 30)))
for f, kind, k in hits:
    if f < S0: continue
    t = (f - S0) / SPD / FPS
    if kind == 'plate': chime(t, NOTES[k])
    elif kind in ('wall', 'lip'): knock(t)
    else: knock(t)
# soft rolling noise while on plates
roll = np.convolve(rng.standard_normal(at((LAND - S0) / SPD / FPS)), np.ones(200) / 200, 'same') * .25
a[:len(roll)] += roll
e0 = live_n / FPS; k = np.arange(at(TOT - e0)) / SR
add(e0, .2 * (np.sin(2 * np.pi * 392 * k) + np.sin(2 * np.pi * 311 * k)) * np.exp(-k * 1.0))
a = a[:at(TOT)]; a /= np.max(np.abs(a)) + 1e-9; a *= .9
with wave.open(WK + 'a.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())
m = subprocess.run(['ffmpeg', '-hide_banner', '-i', WK + 'a.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
I = float([l for l in m.splitlines() if 'I:' in l][-1].split()[1]); G = -15 - I
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', WK + 'c%04d.png', '-i', WK + 'a.wav',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', '30',
                '-af', 'volume=%.1fdB,alimiter=limit=0.89:level=false' % G, '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-shortest', OUT], check=True)
print('OUT', OUT, 'dur %.1f' % TOT, 'land frame', LAND)
