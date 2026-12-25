# Compose exp_pip reels from pip3d.py frames + sim.json. Real speed (every 2nd 48-fps frame), then an honest 0.5x
# replay of the jump (labelled), then an end card that shows the NEXT attempt and its one upgrade (D88 end-card rule).
# usage: SRC=/tmp/pip/fr/ SIM=/tmp/pip/a1/sim.json ATT=1 NEXTUP='LONGER RUN-UP: 3 m -> 5 m' python3 pip3d_compose.py OUT.mp4
import os, sys, json, subprocess, wave, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
SRC = os.environ.get('SRC', '/tmp/pip/fr/'); WK = SRC + 'comp/'; os.makedirs(WK, exist_ok=True)
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/out/reel.mp4'
os.makedirs(os.path.dirname(OUT), exist_ok=True)
sim = json.load(open(os.environ['SIM'])); P = sim['pos']; S = sim['scr']; NF = sim['nf']
LIP, LAND, MADE = sim['lip'], sim['land'], sim['made']; LX0, ZT = sim['lx0'], sim['zt']
ATT = os.environ.get('ATT', '1'); FPS = 24; R = .30
F0 = int(os.environ.get('F0', 9))
# where PIP came down to platform height after the lip: the miss (or clear) distance
cross = next((f for f in range(LIP, NF) if P[f][2] < ZT + R and P[f][2] < P[f - 1][2]), None)
short = LX0 - P[cross][0] if cross is not None else None
FB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'; W, H = 1080, 1920
def font(s): return ImageFont.truetype(FB, s)
def txt(d, y, s, size, fill=(255, 255, 255), stroke=10, x=None):
    f = font(size); w = d.textlength(s, font=f)
    while w > W - 60: size -= 4; f = font(size); w = d.textlength(s, font=f)
    xx = (W - w) / 2 if x is None else min(max(20, x - w / 2), W - 20 - w)
    d.text((xx, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
def look(im): return ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.15)).enhance(1.05)
def base(f):
    return look(Image.open(SRC + 'f%04d.png' % f).convert('RGB').resize((W, H), Image.LANCZOS))
def header(d, replay=False):
    txt(d, 70, 'PIP TRIES AGAIN · ATTEMPT #%s' % ATT, 58, fill=(225, 190, 255), stroke=8)
    txt(d, 150, os.environ.get('HEAD', 'CAN PIP JUMP THE GAP?'), 100, fill=(255, 215, 60), stroke=12)
    txt(d, 285, os.environ.get('SUBH', 'gap 3 m · run-up 3 m · real physics, one run'), 46, stroke=7)
    if replay: txt(d, 360, 'REPLAY · 0.5x SLOW MOTION', 56, fill=(140, 230, 255), stroke=8)
def callout(d, f):
    if MADE and LAND and f >= LAND:
        txt(d, 1420, 'HE MADE IT!', 120, fill=(120, 255, 140), stroke=14)
    elif not MADE and LAND and f >= LAND:
        txt(d, 1400, 'SPLAT!', 150, fill=(255, 110, 160), stroke=15)
        if short is not None: txt(d, 1575, 'short by %.1f m' % short, 70, fill=(255, 240, 120), stroke=9)
    elif LIP and LIP <= f < (LAND or NF):
        txt(d, 1450, 'AIRBORNE...', 96, stroke=12)
seq = []   # (render frame, replay?)
live = list(range(F0, NF + 1, 2)); seq += [(f, False) for f in live]
rep = list(range(LIP - 8, min(NF, LAND + 13) + 1)); seq += [(f, True) for f in rep]
n = 0
for f, rp in seq:
    im = base(f); d = ImageDraw.Draw(im); header(d, rp)
    x, y = S[f - 1]
    if 0 < x < 1 and .2 < y < .95: txt(d, int(y * H) - 250, 'PIP', 50, fill=(225, 190, 255), stroke=7, x=int(x * W))
    callout(d, f); im.save(WK + 'c%04d.png' % n); n += 1
live_n = len(live); rep_n = len(rep)
# end card: blurred last frame + the next attempt as the open question
last = ImageEnhance.Brightness(base(live[-1]).filter(ImageFilter.GaussianBlur(9))).enhance(.45); d = ImageDraw.Draw(last)
txt(d, 230, 'ATTEMPT #%s: %s' % (ATT, 'MADE IT' if MADE else 'FAILED'), 74, fill=(255, 110, 160) if not MADE else (120, 255, 140), stroke=10)
if short is not None and not MADE: txt(d, 330, 'short by %.1f m' % short, 56, stroke=8)
txt(d, 520, 'ATTEMPT #%d' % (int(ATT) + 1), 120, fill=(255, 215, 60), stroke=14)
txt(d, 680, os.environ.get('NEXTUP', 'LONGER RUN-UP: 3 m -> 5 m'), 64, fill=(140, 230, 255), stroke=9)
txt(d, 790, os.environ.get('NEXTQ', 'WILL PIP MAKE IT?'), 92, stroke=12)
txt(d, 1180, 'FOLLOW @CRUSH.MULTIPLY', 76, fill=(255, 215, 60))
txt(d, 1290, os.environ.get('SUBL', 'to see attempt #2 — PIP never gives up'), 52, stroke=7)
for i in range(int(3.0 * FPS)): last.save(WK + 'c%04d.png' % n); n += 1
TOT = n / FPS

SR = 44100; a = np.zeros(int(TOT * SR) + SR); rng = np.random.default_rng(5)
def at(t): return int(t * SR)
def add(t, s):
    i = at(t)
    if i >= len(a) or t < 0: return
    s = s[:len(a) - i]; a[i:i + len(s)] += s
def boing(t, f0, amp):
    kk = np.arange(int(.32 * SR)) / SR; f = f0 * (1 + 1.2 * np.exp(-kk * 18)); ph = 2 * np.pi * np.cumsum(f) / SR
    add(t, amp * np.sin(ph) * (1 + .3 * np.sin(2 * np.pi * 14 * kk)) * np.exp(-kk * 11))
def whoosh(t, dur=.5, amp=.25):
    kk = np.arange(int(dur * SR)) / SR; nz = rng.normal(0, 1, len(kk)); nz = np.convolve(nz, np.ones(30) / 30, 'same')
    add(t, amp * nz * np.sin(np.pi * kk / dur))
def splat(t):
    kk = np.arange(int(.35 * SR)) / SR; nz = rng.normal(0, 1, len(kk)); nz = np.convolve(nz, np.ones(12) / 12, 'same')
    add(t, .6 * nz * np.exp(-kk * 14)); boing(t, 110, .5)
def trombone(t):
    for j, f0 in enumerate((233, 220, 208, 196)):
        dur = .32 if j < 3 else .9; kk = np.arange(int(dur * SR)) / SR; f = f0 * (1 - (.04 * kk / dur if j == 3 else 0)) * (1 + .01 * np.sin(2 * np.pi * 5 * kk))
        ph = 2 * np.pi * np.cumsum(f) / SR; add(t + j * .34, .18 * (np.sin(ph) + .5 * np.sin(2 * ph) + .3 * np.sin(3 * ph)) * np.minimum(1, kk * 30) * np.exp(-kk * 1.5))
def tl_live(f): return (f - F0) / 2 / FPS
def tl_rep(f): return (live_n + (f - rep[0])) / FPS
def events(tl, fr_lo, fr_hi, slow):
    last_t = -1
    for f in range(max(fr_lo, 2), min(fr_hi, NF - 1)):
        az = (P[f][2] - 2 * P[f - 1][2] + P[f - 2][2]) * 48 * 48 + 9.81
        t = tl(f)
        if az > 60 and t - last_t > .12 and f < (LAND or NF): boing(t, 300 * (.7 if slow else 1), min(.45, .1 + az / 700)); last_t = t
    whoosh(tl(LIP), .6 if slow else .4)
    if LAND and fr_lo <= LAND <= fr_hi: splat(tl(LAND)) if not MADE else boing(tl(LAND), 400, .5)
events(tl_live, F0, NF, False); events(tl_rep, rep[0], rep[-1], True)
# rolling rumble on the ramp (live part only, until the lip)
kk = np.arange(at(tl_live(LIP))) / SR; nz = np.convolve(rng.normal(0, 1, len(kk)), np.ones(200) / 200, 'same')
add(0, .5 * nz * np.minimum(1, kk / .3) * np.minimum(1, kk * 0 + 1))
def pluck(t, f0, amp=.10, dur=.45):
    N = int(SR / f0); buf = rng.uniform(-1, 1, N); out = np.zeros(int(dur * SR))
    for i in range(len(out)):
        out[i] = buf[i % N]; buf[i % N] = .996 * .5 * (buf[i % N] + buf[(i + 1) % N])
    add(t, amp * out)
notes = [392, 440, 494, 523, 587, 523, 494, 440]
t = 0; i = 0
while t < tl_live(LIP): pluck(t, notes[i % 8]); t += .2; i += 1
if not MADE: trombone((live_n + rep_n) / FPS - .2)
e0 = (live_n + rep_n) / FPS + .9; kk = np.arange(at(2.0)) / SR
add(e0, .2 * sum(np.sin(2 * np.pi * f * kk) for f in (293.7, 370.0, 440.0, 587.3)) * np.exp(-kk * 1.4))
a = a[:at(TOT)]; a /= np.max(np.abs(a)) + 1e-9; a *= .9
with wave.open(WK + 'a.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())
m = subprocess.run(['ffmpeg', '-hide_banner', '-i', WK + 'a.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
I = float([l for l in m.splitlines() if 'I:' in l][-1].split()[1]); G = -15 - I
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', WK + 'c%04d.png', '-i', WK + 'a.wav',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', '30',
                '-af', 'volume=%.1fdB,alimiter=limit=0.89:level=false' % G, '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-shortest', OUT], check=True)
print('OUT', OUT, 'dur %.1f' % TOT, 'made', MADE, 'short', short, 'live', live_n, 'rep', rep_n, 'landT %.2f' % tl_live(LAND))
