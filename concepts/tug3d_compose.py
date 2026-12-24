# Compose exp_tug reels from tug3d.py frames + sim.json: 'WHO WINS THE PULL?' + both carts' engine/weight + PICK ONE
# from frame 0, live pull meter in kN (from the physics rows), WHEELS SPINNING call-out, leader text, win freeze, end card with the why.
# usage: SRC=/tmp/tug/fr/ SIM=/tmp/tug/s/sim.json python3 tug3d_compose.py OUT.mp4
import os, sys, json, subprocess, wave, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
SRC = os.environ.get('SRC', '/tmp/tug/fr/'); WK = SRC + 'comp/'; os.makedirs(WK, exist_ok=True)
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/out/reel.mp4'; os.makedirs(os.path.dirname(OUT), exist_ok=True)
sim = json.load(open(os.environ.get('SIM', '/tmp/tug/s/sim.json')))
NF, NL, FPS, WIN = sim['nf'], sim['nlive'], sim['fps'], sim['win']; C = sim['carts']
NAMES = [c[0] for c in C]; CRGB = [tuple(int(v) for v in c.split(',')) for c in os.environ.get('CRGB', '235,70,45;50,120,250').split(';')]
FMAX = max(max(sim['fL']), max(sim['fR'])) / 1000
FB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'; W, H = 1080, 1920
def font(s): return ImageFont.truetype(FB, s)
def txt(d, y, s, size, fill=(255, 255, 255), stroke=10, x=None):
    f = font(size); w = d.textlength(s, font=f)
    while w > W - 60: size -= 4; f = font(size); w = d.textlength(s, font=f)
    xx = (W - w) / 2 if x is None else min(max(20, x - w / 2), W - 20 - w)
    d.text((xx, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
def look(im): return ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.35)).enhance(1.08)
def cards(d):
    for k in range(2):
        x0 = 40 if k == 0 else W // 2 + 15; x1 = x0 + W // 2 - 55
        d.rounded_rectangle((x0, 420, x1, 640), 26, fill=CRGB[k], outline=(0, 0, 0), width=6)
        cx = (x0 + x1) // 2
        txt(d, 428, '%d %s' % (k + 1, NAMES[k]), 64, stroke=7, x=cx)
        txt(d, 515, 'ENGINE %d kN' % round(C[k][2] / 1000), 44, stroke=6, x=cx)
        txt(d, 570, 'WEIGHT %g t' % (C[k][1] / 1000), 44, stroke=6, x=cx)
def meter(d, fi):
    fL, fR = sim['fL'][fi] / 1000, sim['fR'][fi] / 1000
    txt(d, 1560, 'REAL PULL ON THE ROPE', 44, fill=(230, 230, 230), stroke=6)
    for k, f_ in ((0, fL), (1, fR)):
        y = 1630 + k * 95; d.rounded_rectangle((60, y, 1020, y + 75), 18, fill=(20, 20, 20), outline=(0, 0, 0), width=4)
        ww = int(700 * min(1, f_ / (FMAX * 1.1))); d.rounded_rectangle((70, y + 8, 70 + max(ww, 14), y + 67), 14, fill=CRGB[k])
        d.text((80, y + 6), NAMES[k], font=font(46), fill=(255, 255, 255), stroke_width=5, stroke_fill=(0, 0, 0))
        s = '%.1f kN' % f_; ff = font(52); d.text((1005 - d.textlength(s, font=ff), y + 2), s, font=ff, fill=(255, 255, 255), stroke_width=6, stroke_fill=(0, 0, 0))
def frame(fi, freeze=False):
    im = look(Image.open(SRC + 'f%04d.png' % (fi + 1)).convert('RGB').resize((W, H), Image.LANCZOS)); d = ImageDraw.Draw(im)
    txt(d, 70, 'WHO WINS THE PULL?', 108, fill=(255, 215, 60), stroke=13)
    txt(d, 205, os.environ.get('SUBH', 'TUG CUP · MATCH 1 · tied back to back'), 48, stroke=8)
    txt(d, 280, 'PICK ONE: %s or %s' % tuple(NAMES), 62, fill=(140, 230, 255), stroke=9)
    cards(d)
    x = sim['x'][fi]; live = fi < NL
    if live and not freeze:
        sl = [sim['sL'][fi], sim['sR'][fi]]
        for k in range(2):
            if sl[k]:
                px, py = sim['scr'][fi][k]; txt(d, int(py * H) - 40, 'WHEELS SPINNING!', 50, fill=(255, 240, 120), stroke=8, x=int(px * W))
        if abs(x) > .03: txt(d, 1430, '%s LEADS' % NAMES[1 if x > 0 else 0], 84, fill=CRGB[1 if x > 0 else 0], stroke=11)
    if freeze or not live: txt(d, 1400, '%s WINS!' % NAMES[WIN], 120, fill=CRGB[WIN], stroke=13)
    meter(d, min(fi, NL - 1))
    return im
n = 0
for fi in range(NL): frame(fi).save(WK + 'c%04d.png' % n); n += 1
live_n = n; win_t = n / FPS
for fi in range(NL, NF): frame(fi, True).save(WK + 'c%04d.png' % n); n += 1
last = Image.open(SRC + 'f%04d.png' % NF).convert('RGB').resize((W, H), Image.LANCZOS)
last = ImageEnhance.Brightness(last.filter(ImageFilter.GaussianBlur(7))).enhance(.42); d = ImageDraw.Draw(last)
txt(d, 140, '%s WINS' % NAMES[WIN], 110, fill=CRGB[WIN], stroke=12)
txt(d, 280, os.environ.get('LINE2') or ('in %.1f s · %s led for the first %.1f s' % (sim['tend'], NAMES[1 - WIN], float(os.environ.get('LEADT', 1.7)))), 48, stroke=7)
WHY = os.environ.get('WHY', "ROCKET's engine is 3.5x stronger, but tyres|can only push the ground as hard as the weight|on them: 0.7 t grips 6.2 kN, then they SPIN|and grip drops to 4.1 kN. BRICK's 2.4 t grips|all 7 kN. Grip beats power.").split('|')
for i, s in enumerate(WHY): txt(d, 400 + i * 72, s, 50, stroke=7)
txt(d, 790, 'simple physics model: rigid rope, grip = friction x weight', 36, fill=(210, 210, 210), stroke=5)
txt(d, 900, 'Did your pick win?', 66, stroke=9)
txt(d, 1010, os.environ.get('NEXTL', 'MATCH 2: two new carts · winners meet in the final'), 48, stroke=7)
txt(d, 1160, 'FOLLOW @CRUSH.MULTIPLY', 76, fill=(255, 215, 60))
txt(d, 1265, os.environ.get('SUBL', 'to see who wins the Tug Cup'), 54, stroke=7)
for i in range(int(4.2 * FPS)): last.save(WK + 'c%04d.png' % n); n += 1
TOT = n / FPS

SR = 44100; a = np.zeros(int(TOT * SR) + SR); rng = np.random.default_rng(9)
def at(t): return int(t * SR)
def add(t, s):
    i = at(t); a[i:i + len(s)] += s[:max(0, len(a) - i)]
tt = np.arange(at(win_t)) / SR
fl = np.interp(tt, np.arange(NL) / FPS, [v / (FMAX * 1000) for v in sim['fL'][:NL]]); fr_ = np.interp(tt, np.arange(NL) / FPS, [min(1, v / (FMAX * 1000)) for v in sim['fR'][:NL]])
slR = np.interp(tt, np.arange(NL) / FPS, [float(v) for v in sim['sR'][:NL]]); slL = np.interp(tt, np.arange(NL) / FPS, [float(v) for v in sim['sL'][:NL]])
def saw(f): ph = np.cumsum(f) / SR; return 2 * (ph % 1) - 1
a[:len(tt)] += .22 * saw(55 + 35 * fl) * (.4 + .6 * fl)            # left engine: low rumble
a[:len(tt)] += .14 * saw(120 + 160 * fr_ + 90 * slR) * (.4 + .6 * fr_)  # right engine: higher whine, revs up when its wheels spin
nz = rng.standard_normal(len(tt)); sq = np.convolve(nz, np.ones(4) / 4, 'same')
a[:len(tt)] += .25 * sq * np.maximum(slR, slL) * (1 + .3 * np.sin(2 * np.pi * 9 * tt))   # tyre screech/dirt
kk = np.arange(at(1.0)) / SR; add(win_t, .45 * sum(np.sin(2 * np.pi * f * kk) / m for m, f in ((1, 523.3), (2, 659.3), (3, 784.0))) * np.exp(-kk * 3))
add(live_n / FPS + (NF - NL) / FPS + .1, .2 * sum(np.sin(2 * np.pi * f * np.arange(at(2.5)) / SR) for f in (261.6, 329.6, 392.0)) * np.exp(-np.arange(at(2.5)) / SR * 1.3))
a = a[:at(TOT)]; a /= np.max(np.abs(a)) + 1e-9; a *= .9
with wave.open(WK + 'a.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())
m = subprocess.run(['ffmpeg', '-hide_banner', '-i', WK + 'a.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
I = float([l for l in m.splitlines() if 'I:' in l][-1].split()[1]); G = -15 - I
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', WK + 'c%04d.png', '-i', WK + 'a.wav',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', '30',
                '-af', 'volume=%.1fdB,alimiter=limit=0.89:level=false' % G, '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-shortest', OUT], check=True)
print('OUT', OUT, 'dur %.1f' % TOT, 'win', NAMES[WIN], 'live', NL)
