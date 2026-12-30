# Compose exp_edge reels from edge_render.py frames + edge_sim.py json: 2 header lines + pick line from frame 0, live 'N m TO THE EDGE'
# meter and speed (from the sim), row call-outs when the cart hits a row, STOPPED n m SHORT / OVER THE EDGE in the last second, short end card.
# usage: SRC=efr SIM=e12.json python3 edge_compose.py OUT.mp4  (env NEXTL FOLL WHYL SUBL)
import os, sys, json, subprocess, wave, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
E = os.environ.get; SRC = E('SRC', 'efr'); WK = SRC + '/comp/'; os.makedirs(WK, exist_ok=True); OUT = sys.argv[1]
S = json.load(open(E('SIM', 'e12.json'))); P = S['params']; FPS = 24; CA = S['cart']; NF = int(E('NFC', len(CA))); HI = S['hits']; XE = P['XE']; CL = P['CL']
OVER = S['over'] is not None; TEND = S['over'] if OVER else S['stop']
FB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'; W, H = 1080, 1920
def font(s): return ImageFont.truetype(FB, s)
def txt(d, y, s, size, fill=(255, 255, 255), stroke=10):
    f = font(size); w = d.textlength(s, font=f)
    while w > W - 60: size -= 4; f = font(size); w = d.textlength(s, font=f)
    d.text(((W - w) / 2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
def look(im): return ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.15)).enhance(1.06)
NAME = dict(hay='HAY BALES!', barrel='WATER BARRELS!', crate='CRATES OF STONE!', concrete='CONCRETE BLOCKS!')
gap_end = XE - (max(c[0] for c in CA) + CL)
def frame(f):
    t = f / FPS; im = look(Image.open('%s/f%04d.jpg' % (SRC, f)).convert('RGB').resize((W, H), Image.LANCZOS)); d = ImageDraw.Draw(im)
    if E('ONELINE'): txt(d, 90, E('TITLE', 'HOW MANY ROWS STOP IT?'), 92, fill=(255, 215, 60), stroke=12)
    else:
      txt(d, 80, 'WILL IT STOP BEFORE', 96, fill=(255, 215, 60), stroke=12); txt(d, 190, 'THE EDGE?', 96, fill=(255, 215, 60), stroke=12)
      txt(d, 310, E('SUBL', '4 t ore cart vs %d rows of barriers · STOPS or OVER?' % len(P['ROWS'])), 42, fill=(140, 230, 255), stroke=7)
    gap = max(0., XE - (CA[f][0] + CL)); v = abs(CA[f][-1]) * 3.6
    col = (255, 255, 255) if gap > 12 else (255, 190, 90) if gap > 6 else (255, 90, 70)
    if TEND is None or t < TEND:
        txt(d, 1480, '%.1f m' % gap, 150, fill=col, stroke=14); RAMPL = P.get('RAMP0') is not None and CA[f][0] + CL >= P['RAMP0']
        txt(d, 1650, 'TO THE EDGE · ON THE RAMP' if RAMPL and E('ONELINE') else (('TO THE EDGE · IN THE SAND' if P.get('SAND0') is not None and CA[f][0] + CL >= P['SAND0'] else 'TO THE EDGE · ROW %d/%d' % (len([h for h in HI if h['t'] <= t]), len(P['ROWS']))) if P['ROWS'] else ('TO THE EDGE · IN THE SAND' if P.get('SAND0') is not None and CA[f][0] + CL >= P['SAND0'] else 'TO THE EDGE · %d km/h' % round(v))) if E('ONELINE') else ('TO THE EDGE · %d km/h' % round(v)), 62, stroke=8)
        hs = [h for h in HI if h['t'] <= t]
        if hs and t - hs[-1]['t'] < .7 and not E('NOHIT'):
            age = t - hs[-1]['t']; txt(d, 1300, NAME[hs[-1]['kind']], int(96 * (1 + .25 * max(0, 1 - age / .2))), stroke=12)
    elif OVER:
        txt(d, 1420, 'OVER THE EDGE!', 130, fill=(255, 90, 70), stroke=14)
    else:
        txt(d, 1420, 'IT STOPPED!', 140, fill=(120, 255, 140), stroke=14); txt(d, 1600, E('STOPL', '%.1f m SHORT OF THE EDGE' % gap_end), 70, fill=(120, 255, 140), stroke=9)
    return im
for f in range(NF): frame(f).save(WK + 'c%04d.png' % f)
n = NF
endc = Image.open('%s/f%04d.jpg' % (SRC, NF - 1)).convert('RGB').resize((W, H), Image.LANCZOS)
endc = ImageEnhance.Brightness(endc.filter(ImageFilter.GaussianBlur(8))).enhance(.45); d = ImageDraw.Draw(endc)
txt(d, 330, 'OVER THE EDGE' if OVER else E('ENDW', 'STOPPED'), 160, fill=(255, 90, 70) if OVER else (120, 255, 140), stroke=14)
if E('END3'):   # D94: end card <= 3 lines
    txt(d, 760, 'FOLLOW @CRUSH.MULTIPLY', 84, fill=(255, 215, 60), stroke=11); txt(d, 880, E('FOLL', 'for a new physics test every day'), 54, stroke=7)
else:
  txt(d, 530, E('WHYL', '%.1f m to spare · %d of %d rows hit' % (gap_end, len(HI), len(P['ROWS']))), 56, stroke=7)
  txt(d, 780, E('NEXTL', 'NEXT: one row fewer — will it go over?'), 58, fill=(140, 230, 255), stroke=8)
  txt(d, 960, 'FOLLOW @CRUSH.MULTIPLY', 84, fill=(255, 215, 60), stroke=11)
  txt(d, 1070, E('FOLL', 'for a new physics test every day'), 54, stroke=7)
for i in range(int(2.4 * FPS)): endc.save(WK + 'c%04d.png' % n); n += 1
TOT = n / FPS; SR = 44100; a = np.zeros(int(TOT * SR) + SR); rng = np.random.default_rng(7)
def add(t, s):
    i = int(t * SR); a[i:i + len(s)] += s[:max(0, len(a) - i)]
# rolling rumble: low-passed noise with level from the cart's real speed + rail clicks every 0.7 m of sleepers
nz = rng.standard_normal(int(NF / FPS * SR)); k = np.ones(60) / 60; rum = np.convolve(nz, k, 'same') * 6
sp = np.interp(np.arange(len(rum)) / SR, np.arange(NF) / FPS, [abs(c[-1]) for c in CA[:NF]]); a[:len(rum)] += rum * np.clip(sp / 12, 0, 1) * .5
x0 = CA[0][0]
for f in range(1, NF):
    if int(CA[f][0] / .7) != int(CA[f - 1][0] / .7) and CA[f][2] > .3:
        L = int(SR * .05); tt = np.arange(L) / SR; add(f / FPS, .15 * np.sin(2 * np.pi * 1400 * tt) * np.exp(-tt * 120))
def hit(kind, amp):
    L = int(SR * .5); tt = np.arange(L) / SR
    if kind == 'barrel': s = sum(np.sin(2 * np.pi * f0 * tt) for f0 in (110, 230, 410)) * np.exp(-tt * 14) * .6
    elif kind == 'crate': s = (rng.standard_normal(L) * np.exp(-tt * 30) + np.sin(2 * np.pi * 160 * tt) * np.exp(-tt * 25))
    else: s = np.convolve(rng.standard_normal(L), np.ones(8) / 8, 'same') * 2.5 * np.exp(-tt * 18)
    return amp * (s + np.sin(2 * np.pi * 60 * tt) * np.exp(-tt * 12))
for h in HI: add(h['t'], hit(h['kind'], .5 + .5 * min(1, h['v'] / 12)))
L2 = int(SR * 2.2); t3 = np.arange(L2) / SR; add(NF / FPS + .1, .12 * sum(np.sin(2 * np.pi * f * t3) for f in (261.6, 329.6, 392.0)) * np.exp(-t3 * 1.2))
a = a[:int(TOT * SR)]; a /= np.max(np.abs(a)) + 1e-9; a *= .9
with wave.open(WK + 'a.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())
m = subprocess.run(['ffmpeg', '-hide_banner', '-i', WK + 'a.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
I = float([l for l in m.splitlines() if 'I:' in l][-1].split()[1]); G = -15 - I
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', WK + 'c%04d.png', '-i', WK + 'a.wav',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', '30',
                '-af', 'volume=%.1fdB,alimiter=limit=0.89:level=false' % G, '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-shortest', OUT], check=True)
print('OUT', OUT, 'dur %.1f' % TOT, 'over', OVER, 'end gap %.2f' % gap_end, 'gain', round(G, 1))
