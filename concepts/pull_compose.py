# Compose exp_pull reels from pull_render.py frames + pull_sim.py json: question + PICK A NUMBER from frame 0, live HIT #n + level call-out,
# BLOCKS OUT counter, 'IT'S GOING' when the gold block starts to drop, answer = the last hit before the top (gold block) starts to drop, short end card (no replay, D89).
# usage: SRC=fr SIM=s22.json LAST=152 python3 pull_compose.py OUT.mp4  (env WHYL NEXTL FOLL)
import os, sys, json, subprocess, wave, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
E = os.environ.get; SRC = E('SRC', 'fr'); WK = SRC + '/comp/'; os.makedirs(WK, exist_ok=True); OUT = sys.argv[1]
S = json.load(open(E('SIM', 's22.json'))); P = S['params']; FPS = 24; LAST = int(E('LAST', len(S['frames']) - 1)); FR = S['frames']
NBK = len(S['blocks']) - 1; PU = S['pulls']; z0 = FR[0][NBK][2]
LEAN = next((f for f in range(len(FR)) if z0 - FR[f][NBK][2] > .05), None)
SURV = LEAN is None   # the tower never dropped: honest 'IT SURVIVED' ending
LEAN = 1e9 if SURV else LEAN / FPS
KILL = len(PU) if SURV else max(k for k, p in enumerate(PU) if p['t'] < LEAN) + 1   # last hit before the gold block started to drop
NH = int(E('NPICK', 10))
SHOW = [int(x) for x in open(E('SHOWF')).read().split()] if E('SHOWF') else list(range(LAST + 1))   # sim frames in output order (step>1 = labelled fast-forward)
def tmap(t): return float(np.interp(t * FPS, SHOW, range(len(SHOW)))) / FPS   # sim time -> output time
FB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'; W, H = 1080, 1920
def font(s): return ImageFont.truetype(FB, s)
def txt(d, y, s, size, fill=(255, 255, 255), stroke=10, x=None):
    f = font(size); w = d.textlength(s, font=f)
    while w > W - 60: size -= 4; f = font(size); w = d.textlength(s, font=f)
    d.text(((W - w) / 2 if x is None else x, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
def look(im): return ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.15)).enhance(1.06)
home = FR[0]
def out_by(t):
    f = min(len(FR) - 1, int(t * FPS)); return sum(1 for i in range(NBK) if sum((FR[f][i][j] - home[i][j]) ** 2 for j in range(3)) > .3 ** 2)
def frame(f, fast=0):
    t = f / FPS; im = look(Image.open('%s/f%04d.jpg' % (SRC, f)).convert('RGB').resize((W, H), Image.LANCZOS)); d = ImageDraw.Draw(im)
    OL = int(E('ONELINE', 0))   # D92 text rule: 1 title line + 1 meter
    if OL: txt(d, 110, E('TITLE', 'WHICH HIT DROPS IT?'), 104, fill=(255, 215, 60), stroke=12)
    else: txt(d, 90, 'WHICH HIT DROPS', 100, fill=(255, 215, 60), stroke=12); txt(d, 210, 'THE TOWER?', 100, fill=(255, 215, 60), stroke=12)
    if not OL: txt(d, 330, E('RULEL', 'a steel ram knocks out 1 random block every %g s' % P['PERIOD']), 44, stroke=7)
    if not OL: txt(d, 392, E('PICKL', 'PICK A NUMBER 1-%d' % NH), 54, fill=(140, 230, 255), stroke=8)
    hits = [k for k, p in enumerate(PU) if p['t'] <= t]
    if t < LEAN or t < LEAN + .4:
        if hits:
            k = hits[-1]; age = t - PU[k]['t']; pulse = 1 + .25 * max(0, 1 - age / .2)
            txt(d, 1430, 'HIT #%d' % (k + 1), int(130 * pulse), stroke=13)
            if not OL: txt(d, 1590, 'level %d of %d' % (PU[k]['lv'] + 1, P['LEVELS']), 60, fill=(140, 230, 255), stroke=8)
        else: txt(d, 1450, 'HIT #1 ...', 120, stroke=13)
        if SURV and t > PU[-1]['t'] + .9: txt(d, 1260, E('SURVL', 'NO BLOCKS LEFT TO HIT'), 76, fill=(120, 255, 140), stroke=11)
        if t >= LEAN: txt(d, 1300, "IT'S GOING...", 90, fill=(255, 120, 80), stroke=11)
    else:
        txt(d, 1420, 'TOWER DOWN!', 120, fill=(120, 255, 140), stroke=13)
        if not OL: txt(d, 1570, 'HIT #%d DID IT' % KILL, 100, fill=(120, 255, 140), stroke=12)
    if fast: txt(d, 1180, '%dx SPEED' % fast, 80, fill=(255, 255, 255), stroke=11); txt(d, 1280, E('FASTL', 'no legal block left... still crumbling'), 50, fill=(255, 190, 120), stroke=8)
    nb = out_by(t)
    if t < LEAN and nb and not OL: txt(d, 1700, 'BLOCKS OUT: %d / %d' % (nb, NBK), 56, stroke=8)
    return im
n = 0
for q, f in enumerate(SHOW):
    st = SHOW[q + 1] - f if q + 1 < len(SHOW) else 1
    frame(f, st if st > 1 else 0).save(WK + 'c%04d.png' % n); n += 1
endc = Image.open('%s/f%04d.jpg' % (SRC, LAST)).convert('RGB').resize((W, H), Image.LANCZOS)
endc = ImageEnhance.Brightness(endc.filter(ImageFilter.GaussianBlur(8))).enhance(.45); d = ImageDraw.Draw(endc)
txt(d, 360, E('ENDBIG', 'HIT #%d' % KILL), 170, fill=(120, 255, 140), stroke=14)
txt(d, 560, E('WHYL', 'level 10 lost 2 of its 3 blocks'), 52, stroke=7)
txt(d, 800, E('NEXTL', 'NEXT: a taller tower — more hits or fewer?'), 58, fill=(140, 230, 255), stroke=8)
txt(d, 980, 'FOLLOW @CRUSH.MULTIPLY', 84, fill=(255, 215, 60), stroke=11)
txt(d, 1090, E('FOLL', 'for a new physics test every day'), 54, stroke=7)
for i in range(int(2.4 * FPS)): endc.save(WK + 'c%04d.png' % n); n += 1
TOT = n / FPS; SR = 44100; a = np.zeros(int(TOT * SR) + SR); rng = np.random.default_rng(7)
def add(t, s):
    i = int(t * SR); a[i:i + len(s)] += s[:max(0, len(a) - i)]
def knock(amp, f0, dec, L):
    n_ = int(SR * L); tt = np.arange(n_) / SR; s = sum(np.sin(2 * np.pi * f0 * m * tt) / m for m in (1, 2.7, 5.2)) * np.exp(-tt * dec)
    return amp * (s + .8 * rng.standard_normal(n_) * np.exp(-tt * 70))
for p in PU:
    if p['t'] < LAST / FPS: add(tmap(p['t']) + .05, knock(.6, 170, 28, .35)); add(tmap(p['t']) + .05, knock(.25, 900, 60, .1))
# block-ground thuds from the sim: a block's z velocity flips near the ground
for i in range(NBK):
    for f in range(2, min(LAST, len(FR) - 1)):
        vz0 = FR[f][i][2] - FR[f - 1][i][2]; vz1 = FR[f + 1][i][2] - FR[f][i][2]
        if vz0 < -.06 and vz1 > vz0 * .3 and FR[f][i][2] < 1.0: add(tmap(f / FPS), knock(min(.5, -vz0 * 2), rng.uniform(90, 160), 22, .4))
L2 = int(SR * 2.2); t3 = np.arange(L2) / SR; add(len(SHOW) / FPS + .1, .12 * sum(np.sin(2 * np.pi * f * t3) for f in (261.6, 329.6, 392.0)) * np.exp(-t3 * 1.2))
a = a[:int(TOT * SR)]; a /= np.max(np.abs(a)) + 1e-9; a *= .9
with wave.open(WK + 'a.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())
m = subprocess.run(['ffmpeg', '-hide_banner', '-i', WK + 'a.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
I = float([l for l in m.splitlines() if 'I:' in l][-1].split()[1]); G = -15 - I
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', WK + 'c%04d.png', '-i', WK + 'a.wav',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', '30',
                '-af', 'volume=%.1fdB,alimiter=limit=0.89:level=false' % G, '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-shortest', OUT], check=True)
print('OUT', OUT, 'dur %.1f' % TOT, 'kill hit', KILL, 'lean at', LEAN, 'gain', round(G, 1))
