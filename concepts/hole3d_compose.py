# Compose exp_hole reels from hole3d.py frames + sim.json: question from frame 0, block counter, per-block
# verdict (FLUSH / STUCK +x cm) when it settles, own synth thuds at the real landing frames, honest end card.
# usage: SRC=/tmp/hole/ NEXTL='NEXT: a new hole shape' SUBL='a new hole every round' python3 hole3d_compose.py OUT.mp4
import os, sys, json, subprocess, wave, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
SRC = os.environ.get('SRC', '/tmp/hole/'); WK = SRC + 'comp/'; os.makedirs(WK, exist_ok=True)
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/out/reel.mp4'
os.makedirs(os.path.dirname(OUT), exist_ok=True)
NEXTL = os.environ.get('NEXTL', 'NEXT: a new hole shape')
FPS = 24; sim = json.load(open(SRC + 'sim.json')); TOPS = sim['tops']; REL = sim['rel']; NB = len(REL)
FRAMES = sorted(int(f[1:5]) for f in os.listdir(SRC) if f.startswith('f') and f.endswith('.png'))
# landing frame = first frame after release where the top stops falling (drop < 1 cm/frame) below 0.75 m
LAND, SETTLE = [], []
for k in range(NB):
    lf = next(f for f in range(REL[k], len(TOPS)) if TOPS[f][k] < .75 and TOPS[f - 1][k] - TOPS[f][k] < .01)
    # settle = first frame from which the block's top stays within 1 cm of its final value (was land+14: a slow slide showed STUCK)
    st = next(f for f in range(lf, len(TOPS)) if all(abs(TOPS[g][k] - TOPS[-1][k]) < .01 for g in range(f, len(TOPS))))
    LAND.append(lf); SETTLE.append(max(st, min(len(TOPS) - 1, lf + 8)))
FB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
W, H = 1080, 1920
def font(s): return ImageFont.truetype(FB, s)
def txt(d, y, s, size, fill=(255, 255, 255), stroke=10):
    f = font(size); w = d.textlength(s, font=f)
    d.text(((W - w) / 2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
def look(im): return ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.2)).enhance(1.08)
COLN = ['RED', 'ORANGE', 'YELLOW', 'GREEN', 'BLUE']
n = 0; shake = {}
for k in range(NB):
    for j, a in enumerate((14, 8, 3)): shake[LAND[k] + j] = a
for f in FRAMES:
    fi = f - 1
    im = look(Image.open(SRC + 'f%04d.png' % f).convert('RGB').resize((W, H), Image.LANCZOS))
    if fi in shake:
        a = shake[fi]; im = im.crop((a, a, W - a, H - a)).resize((W, H))
    d = ImageDraw.Draw(im)
    txt(d, 120, 'WILL IT CLOSE', 112, fill=(255, 215, 60), stroke=13)
    txt(d, 250, 'THE HOLE?', 112, fill=(255, 215, 60), stroke=13)
    txt(d, 395, '5 blocks · 1 try · real physics', 50, stroke=8)
    cur = max(k for k in range(NB) if REL[k] <= f)
    done = [k for k in range(NB) if SETTLE[k] <= fi]
    inn = sum(1 for k in done if TOPS[SETTLE[k]][k] <= .04)
    txt(d, 1540, 'BLOCK %d / %d' % (cur + 1, NB), 88, stroke=12)
    txt(d, 1650, 'IN THE HOLE: %d' % inn, 64, fill=(140, 255, 150), stroke=9)
    if done:
        k = done[-1]
        if fi - SETTLE[k] < 22:
            top = TOPS[SETTLE[k]][k]
            if top <= .04: txt(d, 1760, '%s: FLUSH' % COLN[k], 70, fill=(140, 255, 150), stroke=10)
            else: txt(d, 1760, '%s: STUCK +%d cm' % (COLN[k], round(top * 100)), 70, fill=(255, 90, 80), stroke=10)
    im.save(WK + 'c%04d.png' % n); n += 1
live_n = n
fin = TOPS[-1]; inn = sum(1 for x in fin if x <= .04); closed = inn == NB
last = Image.open(SRC + 'f%04d.png' % FRAMES[-1]).convert('RGB').resize((W, H), Image.LANCZOS)
last = ImageEnhance.Brightness(last.filter(ImageFilter.GaussianBlur(6))).enhance(.5); d = ImageDraw.Draw(last)
if closed:
    txt(d, 420, 'CLOSED!', 140, fill=(140, 255, 150), stroke=14)
else:
    txt(d, 420, 'JAMMED', 140, fill=(255, 90, 80), stroke=14)
    txt(d, 610, '%d of %d blocks went in' % (inn, NB), 66, stroke=9)
    txt(d, 700, 'the hole stays open', 56, stroke=8)
txt(d, 880, 'Did you call it?', 64, stroke=9)
txt(d, 1080, NEXTL, 64)
txt(d, 1300, 'FOLLOW @CRUSH.MULTIPLY', 68, fill=(255, 215, 60))
txt(d, 1400, os.environ.get('SUBL', 'a new hole every round'), 54, stroke=7)
for i in range(int(2.8 * FPS)): last.save(WK + 'c%04d.png' % n); n += 1
TOT = n / FPS

SR = 44100; a = np.zeros(int(TOT * SR) + SR); rng = np.random.default_rng(7)
def at(t): return int(t * SR)
def add(t, s):
    i = at(t); a[i:i + len(s)] += s[:max(0, len(a) - i)]
def thud(t, amp=1.0, f0=70):
    k = np.arange(int(.7 * SR)) / SR
    body = np.sin(2 * np.pi * f0 * k * (1 + .6 * np.exp(-k * 20))) * np.exp(-k * 9)
    nz = rng.standard_normal(len(k)); nz = np.convolve(nz, np.ones(30) / 30, 'same') * np.exp(-k * 25) * 3
    knock = np.sin(2 * np.pi * 420 * k) * np.exp(-k * 45) * .4
    add(t, amp * (body + nz + knock))
def whoosh(t0, t1, amp=.15):
    k = np.arange(at(t1 - t0)) / SR; nz = rng.standard_normal(len(k)); nz = np.convolve(nz, np.ones(8) / 8, 'same')
    env = np.linspace(0, 1, len(k)) ** 2; add(t0, amp * nz * env)
for k in range(NB):
    whoosh((REL[k] - 1) / FPS, LAND[k] / FPS)
    thud(LAND[k] / FPS, 1.0 if TOPS[SETTLE[k]][k] <= .04 else .8, 70 if TOPS[SETTLE[k]][k] <= .04 else 95)
    top = TOPS[SETTLE[k]][k]; ts = SETTLE[k] / FPS; kk = np.arange(int(.5 * SR)) / SR
    if top <= .04: add(ts, .35 * sum(np.sin(2 * np.pi * f * kk) for f in (660, 990)) * np.exp(-kk * 6))
    else: add(ts, .3 * np.sign(np.sin(2 * np.pi * 110 * kk)) * np.exp(-kk * 8))
e0 = live_n / FPS; kk = np.arange(at(TOT - e0)) / SR
chord = (523.3, 659.3, 784.0) if closed else (220, 261.6, 311.1)
add(e0, .25 * sum(np.sin(2 * np.pi * f * kk) for f in chord) * np.exp(-kk * 1.1))
a = a[:at(TOT)]; a /= np.max(np.abs(a)) + 1e-9; a *= .9
with wave.open(WK + 'a.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())
m = subprocess.run(['ffmpeg', '-hide_banner', '-i', WK + 'a.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
I = float([l for l in m.splitlines() if 'I:' in l][-1].split()[1]); G = -15 - I
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', WK + 'c%04d.png', '-i', WK + 'a.wav',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', '30',
                '-af', 'volume=%.1fdB,alimiter=limit=0.89:level=false' % G, '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-shortest', OUT], check=True)
print('OUT', OUT, 'dur %.1f' % TOT, 'LAND', LAND, 'final', fin, 'in', inn)
