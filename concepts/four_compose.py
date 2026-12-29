# Compose exp_shake #9 PICK YOUR COLOUR (D94 text rule: 1 title line + status chips + LEVEL meter; one outcome call-out; end card 3 lines).
# Reads shake_render.py frames + four_timeline.py json (sim time per output frame, slow-motion flags).
# usage: SRC=out/fourf SIM=out/four92r.json python3 four_compose.py OUT.mp4  (env TITLE NEXTL)
import os, sys, json, subprocess, wave, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
E = os.environ.get; SRC = E('SRC'); WK = SRC + '/comp/'; os.makedirs(WK, exist_ok=True); OUT = sys.argv[1]
S = json.load(open(E('SIM'))); P = S['params']; T = S['t']; SL = S['slow']; NF = len(T); CF = S['capfall']; TEAMS = S['teams']; FPS = 24
LST, LMAX, LDUR = P['LSTART'], P['LMAX'], P['LDUR']; LV = lambda t: min(LMAX, int(t / LDUR) + LST)
COL = [(255, 80, 70), (90, 150, 255), (90, 230, 110), (255, 215, 50)]
order = sorted(range(4), key=lambda k: (CF[k] is None, CF[k] or 0)); win = order[-1] if CF[order[-1]] is None or all(c is not None for c in CF) else None
win = order[-1]; WN = TEAMS[win]
FB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'; W, H = 1080, 1920
def font(s): return ImageFont.truetype(FB, s)
def txt(d, y, s, size, fill=(255, 255, 255), stroke=10, cx=None):
    f = font(size); w = d.textlength(s, font=f)
    while w > W - 60: size -= 4; f = font(size); w = d.textlength(s, font=f)
    x = (W - w) / 2 if cx is None else max(20, min(W - 20 - w, cx - w / 2))
    d.text((x, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
def look(im): return ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.1)).enhance(1.05)
def frame(f):
    t = T[f]; L = LV(t)
    im = look(Image.open('%s/f%04d.jpg' % (SRC, f)).convert('RGB').resize((W, H), Image.LANCZOS)); d = ImageDraw.Draw(im)
    txt(d, 70, E('TITLE', 'PICK ONE: WHICH FALLS LAST?'), 84, fill=(255, 255, 255), stroke=12)
    cw = 236
    for k in range(4):
        x0 = 30 + k * (cw + 20); out = CF[k] is not None and t >= CF[k] and k != win
        d.rounded_rectangle([x0, 200, x0 + cw, 290], 18, fill=(60, 60, 60) if out else COL[k], outline=(0, 0, 0), width=6)
        txt(d, 212, 'OUT' if out else TEAMS[k], 52 if out else 48, fill=(200, 200, 200) if out else (255, 255, 255), stroke=7, cx=x0 + cw / 2)
    if SL[f]: txt(d, 320, 'SLOW MOTION 4x', 54, fill=(140, 230, 255), stroke=8)
    if CF[win] is not None and t >= CF[win] - 1e-6 or (f == NF - 1):
        txt(d, 1180, '%s WINS!' % WN, 130, fill=COL[win], stroke=14)
    x0, y0, n = 60, 1700, LMAX - LST + 1; cw2 = (W - 120 - 6 * (n - 1)) / n
    for k in range(n):
        on = LST + k <= L; c = (int(80 + 175 * k / (n - 1)), int(230 - 190 * k / (n - 1)), 40) if on else (40, 40, 40)
        d.rectangle([x0 + k * (cw2 + 6), y0, x0 + k * (cw2 + 6) + cw2, y0 + 70], fill=c, outline=(0, 0, 0), width=5)
        txt(d, y0 + 6, str(LST + k), 38, stroke=5, cx=x0 + k * (cw2 + 6) + cw2 / 2)
    txt(d, 1560, 'LEVEL %d' % L, 104, stroke=12)
    return im
n = 0
for f in range(NF): frame(f).save(WK + 'c%04d.png' % n); n += 1
endc = Image.open('%s/f%04d.jpg' % (SRC, NF - 1)).convert('RGB').resize((W, H), Image.LANCZOS)
endc = ImageEnhance.Brightness(endc.filter(ImageFilter.GaussianBlur(8))).enhance(.45); d = ImageDraw.Draw(endc)
txt(d, 520, '%s IS CHAMPION' % WN, 120, fill=COL[win], stroke=14)
txt(d, 720, E('NEXTL', 'NEXT: %s vs the pyramid champion' % WN.lower().capitalize()), 62, fill=(140, 230, 255), stroke=8)
txt(d, 900, 'FOLLOW @CRUSH.MULTIPLY', 88, fill=(255, 215, 60), stroke=11)
for i in range(int(2.6 * FPS)): endc.save(WK + 'c%04d.png' % n); n += 1
TOT = n / FPS; SR = 44100; a = np.zeros(int(TOT * SR) + SR); rng = np.random.default_rng(9)
def ot(ev):   # output time of a sim-time event
    for f in range(NF):
        if T[f] >= ev: return f / FPS
    return None
def add(t, s):
    i = int(t * SR); a[i:i + len(s)] += s[:max(0, len(a) - i)]
def clunk(amp, f0=220, dec=30, L=.25):
    n_ = int(SR * L); tt = np.arange(n_) / SR; s = sum(np.sin(2 * np.pi * f0 * m * tt) / m for m in (1, 2.3, 4.1)) * np.exp(-tt * dec)
    return amp * (s + .7 * rng.standard_normal(n_) * np.exp(-tt * 90))
VT = NF / FPS; tt = np.arange(int(VT * SR)) / SR; fi = np.minimum(NF - 1, (tt * FPS).astype(int)); st = np.array(T)[fi]; sl = np.array(SL)[fi]
lev = np.minimum(LMAX, (st / LDUR).astype(int) + LST); ph = 2 * np.pi * np.cumsum(np.where(sl, .25, 1.)) / SR
hum = (lev / LMAX) * (np.sin(50 * ph) * .6 + np.sin(100 * ph) * .2) * (.6 + .4 * np.abs(np.sin(P['FREQ'] * ph)))
rat = np.convolve(rng.standard_normal(len(tt)), np.ones(8) / 8, 'same') * (lev / LMAX) ** 2 * .5 * np.where(sl, .5, 1)
a[:len(tt)] += .12 * hum + .25 * rat
for k in range(LST + 1, LMAX + 1):
    o = ot((k - LST) * LDUR)
    if o is not None: add(o, clunk(.25, 880 + 60 * k, 40, .15))
for v in S['fallen_t']:
    if v is not None:
        o = ot(v)
        if o is not None: add(o + .03, clunk(.3, rng.uniform(150, 260), 25 if True else 25, .3))
for k in range(4):
    if CF[k] is not None:
        o = ot(CF[k]); n_ = int(SR * 1.2); t2 = np.arange(n_) / SR
        if o is not None: add(o + .03, (.6 if k == win else .35) * sum(np.sin(2 * np.pi * f * t2) for f in ((523, 1308, 2210) if k == win else (196, 247))) * np.exp(-t2 * 4))
L2 = int(SR * 2.2); t3 = np.arange(L2) / SR; add(VT + .1, .12 * sum(np.sin(2 * np.pi * f * t3) for f in (261.6, 329.6, 392.0)) * np.exp(-t3 * 1.2))
a = a[:int(TOT * SR)]; a /= np.max(np.abs(a)) + 1e-9; a *= .9
with wave.open(WK + 'a.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())
m = subprocess.run(['ffmpeg', '-hide_banner', '-i', WK + 'a.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
I = float([l for l in m.splitlines() if 'I:' in l][-1].split()[1]); G = -15 - I
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', WK + 'c%04d.png', '-i', WK + 'a.wav',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', '30',
                '-af', 'volume=%.1fdB,alimiter=limit=0.89:level=false' % G, '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-shortest', OUT], check=True)
print('OUT', OUT, 'dur %.1f' % TOT, 'order', [TEAMS[k] for k in order], CF)
