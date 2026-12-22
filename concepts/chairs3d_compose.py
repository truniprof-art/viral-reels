# Compose exp_chairs reels from chairs3d.py frames + sim.json: 'MUSICAL CHAIRS / PICK A COLOUR' from frame 0,
# colour chips (IN when a block drops below the deck for good), own synth slide + thuds, honest end card.
# usage: SRC=/tmp/chairs/ SKIP=6 NEXTL='...' python3 chairs3d_compose.py OUT.mp4
import os, sys, json, subprocess, wave, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
SRC = os.environ.get('SRC', '/tmp/chairs/'); WK = SRC + 'comp/'; os.makedirs(WK, exist_ok=True)
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/out/reel.mp4'
os.makedirs(os.path.dirname(OUT), exist_ok=True)
SKIP = int(os.environ.get('SKIP', 6)); NEXTL = os.environ.get('NEXTL', 'NEXT ROUND: a new board')
FPS = 24; sim = json.load(open(SRC + 'sim.json')); P = sim['pos']; NB = 5; NF = sim['nf']
COLN = ['RED', 'ORANGE', 'YELLOW', 'GREEN', 'BLUE']
CRGB = [(240, 40, 30), (255, 130, 20), (250, 210, 30), (40, 200, 80), (30, 110, 245)]
# IN frame = first frame from which the block's centre stays below the deck (w < -0.15) to the end
INF = []
for k in range(NB):
    f = next((f for f in range(NF) if all(P[g][k][2] < -.15 for g in range(f, NF))), None); INF.append(f)
FB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
W, H = 1080, 1920
def font(s): return ImageFont.truetype(FB, s)
def txt(d, y, s, size, fill=(255, 255, 255), stroke=10):
    f = font(size); w = d.textlength(s, font=f)
    while w > W - 60: size -= 4; f = font(size); w = d.textlength(s, font=f)
    d.text(((W - w) / 2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
def look(im): return ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.15)).enhance(1.06)
def chips(d, fi, final=False):
    x0 = 90; sz = 150; gap = (W - 2 * x0 - 5 * sz) / 4
    for k in range(NB):
        x = x0 + k * (sz + gap); y = 1600
        isin = INF[k] is not None and INF[k] <= fi
        d.rounded_rectangle((x, y, x + sz, y + sz), 22, fill=CRGB[k], outline=(0, 0, 0), width=6)
        if isin: d.text((x + 40, y + 22), 'IN', font=font(70), fill=(255, 255, 255), stroke_width=6, stroke_fill=(0, 0, 0))
        elif final: d.text((x + 30, y + 22), 'OUT', font=font(54), fill=(255, 255, 255), stroke_width=6, stroke_fill=(0, 0, 0))
n = 0; shake = {}
for k in range(NB):
    if INF[k] is not None:
        for j, a in enumerate((12, 7, 3)): shake[INF[k] + j] = a
for fi in range(SKIP, NF):
    im = look(Image.open(SRC + 'f%04d.png' % (fi + 1)).convert('RGB').resize((W, H), Image.LANCZOS))
    if fi in shake:
        a = shake[fi]; im = im.crop((a, a, W - a, H - a)).resize((W, H))
    d = ImageDraw.Draw(im)
    txt(d, 100, 'MUSICAL CHAIRS', 116, fill=(255, 215, 60), stroke=13)
    txt(d, 240, os.environ.get('SUB2', '5 blocks · 4 holes · 1 run'), 54, stroke=8)
    txt(d, 320, 'PICK A COLOUR — who is left out?', 54, fill=(255, 255, 255), stroke=8)
    inn = sum(1 for k in range(NB) if INF[k] is not None and INF[k] <= fi)
    txt(d, 1470, 'IN A HOLE: %d / 4' % inn, 76, fill=(140, 255, 150), stroke=10)
    chips(d, fi)
    fresh = [k for k in range(NB) if INF[k] is not None and 0 <= fi - INF[k] < 20]
    if fresh: txt(d, 1780, '%s IS IN!' % COLN[fresh[-1]], 70, fill=CRGB[fresh[-1]], stroke=10)
    im.save(WK + 'c%04d.png' % n); n += 1
live_n = n
out = [COLN[k] for k in range(NB) if INF[k] is None]
last = Image.open(SRC + 'f%04d.png' % NF).convert('RGB').resize((W, H), Image.LANCZOS)
last = ImageEnhance.Brightness(last.filter(ImageFilter.GaussianBlur(6))).enhance(.5); d = ImageDraw.Draw(last)
txt(d, 300, 'OUT:', 110, fill=(255, 90, 80), stroke=13)
txt(d, 440, ' + '.join(out), 110, fill=(255, 255, 255), stroke=13)
if os.environ.get('OUTL1'):
    txt(d, 620, os.environ['OUTL1'], 54, stroke=8); txt(d, 700, os.environ.get('OUTL2', ''), 54, stroke=8)
elif len(out) > 1:
    txt(d, 620, 'stuck on the edge —', 60, stroke=8)
    txt(d, 700, '%d hole%s stayed empty' % (len(out) - 1, 's' if len(out) > 2 else ''), 60, stroke=8)
txt(d, 860, 'Did your colour make it?', 64, stroke=9)
txt(d, 1040, NEXTL, 60)
txt(d, 1240, 'FOLLOW @CRUSH.MULTIPLY', 68, fill=(255, 215, 60))
txt(d, 1340, os.environ.get('SUBL', 'pick a colour every round'), 54, stroke=7)
chips(d, NF, final=True)
for i in range(int(3.0 * FPS)): last.save(WK + 'c%04d.png' % n); n += 1
TOT = n / FPS

SR = 44100; a = np.zeros(int(TOT * SR) + SR); rng = np.random.default_rng(11)
def at(t): return int(t * SR)
def add(t, s):
    i = at(t); a[i:i + len(s)] += s[:max(0, len(a) - i)]
# slide rumble while the blocks move fast (speed from positions)
sp = np.array([np.mean([np.hypot(P[f][k][0] - P[f - 1][k][0], P[f][k][1] - P[f - 1][k][1]) for k in range(NB)]) for f in range(1, NF)])
nz = np.convolve(rng.standard_normal(len(a)), np.ones(40) / 40, 'same') * 4
env = np.zeros(len(a))
for i, f in enumerate(range(SKIP, NF - 1)):
    env[at(i / FPS):at((i + 1) / FPS)] = min(1, sp[f] / .2)
env = np.convolve(env, np.ones(2000) / 2000, 'same'); a += .25 * nz * env
def thud(t, amp=1.0, f0=75):
    k = np.arange(int(.6 * SR)) / SR
    body = np.sin(2 * np.pi * f0 * k * (1 + .6 * np.exp(-k * 20))) * np.exp(-k * 9)
    knock = np.sin(2 * np.pi * 380 * k) * np.exp(-k * 45) * .5
    add(t, amp * (body + knock))
# wall hit: biggest drop in speed around the stop wall
hit = int(np.argmax(-np.diff(sp))) + 1
if hit >= SKIP: thud((hit - SKIP) / FPS, .8, 110)
for k in range(NB):
    if INF[k] is not None and INF[k] >= SKIP:
        t = (INF[k] - SKIP) / FPS; thud(t, 1.0)
        kk = np.arange(int(.5 * SR)) / SR; add(t + .05, .3 * sum(np.sin(2 * np.pi * f * kk) for f in (660, 990)) * np.exp(-kk * 6))
e0 = live_n / FPS; kk = np.arange(at(TOT - e0)) / SR
add(e0, .3 * np.sign(np.sin(2 * np.pi * 110 * kk[:SR // 2])) * np.exp(-kk[:SR // 2] * 6))
add(e0 + .3, .22 * sum(np.sin(2 * np.pi * f * kk[:-at(.3)]) for f in (261.6, 329.6, 392.0)) * np.exp(-kk[:-at(.3)] * 1.0))
a = a[:at(TOT)]; a /= np.max(np.abs(a)) + 1e-9; a *= .9
with wave.open(WK + 'a.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())
m = subprocess.run(['ffmpeg', '-hide_banner', '-i', WK + 'a.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
I = float([l for l in m.splitlines() if 'I:' in l][-1].split()[1]); G = -15 - I
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', WK + 'c%04d.png', '-i', WK + 'a.wav',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', '30',
                '-af', 'volume=%.1fdB,alimiter=limit=0.89:level=false' % G, '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-shortest', OUT], check=True)
print('OUT', OUT, 'dur %.1f' % TOT, 'IN frames', INF, 'out', out, 'wallhit', hit)
