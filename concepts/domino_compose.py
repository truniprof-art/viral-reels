# Compose exp_giant reels from domino_render.py frames + domino_sim.py json: question + live DOMINO n/N and its height from frame 0,
# GIANT call-out, DOWN!/STOPPED result, short end card (no replay, D80/D89). usage: SRC=out/domf SIM=out/dom.json python3 domino_compose.py OUT.mp4
import os, sys, json, math, subprocess, wave, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
E = os.environ.get; SRC = E('SRC', 'out/domf'); WK = SRC + '/comp/'; os.makedirs(WK, exist_ok=True); OUT = sys.argv[1]
S = json.load(open(E('SIM', 'out/dom.json'))); SL = S['slabs']; N = len(SL); FR = S['frames']; FPS = 24
LAST = int(E('LAST', 352)); FB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'; W, H = 1080, 1920
def tilt(f, i):
    w, x, y, z = FR[f][i][3:]; return math.degrees(math.acos(max(-1, min(1, 1 - 2 * (x * x + y * y)))))
T = np.array([[tilt(f, i) for i in range(N)] for f in range(LAST + 1)])
start = [next((f for f in range(LAST + 1) if T[f, i] > 3), None) for i in range(N)]       # slab starts to tip
land = [next((f for f in range(LAST + 1) if T[f, i] > min(70, T[-1, i] - 3)), None) if T[-1, i] > 40 else None for i in range(N)]
print('start', start); print('land', land)
def hs(h): return '%d cm' % round(h * 100) if h < 1 else '%.1f m' % h
def font(s): return ImageFont.truetype(FB, s)
def txt(d, y, s, size, fill=(255, 255, 255), stroke=10):
    f = font(size); w = d.textlength(s, font=f)
    while w > W - 60: size -= 4; f = font(size); w = d.textlength(s, font=f)
    d.text(((W - w) / 2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
def look(im): return ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.2)).enhance(1.06)
GIANT = N - 1; ok = land[GIANT] is not None
def frame(f):
    im = look(Image.open('%s/f%04d.jpg' % (SRC, f)).convert('RGB').resize((W, H), Image.LANCZOS)); d = ImageDraw.Draw(im)
    txt(d, 90, 'CAN A %s DOMINO' % hs(SL[0]['h']), 92, fill=(255, 215, 60), stroke=12)
    txt(d, 200, 'TOPPLE A %s GIANT?' % hs(SL[-1]['h']), 92, fill=(255, 215, 60), stroke=12)
    txt(d, 315, '%d dominoes · each one %gx bigger' % (N, S['params']['RATIO']), 50, stroke=7)
    k = max([i for i in range(N) if start[i] is not None and start[i] <= f] or [0])
    if not (land[GIANT] is not None and f >= land[GIANT]):
        txt(d, 1540, 'DOMINO %d / %d' % (k + 1, N), 104, stroke=12)
        txt(d, 1665, 'this one: %s tall' % hs(SL[k]['h']), 66, fill=(140, 230, 255), stroke=9)
        if k >= GIANT - 1 and f > (start[GIANT - 1] or 0): txt(d, 1420, 'THE GIANT IS NEXT...' if k < GIANT else 'THE GIANT IS TIPPING!', 80, fill=(255, 120, 80), stroke=11)
    else:
        txt(d, 1500, 'THE GIANT IS DOWN!', 112, fill=(120, 255, 140), stroke=13)
        txt(d, 1640, '%s knocked over %s' % (hs(SL[0]['h']), hs(SL[-1]['h'])), 64, stroke=9)
    return im
n = 0
for f in range(LAST + 1): frame(f).save(WK + 'c%04d.png' % n); n += 1
endc = Image.open('%s/f%04d.jpg' % (SRC, LAST)).convert('RGB').resize((W, H), Image.LANCZOS)
endc = ImageEnhance.Brightness(endc.filter(ImageFilter.GaussianBlur(8))).enhance(.45); d = ImageDraw.Draw(endc)
txt(d, 360, 'IT WORKED' if ok else 'IT STOPPED', 130, fill=(120, 255, 140) if ok else (255, 120, 80), stroke=13)
txt(d, 520, '%s to %s in %.1f s' % (hs(SL[0]['h']), hs(SL[-1]['h']), land[GIANT] / FPS if ok else 0), 68, stroke=9)
txt(d, 640, E('WHYL', 'a falling domino can tip one ~1.5x its size'), 46, stroke=7)
txt(d, 860, E('NEXTL', 'NEXT: each one 1.5x bigger. Will it hold?'), 56, fill=(140, 230, 255), stroke=8)
txt(d, 1020, 'FOLLOW @CRUSH.MULTIPLY', 84, fill=(255, 215, 60), stroke=11)
txt(d, 1130, E('FOLL', 'to see if the chain survives'), 54, stroke=7)
for i in range(int(2.8 * FPS)): endc.save(WK + 'c%04d.png' % n); n += 1
TOT = n / FPS
SR = 44100; a = np.zeros(int(TOT * SR) + SR); rng = np.random.default_rng(5)
def add(t, s):
    i = int(t * SR); a[i:i + len(s)] += s[:max(0, len(a) - i)]
def knock(size, amp):   # wooden/lacquer clack, lower and longer for bigger slabs
    L = int(SR * (.06 + .25 * size ** .5)); t = np.arange(L) / SR; f0 = 1800 / (1 + 2.2 * size)
    s = sum(np.sin(2 * np.pi * f0 * m * t) / m for m in (1, 2.7, 5.1)) * np.exp(-t * (40 / (1 + size)))
    nz = rng.standard_normal(L) * np.exp(-t * 120); return amp * (s + .6 * nz)
for i in range(N):
    h = SL[i]['h']
    if start[i] and i: add(start[i] / FPS, knock(h, .25 + .1 * min(1, h)))
    if land[i]: add(land[i] / FPS, knock(h * 1.5, .35 + .4 * min(1, h / 2)))
if ok:   # giant: deep boom + rumble
    L = int(SR * 1.6); t = np.arange(L) / SR; boom = (np.sin(2 * np.pi * 48 * t) + .5 * np.sin(2 * np.pi * 31 * t)) * np.exp(-t * 2.5)
    nz = np.convolve(rng.standard_normal(L), np.ones(30) / 30, 'same') * np.exp(-t * 3); add(land[GIANT] / FPS, 1.2 * boom + 2.0 * nz)
tt = np.arange(int(LAST / FPS * SR)) / SR; dr = .05 * np.sin(2 * np.pi * (55 + 25 * tt / tt[-1]) * tt) * (tt / tt[-1])   # rising tension drone
a[:len(tt)] += dr
L = int(SR * 2.4); t = np.arange(L) / SR; add(LAST / FPS + .15, .12 * sum(np.sin(2 * np.pi * f * t) for f in (261.6, 329.6, 392.0)) * np.exp(-t * 1.2))
a = a[:int(TOT * SR)]; a /= np.max(np.abs(a)) + 1e-9; a *= .9
with wave.open(WK + 'a.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())
m = subprocess.run(['ffmpeg', '-hide_banner', '-i', WK + 'a.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
I = float([l for l in m.splitlines() if 'I:' in l][-1].split()[1]); G = -15 - I
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', WK + 'c%04d.png', '-i', WK + 'a.wav',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', '30',
                '-af', 'volume=%.1fdB,alimiter=limit=0.89:level=false' % G, '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-shortest', OUT], check=True)
print('OUT', OUT, 'dur %.1f' % TOT, 'giant down' if ok else 'stopped', 'at', land[GIANT])
