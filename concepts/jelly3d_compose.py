# Compose exp_jelly reels from jelly3d.py frames + sim.json: 'WHO GETS THROUGH THE GAP?' + 'PICK A JELLY' from frame 0,
# name tags that follow the blobs, finish / jam call-outs, season points table on the end card. Real speed (no slow motion).
# usage: SRC=/tmp/jelly/fr/ SIM=/tmp/jelly/s52/sim.json F0=4 LAST=176 python3 jelly3d_compose.py OUT.mp4
import os, sys, json, subprocess, wave, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
SRC = os.environ.get('SRC', '/tmp/jelly/fr/'); WK = SRC + 'comp/'; os.makedirs(WK, exist_ok=True)
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/out/reel.mp4'
os.makedirs(os.path.dirname(OUT), exist_ok=True)
sim = json.load(open(os.environ.get('SIM', SRC + 'sim.json'))); P = sim['pos']; S = sim['scr']; FIN = sim['fin']; NAMES = sim['names']
F0 = int(os.environ.get('F0', 4)); LAST = int(os.environ.get('LAST', 176)); FPS = 24
RACE = os.environ.get('RACE', '1')
CRGB = [(255, 60, 70), (255, 165, 20), (70, 225, 90), (60, 140, 255)]
PTS = [3, 2, 1]   # points rule fixed before the run: 1st 3, 2nd 2, 3rd 1, 4th / stuck 0
SEASON = json.loads(os.environ.get('SEASON', '{}'))   # earlier races' points
# sub-frame finish time (linear interpolation across the finish line) — decides photo finishes on the same frame
FT = {}
for k in range(4):
    if FIN[k] is not None and 'finy' in sim and FIN[k] > 0:
        y0, y1 = P[FIN[k] - 1][k][1], P[FIN[k]][k][1]; FT[k] = FIN[k] + (y0 - sim['finy']) / (y0 - y1)
    elif FIN[k] is not None: FT[k] = float(FIN[k])
order = sorted([k for k in range(4) if FIN[k] is not None], key=lambda k: FT[k])
stuck = [k for k in range(4) if FIN[k] is None]
pts = {k: (PTS[i] if i < 3 else 0) for i, k in enumerate(order)}
for k in stuck: pts[k] = 0
tot = {k: SEASON.get(NAMES[k], 0) + pts[k] for k in range(4)}
JAMF = int(os.environ.get('JAMF', 135))   # frame from which the jam call-out shows (only if someone is stuck)
FB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
W, H = 1080, 1920
def font(s): return ImageFont.truetype(FB, s)
def txt(d, y, s, size, fill=(255, 255, 255), stroke=10, x=None):
    f = font(size); w = d.textlength(s, font=f)
    while w > W - 60: size -= 4; f = font(size); w = d.textlength(s, font=f)
    xx = (W - w) / 2 if x is None else min(max(20, x - w / 2), W - 20 - w)
    d.text((xx, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
def look(im): return ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.15)).enhance(1.05)
def chips(d, fi):
    x0 = 40; sz = 235; gap = (W - 2 * x0 - 4 * sz) / 3; y = 1650
    for k in range(4):
        x = x0 + k * (sz + gap); done = FIN[k] is not None and FIN[k] <= fi
        d.rounded_rectangle((x, y, x + sz, y + 170), 28, fill=CRGB[k], outline=(255, 255, 255) if done else (0, 0, 0), width=8 if done else 5)
        f = font(46); w = d.textlength(NAMES[k], font=f)
        d.text((x + (sz - w) / 2, y + 16), NAMES[k], font=f, fill=(255, 255, 255), stroke_width=5, stroke_fill=(0, 0, 0))
        s = 'THROUGH!' if done else ('STUCK' if (k in stuck and fi >= JAMF) else '')
        if s:
            f = font(44); w = d.textlength(s, font=f)
            d.text((x + (sz - w) / 2, y + 90), s, font=f, fill=(255, 240, 120) if done else (255, 255, 255), stroke_width=5, stroke_fill=(0, 0, 0))
def frame(fi):
    im = look(Image.open(SRC + 'f%04d.png' % (fi + 1)).convert('RGB').resize((W, H), Image.LANCZOS)); d = ImageDraw.Draw(im)
    txt(d, 70, 'JELLY SEASON · RACE %s' % RACE, 56, fill=(255, 190, 230), stroke=8)
    txt(d, 150, os.environ.get('HEAD', 'WHO GETS THROUGH THE GAP?'), 96, fill=(255, 215, 60), stroke=12)
    txt(d, 280, os.environ.get('SUBH', 'one gap · one jelly at a time · nobody pushes'), 44, stroke=7)
    txt(d, 345, 'PICK A JELLY', 66, fill=(140, 230, 255), stroke=9)
    for k in range(4):
        x, y = S[fi][k]
        if 0 < x < 1 and .25 < y < .93:
            txt(d, int(y * H) - 175, NAMES[k], 44, fill=CRGB[k], stroke=7, x=int(x * W))
    fresh = [k for k in range(4) if FIN[k] is not None and 0 <= fi - FIN[k] < 30]
    pf = [(a, b) for a, b in zip(order, order[1:]) if FIN[a] == FIN[b] and 0 <= fi - FIN[a] < 36]
    if pf:
        a_, b_ = pf[-1]; txt(d, 1420, 'PHOTO FINISH!', 104, fill=(255, 255, 255), stroke=13)
        txt(d, 1550, '%s beats %s by %.3f s' % (NAMES[a_], NAMES[b_], (FT[b_] - FT[a_]) / FPS), 56, fill=CRGB[a_], stroke=8)
    elif fresh:
        k = fresh[-1]; txt(d, 1450, '%s IS THROUGH!' % NAMES[k], 92, fill=CRGB[k], stroke=12)
    elif stuck and fi >= JAMF:
        txt(d, 1430, 'JAMMED!', 120, fill=(255, 255, 255), stroke=14)
        txt(d, 1565, '%d jellies stuck in the gate' % len(stuck), 54, fill=(255, 240, 120), stroke=8)
    chips(d, fi)
    return im
n = 0
for fi in range(F0 - 1, LAST):
    frame(fi).save(WK + 'c%04d.png' % n); n += 1
live_n = n
last = Image.open(SRC + 'f%04d.png' % LAST).convert('RGB').resize((W, H), Image.LANCZOS)
last = ImageEnhance.Brightness(last.filter(ImageFilter.GaussianBlur(8))).enhance(.4); d = ImageDraw.Draw(last)
txt(d, 140, 'JELLY SEASON · TABLE', 84, fill=(255, 215, 60), stroke=12)
txt(d, 250, 'after race %s · 1st = 3 pts, 2nd = 2, 3rd = 1, stuck = 0' % RACE, 40, stroke=6)
for i, k in enumerate(sorted(range(4), key=lambda k: -tot[k])):
    d.rounded_rectangle((120, 340 + i * 125, W - 120, 340 + i * 125 + 105), 24, fill=CRGB[k], outline=(0, 0, 0), width=5)
    f = font(62); d.text((160, 352 + i * 125), NAMES[k], font=f, fill=(255, 255, 255), stroke_width=6, stroke_fill=(0, 0, 0))
    s = '%d pts' % tot[k]; w = d.textlength(s, font=f)
    d.text((W - 160 - w, 352 + i * 125), s, font=f, fill=(255, 255, 255), stroke_width=6, stroke_fill=(0, 0, 0))
txt(d, 880, os.environ.get('NOTE', 'Who did you pick?'), 62, stroke=9)
txt(d, 980, os.environ.get('NEXTL', 'RACE 2: a new course'), 58, fill=(140, 230, 255), stroke=8)
txt(d, 1130, 'FOLLOW @CRUSH.MULTIPLY', 74, fill=(255, 215, 60))
txt(d, 1235, os.environ.get('SUBL', 'to see who wins Jelly Season'), 54, stroke=7)
for i in range(int(3.6 * FPS)): last.save(WK + 'c%04d.png' % n); n += 1
TOT = n / FPS

SR = 44100; a = np.zeros(int(TOT * SR) + SR); rng = np.random.default_rng(7)
def at(t): return int(t * SR)
def add(t, s):
    i = at(t)
    if i >= len(a): return
    s = s[:len(a) - i]; a[i:i + len(s)] += s
def boing(t, f0, amp):
    kk = np.arange(int(.32 * SR)) / SR; f = f0 * (1 + 1.2 * np.exp(-kk * 18)); ph = 2 * np.pi * np.cumsum(f) / SR
    add(t, amp * np.sin(ph) * (1 + .3 * np.sin(2 * np.pi * 14 * kk)) * np.exp(-kk * 11))
base = [330, 262, 392, 220]
for k in range(4):   # a boing on every real landing (vertical acceleration spike in the baked run)
    last_t = -1
    for fi in range(F0, LAST - 1):
        az = (P[fi + 1][k][2] - 2 * P[fi][k][2] + P[fi - 1][k][2]) * FPS * FPS + 9.81
        t = (fi - F0 + 1) / FPS
        if az > 60 and t - last_t > .12: boing(t, base[k], min(.5, .1 + az / 600)); last_t = t
def pluck(t, f0, amp=.12, dur=.5):   # Karplus-Strong plucked string for a light bed
    N = int(SR / f0); buf = rng.uniform(-1, 1, N); out = np.zeros(int(dur * SR))
    for i in range(len(out)):
        out[i] = buf[i % N]; buf[i % N] = .996 * .5 * (buf[i % N] + buf[(i + 1) % N])
    add(t, amp * out)
chords = [(262, 330, 392), (196, 247, 294), (220, 262, 330), (175, 220, 262)]
t = 0; i = 0
while t < live_n / FPS:
    c = chords[(i // 4) % 4]; pluck(t, c[i % 3] * (2 if i % 4 == 3 else 1)); t += .25; i += 1
for k in order:
    tt = (FIN[k] - F0 + 1) / FPS
    for j, f in enumerate((523, 659, 784, 1047)):
        kk = np.arange(int(.5 * SR)) / SR; add(tt + j * .07, .25 * np.sin(2 * np.pi * f * kk) * np.exp(-kk * 6))
if stuck:   # sad trombone-ish slide when the jam is called
    tt = (JAMF - F0 + 1) / FPS; kk = np.arange(int(.9 * SR)) / SR; f = 220 * (1 - .25 * kk / .9)
    add(tt, .3 * np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.exp(-kk * 2.5) * .5)
e0 = live_n / FPS; kk = np.arange(at(2.5)) / SR
add(e0 + .1, .22 * sum(np.sin(2 * np.pi * f * kk) for f in (261.6, 329.6, 392.0, 523.3)) * np.exp(-kk * 1.2))
a = a[:at(TOT)]; a /= np.max(np.abs(a)) + 1e-9; a *= .9
with wave.open(WK + 'a.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())
m = subprocess.run(['ffmpeg', '-hide_banner', '-i', WK + 'a.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
I = float([l for l in m.splitlines() if 'I:' in l][-1].split()[1]); G = -15 - I
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', WK + 'c%04d.png', '-i', WK + 'a.wav',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', '30',
                '-af', 'volume=%.1fdB,alimiter=limit=0.89:level=false' % G, '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-shortest', OUT], check=True)
print('OUT', OUT, 'dur %.1f' % TOT, 'FIN', FIN, 'order', [NAMES[k] for k in order], 'stuck', [NAMES[k] for k in stuck], 'pts', tot)
