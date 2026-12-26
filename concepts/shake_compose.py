# Compose exp_shake reels from shake_render.py frames + shake_sim.py json: question + PICK A LEVEL from frame 0, live LEVEL n/LMAX
# meter with the real table amplitude, BRICKS DOWN counter, call-outs, short end card (no replay, D89).
# usage: SRC=out/shf SIM=out/shake1.json LAST=243 python3 shake_compose.py OUT.mp4  (env BUILD WHYL NEXTL FOLL)
import os, sys, json, math, subprocess, wave, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
E = os.environ.get; SRC = E('SRC', 'out/shf'); WK = SRC + '/comp/'; os.makedirs(WK, exist_ok=True); OUT = sys.argv[1]
S = json.load(open(E('SIM', 'out/shake1.json'))); P = S['params']; FPS = 24; LAST = int(E('LAST', 243)); LMAX = P['LMAX']; LDUR = P['LDUR']
NBR = len(S['bricks']) - 1; ft = [v for v in S['fallen_t'][:NBR] if v is not None]; CAP = S['capfall']
CAPL = None if CAP is None else min(LMAX, int(CAP / LDUR) + 1); BUILD = E('BUILD', 'BRICK TOWER')
FB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'; W, H = 1080, 1920
def font(s): return ImageFont.truetype(FB, s)
def txt(d, y, s, size, fill=(255, 255, 255), stroke=10, x=None):
    f = font(size); w = d.textlength(s, font=f)
    while w > W - 60: size -= 4; f = font(size); w = d.textlength(s, font=f)
    d.text(((W - w) / 2 if x is None else x, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
def look(im): return ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.15)).enhance(1.06)
def frame(f):
    t = f / FPS; L = min(LMAX, int(t / LDUR) + 1)
    im = look(Image.open('%s/f%04d.jpg' % (SRC, f)).convert('RGB').resize((W, H), Image.LANCZOS)); d = ImageDraw.Draw(im)
    txt(d, 90, 'WHAT LEVEL DROPS', 96, fill=(255, 215, 60), stroke=12); txt(d, 205, 'THE GOLD BLOCK?', 96, fill=(255, 215, 60), stroke=12)
    txt(d, 322, '%s on a shake table · PICK A LEVEL 1-%d' % (BUILD.lower(), LMAX), 46, stroke=7)
    # level meter (right side)
    x0, y0, bh = 950, 520, 64
    for k in range(LMAX):
        y = y0 + (LMAX - 1 - k) * (bh + 8); on = k < L; c = (int(80 + 175 * k / (LMAX - 1)), int(230 - 190 * k / (LMAX - 1)), 40) if on else (40, 40, 40)
        d.rectangle([x0, y, x0 + 90, y + bh], fill=c, outline=(0, 0, 0), width=5); txt(d, y + 2, str(k + 1), 40, stroke=5, x=x0 + 30 - (12 if k >= 9 else 0))
    pulse = 1 + .18 * max(0, 1 - (t % LDUR) / .25)
    capdown = CAP is not None and t >= CAP
    if not capdown:
        txt(d, 1480, 'LEVEL %d' % L, int(120 * pulse), stroke=13)
        txt(d, 1625, 'table moves ±%g mm, %g times a second' % (round(L * P['AMP'] * 1000, 1), P['FREQ']), 52, fill=(140, 230, 255), stroke=7)
        nd = sum(1 for v in ft if v <= t)
        if nd: txt(d, 1360, '%s DOWN: %d / %d' % (E('PIECE', 'BRICKS'), nd, NBR), 78, fill=(255, 120, 80), stroke=10)
        elif L >= 3: txt(d, 1380, 'still standing...', 64, stroke=8)
    else:
        txt(d, 1440, 'GOLD BLOCK DOWN', 112, fill=(120, 255, 140), stroke=13); txt(d, 1580, 'AT LEVEL %d!' % CAPL, 112, fill=(120, 255, 140), stroke=13)
    return im
n = 0
for f in range(LAST + 1): frame(f).save(WK + 'c%04d.png' % n); n += 1
endc = Image.open('%s/f%04d.jpg' % (SRC, LAST)).convert('RGB').resize((W, H), Image.LANCZOS)
endc = ImageEnhance.Brightness(endc.filter(ImageFilter.GaussianBlur(8))).enhance(.45); d = ImageDraw.Draw(endc)
txt(d, 360, 'LEVEL %d' % CAPL if CAPL else 'IT SURVIVED', 150, fill=(120, 255, 140), stroke=14)
txt(d, 540, E('WHYL', 'loose bricks: friction holds until level 7'), 50, stroke=7)
txt(d, 800, E('NEXTL', 'NEXT BUILD: a timber frame'), 62, fill=(140, 230, 255), stroke=8)
txt(d, 980, 'FOLLOW @CRUSH.MULTIPLY', 84, fill=(255, 215, 60), stroke=11)
txt(d, 1090, E('FOLL', 'to see which build lasts longest'), 54, stroke=7)
for i in range(int(2.6 * FPS)): endc.save(WK + 'c%04d.png' % n); n += 1
TOT = n / FPS; SR = 44100; a = np.zeros(int(TOT * SR) + SR); rng = np.random.default_rng(5)
def add(t, s):
    i = int(t * SR); a[i:i + len(s)] += s[:max(0, len(a) - i)]
def clunk(amp, f0=220, dec=30, L=.25):
    n_ = int(SR * L); tt = np.arange(n_) / SR; s = sum(np.sin(2 * np.pi * f0 * m * tt) / m for m in (1, 2.3, 4.1)) * np.exp(-tt * dec)
    return amp * (s + .7 * rng.standard_normal(n_) * np.exp(-tt * 90))
tt = np.arange(int((LAST + 1) / FPS * SR)) / SR; lev = np.minimum(LMAX, (tt / LDUR).astype(int) + 1)
hum = (lev / LMAX) * (np.sin(2 * np.pi * 50 * tt) * .6 + np.sin(2 * np.pi * 100 * tt) * .2) * (.6 + .4 * np.abs(np.sin(2 * np.pi * P['FREQ'] * tt)))
rat = np.convolve(rng.standard_normal(len(tt)), np.ones(8) / 8, 'same') * (lev / LMAX) ** 2 * .5
a[:len(tt)] += .12 * hum + .25 * rat
for k in range(1, LMAX):
    if k * LDUR < (LAST + 1) / FPS: add(k * LDUR, clunk(.25, 880 + 60 * k, 40, .15))
for v in ft:
    if v < (LAST + 1) / FPS: add(v + .05, clunk(.35, rng.uniform(150, 260), 25, .3))
if CAP is not None:
    n_ = int(SR * 1.2); t2 = np.arange(n_) / SR; add(CAP + .08, .5 * sum(np.sin(2 * np.pi * f * t2) for f in (523, 1308, 2210)) * np.exp(-t2 * 4))
L2 = int(SR * 2.2); t3 = np.arange(L2) / SR; add((LAST + 1) / FPS + .1, .12 * sum(np.sin(2 * np.pi * f * t3) for f in (261.6, 329.6, 392.0)) * np.exp(-t3 * 1.2))
a = a[:int(TOT * SR)]; a /= np.max(np.abs(a)) + 1e-9; a *= .9
with wave.open(WK + 'a.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())
m = subprocess.run(['ffmpeg', '-hide_banner', '-i', WK + 'a.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
I = float([l for l in m.splitlines() if 'I:' in l][-1].split()[1]); G = -15 - I
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', WK + 'c%04d.png', '-i', WK + 'a.wav',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', '30',
                '-af', 'volume=%.1fdB,alimiter=limit=0.89:level=false' % G, '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-shortest', OUT], check=True)
print('OUT', OUT, 'dur %.1f' % TOT, 'cap level', CAPL, 'bricks down by end', sum(1 for v in ft if v <= LAST / FPS))
