# Compose exp_shake CHAMPION reels (D91) from shake_render.py frames + duel_sim.py json: 2-line question, CHAMPION / CHALLENGER labels
# over the two builds, live LEVEL + real amplitude, horizontal level meter, call-outs when each gold block drops, short end card.
# usage: SRC=out/duelf SIM=out/duel62.json LAST=220 python3 duel_compose.py OUT.mp4  (env CHX CLX LBY CHAMP CHALL WHYL NEXTL FOLL ENDBIG DEF)
import os, sys, json, math, subprocess, wave, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
E = os.environ.get; SRC = E('SRC', 'out/shf'); WK = SRC + '/comp/'; os.makedirs(WK, exist_ok=True); OUT = sys.argv[1]
S = json.load(open(E('SIM', 'out/shake1.json'))); P = S['params']; FPS = 24; LAST = int(E('LAST', 243)); LMAX = P['LMAX']; LDUR = P['LDUR']
NBR = len(S['bricks']); ft = [v for v in S['fallen_t'] if v is not None]; CF = S['capfall']
LS0 = P.get('LSTART', 1); LV = lambda t: min(LMAX, int(t / LDUR) + LS0)
FB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'; W, H = 1080, 1920
def font(s): return ImageFont.truetype(FB, s)
def txt(d, y, s, size, fill=(255, 255, 255), stroke=10, x=None, cx=None):
    f = font(size); w = d.textlength(s, font=f)
    while w > W - 60: size -= 4; f = font(size); w = d.textlength(s, font=f)
    if cx is not None: x = max(20, min(W - 20 - w, cx - w / 2))
    d.text(((W - w) / 2 if x is None else x, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
def look(im): return ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.15)).enhance(1.06)
CHX, CLX, LBY = int(E('CHX', 315)), int(E('CLX', 740)), int(E('LBY', 400))
def frame(f):
    t = f / FPS; L = LV(t)
    im = look(Image.open('%s/f%04d.jpg' % (SRC, f)).convert('RGB').resize((W, H), Image.LANCZOS)); d = ImageDraw.Draw(im)
    ONE = E('ONELINE') == '1'
    txt(d, 80, E('Q1', 'CHAMPION vs CHALLENGER'), 92, fill=(255, 215, 60), stroke=12)
    if not ONE: txt(d, 190, E('Q2', 'WHICH GOLD BLOCK FALLS FIRST?'), 74, fill=(255, 215, 60), stroke=10)
    for k, cx, a, b in (('T', CHX, 'CHAMPION', E('CHAMP', 'record: level 9')), ('W', CLX, 'CHALLENGER', E('CHALL', 'doorway wall'))):
        down = CF[k] is not None and t >= CF[k]
        txt(d, LBY, a, 58, fill=(255, 90, 80) if down else (120, 255, 140), stroke=9, cx=cx)
        if down or not ONE: txt(d, LBY + 70, 'DOWN AT LEVEL %d' % LV(CF[k]) if down else b, 40, stroke=7, cx=cx)
    pulse = 1 + .18 * max(0, 1 - (t % LDUR) / .25)
    txt(d, 1450, 'LEVEL %d' % L, int(116 * pulse), stroke=13)
    if not ONE: txt(d, 1592, 'table moves ±%g mm, %g times a second' % (round(L * P['AMP'] * 1000, 1), P['FREQ']), 50, fill=(140, 230, 255), stroke=7)
    x0, y0 = 60, 1700; cw = min(90, 960 // LMAX - 6)
    for k in range(LMAX):
        on = k < L; c = (int(80 + 175 * k / (LMAX - 1)), int(230 - 190 * k / (LMAX - 1)), 40) if on else (40, 40, 40)
        d.rectangle([x0 + k * (cw + 6), y0, x0 + k * (cw + 6) + cw, y0 + 70], fill=c, outline=(0, 0, 0), width=5)
        txt(d, y0 + 6, str(k + 1), 40, stroke=5, cx=x0 + k * (cw + 6) + cw / 2)
    nd = sum(1 for v in ft if v <= t)
    if nd and not ONE and not (CF['T'] is not None and t >= CF['T']): txt(d, 1330, 'PIECES DOWN: %d' % nd, 64, fill=(255, 120, 80), stroke=9)
    if E('ORDER', 'WT') == 'WT':
        if CF['W'] is not None and CF['W'] <= t < CF['W'] + 1.6: txt(d, 1200, 'CHALLENGER DOWN!', 100, fill=(255, 90, 80), stroke=12)
        if CF['T'] is not None and t >= CF['T']: txt(d, 1200, E('ENDCALL', 'CHAMPION DEFENDS!'), 100, fill=(120, 255, 140), stroke=12)
        elif E('HOLDEND') == '1' and CF['T'] is None and CF['W'] is not None and t >= CF['W'] + 1.6: txt(d, 1200, E('ENDCALL', 'CHAMPION DEFENDS!'), 100, fill=(120, 255, 140), stroke=12)
    else:
        if CF['T'] is not None and CF['T'] <= t and (CF['W'] is None or t < CF['W']): txt(d, 1200, 'CHAMPION DOWN!', 100, fill=(255, 90, 80), stroke=12)
        if CF['W'] is not None and t >= CF['W']: txt(d, 1200, E('ENDCALL', 'NEW CHAMPION!'), 100, fill=(120, 255, 140), stroke=12)
    return im
n = 0
for f in range(LAST + 1): frame(f).save(WK + 'c%04d.png' % n); n += 1
endc = Image.open('%s/f%04d.jpg' % (SRC, LAST)).convert('RGB').resize((W, H), Image.LANCZOS)
endc = ImageEnhance.Brightness(endc.filter(ImageFilter.GaussianBlur(8))).enhance(.45); d = ImageDraw.Draw(endc)
txt(d, 330, E('ENDBIG', 'CHAMPION DEFENDS'), 130, fill=(120, 255, 140), stroke=14)
txt(d, 500, E('DEF', '1 DEFENCE'), 90, fill=(255, 215, 60), stroke=11)
txt(d, 640, E('WHYL', 'wall fell at level 4 · tower held to level 9'), 48, stroke=7)
txt(d, 820, E('NEXTL', 'NEXT CHALLENGER: a brick pyramid'), 62, fill=(140, 230, 255), stroke=8)
txt(d, 1000, 'FOLLOW @CRUSH.MULTIPLY', 84, fill=(255, 215, 60), stroke=11)
txt(d, 1110, E('FOLL', 'to see who finally beats the champion'), 52, stroke=7)
for i in range(int(2.6 * FPS)): endc.save(WK + 'c%04d.png' % n); n += 1
TOT = n / FPS; SR = 44100; a = np.zeros(int(TOT * SR) + SR); rng = np.random.default_rng(5)
def add(t, s):
    i = int(t * SR); a[i:i + len(s)] += s[:max(0, len(a) - i)]
def clunk(amp, f0=220, dec=30, L=.25):
    n_ = int(SR * L); tt = np.arange(n_) / SR; s = sum(np.sin(2 * np.pi * f0 * m * tt) / m for m in (1, 2.3, 4.1)) * np.exp(-tt * dec)
    return amp * (s + .7 * rng.standard_normal(n_) * np.exp(-tt * 90))
tt = np.arange(int((LAST + 1) / FPS * SR)) / SR; lev = np.minimum(LMAX, (tt / LDUR).astype(int) + LS0)
hum = (lev / LMAX) * (np.sin(2 * np.pi * 50 * tt) * .6 + np.sin(2 * np.pi * 100 * tt) * .2) * (.6 + .4 * np.abs(np.sin(2 * np.pi * P['FREQ'] * tt)))
rat = np.convolve(rng.standard_normal(len(tt)), np.ones(8) / 8, 'same') * (lev / LMAX) ** 2 * .5
a[:len(tt)] += .12 * hum + .25 * rat
for k in range(1, LMAX - LS0 + 1):
    if k * LDUR < (LAST + 1) / FPS: add(k * LDUR, clunk(.25, 880 + 60 * (k + LS0 - 1), 40, .15))
for v in ft:
    if v < (LAST + 1) / FPS: add(v + .05, clunk(.35, rng.uniform(150, 260), 25, .3))
for CAP in [v for v in CF.values() if v is not None]:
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
print('OUT', OUT, 'dur %.1f' % TOT, CF)
