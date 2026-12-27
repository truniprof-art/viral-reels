# Compose exp_bell reels from bell_render.py frames + bell_sim.py json: question from frame 0 (<=2 header lines), stage tracker that lights
# up as each stage fires (times from the sim), big current-stage call-out, DING/MISS result, short end card. Sound: own synth only.
# usage: SRC=fr SIM=s12.json python3 bell_compose.py OUT.mp4  (env STAGES WHYL NEXTL FOLL)
import os, sys, json, subprocess, wave, math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
E = os.environ.get; SRC = E('SRC', 'fr'); WK = SRC + '/comp/'; os.makedirs(WK, exist_ok=True); OUT = sys.argv[1]
S = json.load(open(E('SIM', 's12.json'))); FR = S['frames']; NM = S['names']; EV = S['ev']; RING = S['ring']; FPS = 24
LAST = int(E('LAST', len(FR) - 1)); G = S['geo']; ND = len(G['dom'])
ST = [('STEEL BALL', 0.), ('%d DOMINOES' % ND, EV.get('d1', 1e9)), ('BALL 2 OFF THE TEE', EV.get('log', 1e9)), ('MALLET', EV.get('mallet', 1e9)), ('BELL', RING or 1e9)]
if 'b3' in NM: ST.insert(3, ('BALL 3 TAKES OVER', EV.get('b3', 1e9)))
if 'b4' in NM: ST.insert(4, ('BALL 4 TAKES OVER', EV.get('b4', 1e9)))
if 'b5' in NM: ST.insert(5, ('BALL 5 TAKES OVER', EV.get('b5', 1e9)))
MI = [k for k, (nm, _) in enumerate(ST) if nm == 'MALLET'][0]
FB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'; W, H = 1080, 1920
def font(s): return ImageFont.truetype(FB, s)
def txt(d, y, s, size, fill=(255, 255, 255), stroke=10, x=None):
    f = font(size); w = d.textlength(s, font=f)
    while w > W - 60: size -= 4; f = font(size); w = d.textlength(s, font=f)
    d.text(((W - w) / 2 if x is None else x, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
def look(im): return ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.15)).enhance(1.06)
def chips(d, t):
    n = len(ST); cw = 190 if n <= 5 else (156 if n == 6 else 134); gap = 14; x0 = (W - (n * cw + (n - 1) * gap)) / 2; y = 1560
    for k, (nm, t0) in enumerate(ST):
        on = t >= t0; x = x0 + k * (cw + gap)
        fill = (255, 215, 60) if on and k < n - 1 else ((120, 255, 140) if on else (40, 40, 40))
        d.rounded_rectangle((x, y, x + cw, y + 96), 18, fill=fill, outline=(0, 0, 0), width=5)
        lab = str(k + 1) if k < n - 1 else 'BELL'
        f = font(52); w = d.textlength(lab, font=f); d.text((x + (cw - w) / 2, y + 14), lab, font=f, fill=(0, 0, 0) if on else (150, 150, 150))
def frame(f):
    t = f / FPS; im = look(Image.open('%s/f%04d.jpg' % (SRC, f)).convert('RGB').resize((W, H), Image.LANCZOS)); d = ImageDraw.Draw(im)
    if E('ONELINE'):
        txt(d, 110, E('TITLE', 'WILL STAGE 8 STILL RING IT?'), 92, fill=(255, 215, 60), stroke=12)
        cur = max(k for k, (_, t0) in enumerate(ST) if t >= t0)
        if RING is not None and t >= RING:
            age = t - RING; pulse = 1 + .3 * max(0, 1 - age / .25); txt(d, 1500, 'DING!', int(170 * pulse), fill=(120, 255, 140), stroke=15)
        elif cur == MI and RING is None and t > ST[MI][1] + 1.0: txt(d, 1560, 'SILENT', 120, fill=(255, 120, 80), stroke=13)
        else: txt(d, 1580, 'STAGE %d / %d' % (cur + 1, len(ST)), 96, fill=(140, 230, 255), stroke=11)
        return im
    txt(d, 90, 'DOES IT RING', 112, fill=(255, 215, 60), stroke=13); txt(d, 222, 'THE BELL?', 112, fill=(255, 215, 60), stroke=13)
    txt(d, 362, E('SUBL', '%d-stage machine · ONE try · real physics' % len(ST)), 46, stroke=7)
    chips(d, t)
    cur = max(k for k, (_, t0) in enumerate(ST) if t >= t0)
    if RING is not None and t >= RING:
        age = t - RING; pulse = 1 + .3 * max(0, 1 - age / .25)
        txt(d, 1300, 'DING!', int(170 * pulse), fill=(120, 255, 140), stroke=15); txt(d, 1690, 'IT RANG', 76, fill=(120, 255, 140), stroke=10)
    else:
        nm = ST[cur][0]; age = t - ST[cur][1]; pulse = 1 + .2 * max(0, 1 - age / .2)
        txt(d, 1370, 'STAGE %d' % (cur + 1), int(70 * pulse), fill=(140, 230, 255), stroke=9); txt(d, 1450, nm, int(84 * pulse), stroke=11)
        if cur == MI and RING is None and t > ST[MI][1] + 1.0: txt(d, 1690, 'SHORT... MISSED', 76, fill=(255, 120, 80), stroke=10)
    return im
n = 0
for f in range(LAST + 1): frame(f).save(WK + 'c%04d.png' % n); n += 1
endc = Image.open('%s/f%04d.jpg' % (SRC, LAST)).convert('RGB').resize((W, H), Image.LANCZOS)
endc = ImageEnhance.Brightness(endc.filter(ImageFilter.GaussianBlur(8))).enhance(.45); d = ImageDraw.Draw(endc)
txt(d, 340, 'IT RANG' if RING is not None else 'IT MISSED', 170, fill=(120, 255, 140) if RING is not None else (255, 120, 80), stroke=14)
txt(d, 560, E('WHYL', 'the mallet only just reached the bell'), 52, stroke=7)
txt(d, 800, E('NEXTL', 'NEXT BUILD: one more stage — will it still ring?'), 56, fill=(140, 230, 255), stroke=8)
txt(d, 980, 'FOLLOW @CRUSH.MULTIPLY', 84, fill=(255, 215, 60), stroke=11)
txt(d, 1090, E('FOLL', 'a bigger machine every build'), 54, stroke=7)
for i in range(int(2.4 * FPS)): endc.save(WK + 'c%04d.png' % n); n += 1
TOT = n / FPS; SR = 44100; a = np.zeros(int(TOT * SR) + SR); rng = np.random.default_rng(5)
def add(t, s):
    i = int(t * SR)
    if i < len(a): a[i:i + len(s)] += s[:len(a) - i]
def knock(amp, f0, dec, L, nz=.8):
    n_ = int(SR * L); tt = np.arange(n_) / SR; s = sum(np.sin(2 * np.pi * f0 * m * tt) / m for m in (1, 2.7, 5.2)) * np.exp(-tt * dec)
    return amp * (s + nz * rng.standard_normal(n_) * np.exp(-tt * 80))
def tilt(q): return math.degrees(2 * math.acos(min(1, abs(q[0]))))
idoms = [i for i, nm in enumerate(NM) if nm.startswith('d') and nm[1:].isdigit()]
for i in idoms:   # clack when each domino starts to tip, thud when it lands
    ts = next((f for f in range(len(FR)) if tilt(FR[f][i][3:]) > 6), None)
    if ts is not None and ts <= LAST: add(ts / FPS, knock(.35, rng.uniform(700, 900), 70, .12))
    tl = next((f for f in range(len(FR)) if tilt(FR[f][i][3:]) > 60), None)
    if tl is not None and tl <= LAST: add(tl / FPS, knock(.3, rng.uniform(300, 420), 50, .15))
for nm in [x for x in ('ball', 'log', 'b3', 'b4', 'b5') if x in NM]:   # rolling rumble while a ball moves on a surface
    i = NM.index(nm)
    for f in range(1, min(LAST, len(FR) - 1)):
        v = math.dist(FR[f][i][:3], FR[f - 1][i][:3]) * FPS
        if v > .2: add(f / FPS, .05 * min(1, v / 2) * np.convolve(rng.standard_normal(SR // FPS + 200), np.ones(40) / 40, 'same')[:SR // FPS + 200] * np.hanning(SR // FPS + 200))
if 'log' in EV: add(EV['log'], knock(.4, 1200, 60, .15, .3))
if 'b3' in EV: add(EV['b3'], knock(.55, 1500, 55, .15, .3))
if 'b4' in EV: add(EV['b4'], knock(.5, 1800, 60, .12, .3))
if 'b5' in EV: add(EV['b5'], knock(.45, 2100, 65, .12, .3))
if 'drop' in EV: add(EV['drop'] + .08, knock(.45, 220, 30, .3))
if 'mallet' in EV: add(EV['mallet'], knock(.5, 520, 40, .2, .4))
if RING is not None:
    L3 = int(SR * 3.); t3 = np.arange(L3) / SR; f0 = 620.
    bell = sum(am * np.sin(2 * np.pi * f0 * r * t3) * np.exp(-t3 * dc) for r, am, dc in ((.5, .5, 1.), (1., 1., 1.3), (1.19, .6, 1.8), (1.5, .5, 2.2), (2.0, .45, 2.8), (2.74, .3, 4.), (3.76, .2, 6.)))
    add(RING, .9 * bell * (1 - np.exp(-t3 * 400)))
L2 = int(SR * 2.2); t2 = np.arange(L2) / SR; add((LAST + 1) / FPS + .1, .1 * sum(np.sin(2 * np.pi * f * t2) for f in (261.6, 329.6, 392.0)) * np.exp(-t2 * 1.2))
a = a[:int(TOT * SR)]; a /= np.max(np.abs(a)) + 1e-9; a *= .9
with wave.open(WK + 'a.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())
m = subprocess.run(['ffmpeg', '-hide_banner', '-i', WK + 'a.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
I = float([l for l in m.splitlines() if 'I:' in l][-1].split()[1]); Gn = -15 - I
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', WK + 'c%04d.png', '-i', WK + 'a.wav',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', '30',
                '-af', 'volume=%.1fdB,alimiter=limit=0.89:level=false' % Gn, '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-shortest', OUT], check=True)
print('OUT', OUT, 'dur %.1f' % TOT, 'ring', RING, 'gain', round(Gn, 1))
