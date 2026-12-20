# Compose exp_gravity #1 from Blender frames (/tmp/g3d/fNNNN.png) + sim.json (one plain run of gravity3d.py).
# Text: question, live gravity arrow, FELL OUT n/40 counter, end card. Synth sound at the real flip/hit times. No replay (D80).
import os, sys, json, subprocess, wave, math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
SRC = '/tmp/g3d/'; WK = '/tmp/g3d/comp/'; os.makedirs(WK, exist_ok=True)
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/out/reel.mp4'
os.makedirs(os.path.dirname(OUT), exist_ok=True)
sim = json.load(open(SRC + 'sim.json')); SEQ = sim['seq']; FLIP = sim['flip']; FR = sim['frames']
FPS = 24; NOBJ = 40
# gate fix (D52 v2): open at frame START, just after the first RIGHT flip, zoomed 1.2x toward the window
START = int(os.environ.get('START', 150)); FR = [f for f in FR if f[0] >= START]; NF = len(FR)
Z, X0, Y0 = 1.2, 160, 230
def load(fr):
    im = Image.open(SRC + 'f%04d.png' % fr).convert('RGB').resize((W, H), Image.LANCZOS)
    return im.crop((X0, Y0, X0 + int(W / Z), Y0 + int(H / Z))).resize((W, H), Image.LANCZOS)
FB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
W, H = 1080, 1920
def font(s): return ImageFont.truetype(FB, s)
def txt(d, y, s, size, fill=(255, 255, 255), stroke=10, x=None):
    f = font(size); w = d.textlength(s, font=f)
    d.text(((W - w) / 2 if x is None else x, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))

def gold_out(f): x, z = f[2], f[3]; return x > 2.25 or x < -2.25 or z < -0.25 or z > 4.25
def others_out(f): return f[1] - (1 if gold_out(f) else 0)
GOLD_OUT = gold_out(FR[-1]); FINAL = others_out(FR[-1])
ANG = {'DOWN': 90, 'UP': -90, 'RIGHT': 0, 'LEFT': 180}   # screen angle (deg, y down)

def arrow(d, cx, cy, ang, L=150, col=(255, 210, 40)):
    a = math.radians(ang); ux, uy = math.cos(a), math.sin(a); px, py = -uy, ux
    tip = (cx + ux * L / 2, cy + uy * L / 2); base = (cx - ux * L / 2, cy - uy * L / 2)
    hw, sw, hl = 52, 20, 70
    nk = (tip[0] - ux * hl, tip[1] - uy * hl)
    poly = [(base[0] + px * sw, base[1] + py * sw), (nk[0] + px * sw, nk[1] + py * sw), (nk[0] + px * hw, nk[1] + py * hw), tip,
            (nk[0] - px * hw, nk[1] - py * hw), (nk[0] - px * sw, nk[1] - py * sw), (base[0] - px * sw, base[1] - py * sw)]
    d.polygon(poly, fill=col, outline=(0, 0, 0), width=8)

n = 0
for i, f in enumerate(FR):
    fr = f[0]; k = min((fr - 1) // FLIP, len(SEQ) - 1); since = (fr - 1) - k * FLIP
    im = load(fr)
    d = ImageDraw.Draw(im)
    txt(d, 70, 'GRAVITY FLIPS EVERY 1.5 s', 56, stroke=8)
    txt(d, 140, 'WILL THE GOLD CUBE FALL OUT?', 60, fill=(255, 200, 40))
    txt(d, 828, 'WINDOW', 30, fill=(255, 210, 40), stroke=6, x=915)
    flash = since < 6 and k > 0
    col = (255, 255, 255) if flash else (255, 210, 40)
    arrow(d, 230, 1640, ANG[SEQ[k]], L=170 if flash else 150, col=col)
    txt(d, 1720, 'GRAVITY ' + SEQ[k], 46, stroke=7, x=110)
    oo = others_out(f)
    txt(d, 1560, 'FELL OUT', 50, stroke=7, x=600)
    txt(d, 1615, '%d/%d' % (oo, NOBJ), 110, fill=(255, 90, 70) if oo else (255, 255, 255), stroke=12, x=600)
    if k > 0 and k < len(SEQ) - 1 or (k == len(SEQ) - 1 and since < 30):
        txt(d, 1820, 'FLIP %d/%d' % (k, len(SEQ) - 1), 44, stroke=7)
    if i >= NF - 30:
        txt(d, 820, 'GOLD CUBE ' + ('FELL OUT!' if GOLD_OUT else 'STAYED IN!'), 84, fill=(255, 200, 40), stroke=12)
    im.save(WK + 'c%04d.png' % n); n += 1
NLIVE = n
last = load(FR[-1][0])
last = ImageEnhance.Brightness(last.filter(ImageFilter.GaussianBlur(7))).enhance(.4)
d = ImageDraw.Draw(last)
txt(d, 470, 'GOLD CUBE', 110, fill=(255, 200, 40))
txt(d, 610, 'FELL OUT' if GOLD_OUT else 'STAYED IN', 110)
txt(d, 790, '%d of %d other objects fell out' % (FINAL, NOBJ), 54, stroke=7)
txt(d, 865, '8 flips (last 5 shown) · one plain run', 54, stroke=7)
txt(d, 1050, 'NEXT ROOM: NEW GRAVITY ORDER', 58, fill=(120, 200, 255))
txt(d, 1300, 'FOLLOW @CRUSH.MULTIPLY', 68, fill=(255, 210, 40))
txt(d, 1400, 'a new 3D physics test every day', 52, stroke=7)
for _ in range(int(2.6 * FPS)):
    last.save(WK + 'c%04d.png' % n); n += 1
TOT = n / FPS

SR = 44100; a = np.zeros(int(TOT * SR) + SR); rng = np.random.default_rng(3)
def at(t): return int(t * SR)
def add(t, s):
    i = at(t); a[i:i + len(s)] += s[:max(0, len(a) - i)]
def thud(t, amp=.9, f=60):
    k = np.arange(int(.6 * SR)) / SR
    add(t, amp * (np.sin(2 * np.pi * f * k * (1 - .4 * k)) * np.exp(-k * 7) + .4 * rng.standard_normal(len(k)) * np.exp(-k * 18)))
def clatter(t0, t1, rate, amp=.3):
    for _ in range(int((t1 - t0) * rate)):
        t = rng.uniform(t0, t1); L = int(.05 * SR); k = np.arange(L) / SR; fq = rng.uniform(250, 800)
        add(t, amp * rng.uniform(.3, 1) * (np.sin(2 * np.pi * fq * k) + .5 * rng.standard_normal(L)) * np.exp(-k * 60))
def whoosh(t0, dur=.35, amp=.25):
    L = at(dur); s = np.convolve(rng.standard_normal(L), np.ones(30) / 30, 'same'); add(t0, amp * s * np.sin(np.linspace(0, np.pi, L)))
def ding(t, f=880):
    k = np.arange(int(.4 * SR)) / SR; add(t, .25 * np.sin(2 * np.pi * f * k) * np.exp(-k * 9))
T0 = (START - 1) / FPS
clatter(0.0, .6, 50, .3); thud(0.35, .8)
for k in range(1, len(SEQ)):
    t = k * FLIP / FPS - T0
    if t < 0: continue
    whoosh(t); thud(t + .55, .9); clatter(t + .45, t + 1.2, 55)
prev = 0
for i, f in enumerate(FR):
    o = others_out(f)
    if o > prev: ding(i / FPS, 880 + 60 * min(o, 10))
    prev = o
e0 = NLIVE / FPS; k = np.arange(at(TOT - e0)) / SR
add(e0, .15 * np.sin(2 * np.pi * 330 * k) * np.exp(-k * 1.3))
a = a[:at(TOT)]; a /= np.max(np.abs(a)) + 1e-9; a *= .9
with wave.open(WK + 'a.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())
m = subprocess.run(['ffmpeg', '-hide_banner', '-i', WK + 'a.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
I = float([l for l in m.splitlines() if 'I:' in l][-1].split()[1]); G = -14.5 - I
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', WK + 'c%04d.png', '-i', WK + 'a.wav',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', '30',
                '-af', 'volume=%.1fdB,alimiter=limit=0.89:level=false' % G, '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-shortest', OUT], check=True)
print('OUT', OUT, 'dur %.1f' % TOT, 'gold_out', GOLD_OUT, 'others_out', FINAL, 'seq', SEQ)
