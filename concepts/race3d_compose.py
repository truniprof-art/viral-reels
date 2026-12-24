# Compose exp_race reels from race3d.py frames + sim.json: 'WHICH SHAPE WINS?' + 'PICK ONE' from frame 0,
# name tags that follow the shapes, placing chips, honest 0.5x SLOW MOTION label, photo-finish freeze, end card with the why.
# usage: SRC=/tmp/race/fr/ SIM=/tmp/race/s2/sim.json SKIP=8 python3 race3d_compose.py OUT.mp4
import os, sys, json, subprocess, wave, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
SRC = os.environ.get('SRC', '/tmp/race/fr/'); WK = SRC + 'comp/'; os.makedirs(WK, exist_ok=True)
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/out/reel.mp4'
os.makedirs(os.path.dirname(OUT), exist_ok=True)
sim = json.load(open(os.environ.get('SIM', SRC + 'sim.json'))); P = sim['pos']; S = sim['scr']; FIN = sim['fin']
SKIP = int(os.environ.get('SKIP', 8)); LAST = int(os.environ.get('LAST', 178)); FPS = 24; SFPS = sim['fps']
NAMES = os.environ.get('NAMES', 'BALL,WHEEL,HEX,BOX').split(',')
CRGB = [(240, 50, 40), (255, 150, 20), (40, 200, 80), (40, 120, 250)]
WHY = [os.environ.get('WHY1', 'Ball beats wheel: less of its weight sits far'), os.environ.get('WHY2', 'from its centre, so less energy goes into spinning.'),
       os.environ.get('WHY3', 'Hex loses speed at every edge. Box can only slide.')]
NEXTL = os.environ.get('NEXTL', 'NEXT RACE: new shapes, same slope')
order = sorted(range(4), key=lambda k: FIN[k] if FIN[k] is not None else 1e9)
place = {k: i for i, k in enumerate(order)}
ORD = ['1st', '2nd', '3rd', '4th']
TIE = os.environ.get('TIE')   # Ep207: all shapes cross on the same sim frame -> no places, 'DEAD HEAT' text
if TIE: ORD = ['TIE'] * 4
FB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
W, H = 1080, 1920
def font(s): return ImageFont.truetype(FB, s)
def txt(d, y, s, size, fill=(255, 255, 255), stroke=10, x=None):
    f = font(size); w = d.textlength(s, font=f)
    while w > W - 60: size -= 4; f = font(size); w = d.textlength(s, font=f)
    xx = (W - w) / 2 if x is None else min(max(20, x - w / 2), W - 20 - w)
    d.text((xx, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
def look(im): return ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.12)).enhance(1.05)
def chips(d, fi, final=False):
    x0 = 50; sz = 230; gap = (W - 2 * x0 - 4 * sz) / 3; y = 1640
    for k in range(4):
        x = x0 + k * (sz + gap); done = FIN[k] is not None and FIN[k] <= fi
        d.rounded_rectangle((x, y, x + sz, y + 190), 24, fill=CRGB[k], outline=(255, 255, 255) if done else (0, 0, 0), width=8 if done else 5)
        f = font(50); w = d.textlength('%d %s' % (k + 1, NAMES[k]), font=f)
        d.text((x + (sz - w) / 2, y + 18), '%d %s' % (k + 1, NAMES[k]), font=f, fill=(255, 255, 255), stroke_width=5, stroke_fill=(0, 0, 0))
        if done or final:
            f = font(72); s = ORD[place[k]]; w = d.textlength(s, font=f)
            d.text((x + (sz - w) / 2, y + 85), s, font=f, fill=(255, 240, 120) if place[k] == 0 else (255, 255, 255), stroke_width=6, stroke_fill=(0, 0, 0))
def frame(fi, freeze=False):
    im = look(Image.open(SRC + 'f%04d.png' % (fi + 1)).convert('RGB').resize((W, H), Image.LANCZOS)); d = ImageDraw.Draw(im)
    txt(d, 90, os.environ.get('HEAD', 'WHICH SHAPE WINS?'), 112, fill=(255, 215, 60), stroke=13)
    txt(d, 230, os.environ.get('SUBH', 'same slope · same weight · nobody pushes'), 50, stroke=8)
    txt(d, 305, 'PICK ONE: 1, 2, 3 or 4', 62, fill=(140, 230, 255), stroke=9)
    for k in range(4):   # name tags that follow the shapes
        x, y = S[fi][k]
        if 0 < x < 1 and .12 < y < .95 and not (FIN[k] is not None and fi > FIN[k] + 10):
            txt(d, int(y * H) - 150, '%d' % (k + 1), 60, fill=CRGB[k], stroke=8, x=int(x * W))
    if not freeze and fi >= RS: txt(d, 1540, 'SLOW MOTION 0.5x', 42, fill=(230, 230, 230), stroke=6)
    fresh = [k for k in range(4) if FIN[k] is not None and 0 <= fi - FIN[k] < 30]
    if freeze:
        txt(d, 1380, 'PHOTO FINISH', 92, fill=(255, 255, 255), stroke=12)
    elif fresh:
        k = fresh[-1]
        if TIE: txt(d, 1400, 'DEAD HEAT!', 110, fill=(255, 240, 120), stroke=12)
        else: txt(d, 1400, '%s %s' % (ORD[place[k]], NAMES[k]), 96, fill=CRGB[k], stroke=12)
    chips(d, fi)
    return im
RS = int(os.environ.get('RS', SKIP))   # v2 (Ep206): real speed (every 2nd sim frame) until RS, then 0.5x slow motion
SEQ = list(range(SKIP, RS, 2)) + list(range(RS, LAST))
n = 0; fins = []
FZP = int(os.environ.get('FZP', 0))   # freeze on the closest pair: places FZP and FZP+1
FZ = int(os.environ.get('FREEZE', FIN[order[FZP + 1]]))   # freeze when the later of that pair crosses
for fi in SEQ:
    frame(fi).save(WK + 'c%04d.png' % n); n += 1
    if fi == FZ:
        gap = (FIN[order[FZP + 1]] - FIN[order[FZP]]) / SFPS
        im = frame(fi, freeze=True); d = ImageDraw.Draw(im)
        txt(d, 1490, TIE if TIE else '%s beats %s by %.2f s' % (NAMES[order[FZP]], NAMES[order[FZP + 1]], gap), 60, fill=(255, 240, 120), stroke=8)
        fins.append(n / FPS)
        for i in range(int(1.2 * FPS)): im.save(WK + 'c%04d.png' % n); n += 1
live_n = n
last = Image.open(SRC + 'f%04d.png' % LAST).convert('RGB').resize((W, H), Image.LANCZOS)
last = ImageEnhance.Brightness(last.filter(ImageFilter.GaussianBlur(7))).enhance(.45); d = ImageDraw.Draw(last)
txt(d, 170, 'RESULT', 90, fill=(255, 215, 60), stroke=12)
for i, k in enumerate(order):
    txt(d, 300 + i * 110, '%s  %s  (%.2f s)' % (ORD[i], NAMES[k], float(os.environ.get('TT', FIN[k] / SFPS))), 78, fill=CRGB[k], stroke=10)
for i, s in enumerate(WHY): txt(d, 790 + i * 70, s, 44, stroke=7)
txt(d, 1050, 'Did your pick win?', 64, stroke=9)
txt(d, 1160, NEXTL, 54, stroke=8)
txt(d, 1300, 'FOLLOW @CRUSH.MULTIPLY', 72, fill=(255, 215, 60))
txt(d, 1400, os.environ.get('SUBL', 'real 3D physics races, explained'), 52, stroke=7)
chips(d, LAST, final=True)
for i in range(int(3.8 * FPS)): last.save(WK + 'c%04d.png' % n); n += 1
TOT = n / FPS

SR = 44100; a = np.zeros(int(TOT * SR) + SR); rng = np.random.default_rng(5)
def at(t): return int(t * SR)
def add(t, s):
    i = at(t); a[i:i + len(s)] += s[:max(0, len(a) - i)]
# map composed frames back to sim frames for the rumble envelope
smap = []
for fi in SEQ:
    smap.append(fi)
    if fi == FZ: smap += [None] * int(1.2 * FPS)
sp = [np.mean([abs(P[min(f + 1, len(P) - 1)][k][1] - P[f][k][1]) for k in range(4)]) * SFPS if f is not None else 0 for f in smap]
nz = np.convolve(rng.standard_normal(len(a)), np.ones(60) / 60, 'same') * 5
env = np.zeros(len(a))
for i, v in enumerate(sp): env[at(i / FPS):at((i + 1) / FPS)] = min(1, v / 6)
env = np.convolve(env, np.ones(3000) / 3000, 'same'); a += .35 * nz * env
def ding(t, f0, amp=.4):
    kk = np.arange(int(.8 * SR)) / SR; add(t, amp * sum(np.sin(2 * np.pi * f0 * m * kk) / m for m in (1, 2, 3)) * np.exp(-kk * 5))
for k in range(4):   # finish dings (higher = better place)
    if FIN[k] is not None and FIN[k] >= SKIP and min(smap, key=lambda f: abs(f - FIN[k]) if f is not None else 1e9) is not None:
        idx = min((i for i, f in enumerate(smap) if f is not None), key=lambda i: abs(smap[i] - FIN[k])); ding(idx / FPS, [880, 660, 523, 440][place[k]])
for t in fins:   # camera-shutter click on the photo finish
    kk = np.arange(int(.12 * SR)) / SR; add(t, .6 * rng.standard_normal(len(kk)) * np.exp(-kk * 60))
e0 = live_n / FPS; kk = np.arange(at(2.5)) / SR
add(e0 + .1, .25 * sum(np.sin(2 * np.pi * f * kk) for f in (261.6, 329.6, 392.0, 523.3)) * np.exp(-kk * 1.2))
a = a[:at(TOT)]; a /= np.max(np.abs(a)) + 1e-9; a *= .9
with wave.open(WK + 'a.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())
m = subprocess.run(['ffmpeg', '-hide_banner', '-i', WK + 'a.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
I = float([l for l in m.splitlines() if 'I:' in l][-1].split()[1]); G = -15 - I
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', WK + 'c%04d.png', '-i', WK + 'a.wav',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', '30',
                '-af', 'volume=%.1fdB,alimiter=limit=0.89:level=false' % G, '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-shortest', OUT], check=True)
print('OUT', OUT, 'dur %.1f' % TOT, 'FIN', FIN, 'order', [NAMES[k] for k in order], 'freeze', FZ)
