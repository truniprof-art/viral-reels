# Compose exp_hero #1 v2 (driving truck, hero3d2.py) — same as hero3d_compose.py, text adapted. Orig: from Blender frames (/tmp/h3d/fNNNN.png) + sim.json (one plain run of hero3d.py).
# Text: question, live WIND km/h + 10-step meter, lean angle, WHEELS UP / TIPPED, end card with the V2 promise. No replay (D80).
# Wind streaks + camera shake are a 2D visualisation of the wind level (decoration, scaled by the real step).
import os, sys, json, subprocess, wave, math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
SRC = '/tmp/h3d/'; WK = '/tmp/h3d/comp/'; os.makedirs(WK, exist_ok=True)
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/out/reel.mp4'
os.makedirs(os.path.dirname(OUT), exist_ok=True)
sim = json.load(open(SRC + 'sim.json')); SP = sim['speeds']; STEP = sim['step']; FR = sim['frames']
EV = {e[0]: e[1] for e in sim['events']}; LIFT = EV.get('lift'); LAND = sim['landed']
END = int(os.environ.get('END', 290)); START = int(os.environ.get('START', 61))  # open just before the 90 km/h step (gate: early steps had no visible change)
FR = [f for f in FR if START <= f[0] <= END]; T0 = (START - 1) / 24
FPS = 24; W, H = 1080, 1920
FB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
def font(s): return ImageFont.truetype(FB, s)
def txt(d, y, s, size, fill=(255, 255, 255), stroke=10, x=None):
    f = font(size); w = d.textlength(s, font=f)
    d.text(((W - w) / 2 if x is None else x, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
def step_of(fr): return min((fr - 1) // STEP, len(SP) - 1)
TIP_KMH = SP[step_of(LIFT)] if LIFT else None
rng = np.random.default_rng(5)
streaks = [(rng.uniform(0, W), rng.uniform(250, 1500), rng.uniform(.4, 1.0)) for _ in range(90)]
n = 0
for f in FR:
    fr, ph, ang = f; k = step_of(fr); since = (fr - 1) - k * STEP
    lvl = (k + 1) / len(SP)
    im = Image.open(SRC + 'f%04d.png' % fr).convert('RGB').resize((W, H), Image.LANCZOS)
    sh = 3 + 14 * lvl if (LAND is None or fr < LAND) else 0
    if LAND and LAND <= fr < LAND + 8: sh = 40 * (1 - (fr - LAND) / 8)
    dx, dy = int(rng.uniform(-sh, sh)), int(rng.uniform(-sh, sh) * .6)
    im = im.transform((W, H), Image.AFFINE, (1, 0, dx, 0, 1, dy), resample=Image.BILINEAR)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    nst = int(20 + 70 * lvl); vel = 40 + 160 * lvl
    for i, (sx, sy, a) in enumerate(streaks[:nst]):
        x = (sx + fr * vel * a) % (W + 400) - 200; L = 80 + 260 * lvl * a
        od.line([(x - L, sy), (x, sy - L * .05)], fill=(255, 255, 255, int(60 + 90 * a * lvl)), width=3)
    im = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')
    d = ImageDraw.Draw(im)
    txt(d, 70, 'TRUCK V1 vs RISING CROSSWIND', 56, stroke=8)
    txt(d, 150, 'AT WHAT SPEED', 84, fill=(255, 200, 40), stroke=11)
    txt(d, 250, 'DOES IT TIP?', 84, fill=(255, 200, 40), stroke=11)
    flash = since < 6 and k > 0 and (LIFT is None or fr <= LIFT + 6)
    kmh = SP[k] if (LAND is None or fr < LAND + 1) else TIP_KMH
    txt(d, 1500, 'WIND', 52, stroke=7)
    txt(d, 1555, '%d km/h' % SP[k], 150 if flash else 136, fill=(255, 255, 255) if flash else (255, 210, 40), stroke=14)
    x0, seg = 140, 80
    for i in range(len(SP)):
        col = (255, 80, 60) if i >= 6 else (255, 210, 40)
        d.rectangle([x0 + i * seg, 1755, x0 + i * seg + seg - 12, 1795], fill=col if i <= k else (40, 40, 40), outline=(0, 0, 0), width=4)
    txt(d, 1820, 'LEAN %.1f°' % ang, 46, stroke=7)
    if LIFT and LIFT <= fr < (LAND or 10 ** 6):
        txt(d, 400, 'WHEELS UP!', 110, fill=(255, 80, 60), stroke=12)
    if LAND and fr >= LAND:
        txt(d, 380, 'TIPPED AT', 90, stroke=12)
        txt(d, 490, '%d km/h' % TIP_KMH, 130, fill=(255, 80, 60), stroke=14)
    im.save(WK + 'c%04d.png' % n); n += 1
NLIVE = n
last = Image.open(SRC + 'f%04d.png' % FR[-1][0]).convert('RGB').resize((W, H), Image.LANCZOS)
last = ImageEnhance.Brightness(last.filter(ImageFilter.GaussianBlur(7))).enhance(.4)
d = ImageDraw.Draw(last)
if TIP_KMH:
    txt(d, 420, 'V1 TIPPED AT', 100); txt(d, 540, '%d km/h' % TIP_KMH, 140, fill=(255, 80, 60), stroke=14)
else:
    txt(d, 420, 'V1 SURVIVED', 100); txt(d, 540, '%d km/h' % SP[-1], 140, fill=(120, 230, 120), stroke=14)
txt(d, 730, 'empty box truck · 3 t · centre of mass 1.9 m', 46, stroke=6)
txt(d, 850, 'driving at 40 km/h into the crosswind', 46, stroke=6)
txt(d, 790, 'one plain physics run, nothing re-tried', 46, stroke=6)
txt(d, 980, 'NEXT: V2 = SAME TRUCK', 62, fill=(120, 200, 255))
txt(d, 1055, '+ 1.5 t OF BALLAST IN THE FLOOR', 62, fill=(120, 200, 255))
txt(d, 1300, 'FOLLOW @CRUSH.MULTIPLY', 70, fill=(255, 210, 40))
txt(d, 1400, 'to see if V2 survives more wind', 52, stroke=7)
for _ in range(int(2.6 * FPS)):
    last.save(WK + 'c%04d.png' % n); n += 1
TOT = n / FPS

SR = 44100; a = np.zeros(int(TOT * SR) + SR)
def at(t): return int(t * SR)
def add(t, s):
    i = at(t); a[i:i + len(s)] += s[:max(0, len(a) - i)]
# wind bed: low-passed noise, loudness by the real step, until the crash
nz = rng.standard_normal(at(NLIVE / FPS))
for win in (60, 30):
    nz = np.convolve(nz, np.ones(win) / win, 'same')
env = np.array([(step_of(int((i / SR + T0) * FPS) + 1) + 1) / len(SP) for i in range(len(nz))])
gust = 1 + .25 * np.sin(np.arange(len(nz)) / SR * 2 * np.pi * .7)
a[:len(nz)] += 9 * nz * (.25 + .9 * env) * gust
def whoosh(t0, dur=.5, amp=.5):
    L = at(dur); s = np.convolve(rng.standard_normal(L), np.ones(20) / 20, 'same'); add(t0, amp * s * np.sin(np.linspace(0, np.pi, L)))
def creak(t, dur=.7):
    k = np.arange(at(dur)) / SR; add(t, .35 * np.sin(2 * np.pi * (140 + 60 * k) * k) * np.sign(np.sin(2 * np.pi * 9 * k)) * np.exp(-k * 2))
def crash(t):
    k = np.arange(at(1.4)) / SR
    add(t, 1.0 * np.sin(2 * np.pi * 48 * k * (1 - .3 * k)) * np.exp(-k * 4) + .7 * rng.standard_normal(len(k)) * np.exp(-k * 6))
    for _ in range(40):
        tt = t + rng.uniform(0, .9); L = at(.06); kk = np.arange(L) / SR
        add(tt, .25 * (np.sin(2 * np.pi * rng.uniform(300, 1500) * kk) + .5 * rng.standard_normal(L)) * np.exp(-kk * 50))
for k in range(1, len(SP)):
    t = k * STEP / FPS - T0
    if t < 0: continue
    if t < NLIVE / FPS and (LAND is None or t < (LAND - 1) / FPS - T0): whoosh(t)
if LIFT: creak((LIFT - 1) / FPS - T0)
if LAND: crash((LAND - 1) / FPS - T0)
e0 = NLIVE / FPS; k = np.arange(at(TOT - e0)) / SR
add(e0, .15 * np.sin(2 * np.pi * 330 * k) * np.exp(-k * 1.3))
a = a[:at(TOT)]; a /= np.max(np.abs(a)) + 1e-9; a *= .9
with wave.open(WK + 'a.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())
m = subprocess.run(['ffmpeg', '-hide_banner', '-i', WK + 'a.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
I = float([l for l in m.splitlines() if 'I:' in l][-1].split()[1]); G = -15.0 - I
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', WK + 'c%04d.png', '-i', WK + 'a.wav',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', '30',
                '-af', 'volume=%.1fdB,alimiter=limit=0.89:level=false' % G, '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-shortest', OUT], check=True)
print('OUT', OUT, 'dur %.1f' % TOT, 'lift', LIFT, 'land', LAND, 'tip_kmh', TIP_KMH)
