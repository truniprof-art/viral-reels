# Compose exp_walls #1 from Blender frames (/tmp/w3d/fNNNN.png). D80: no replay, action from frame 0, 3D look.
# Event frames from `walls3d.py sim` (one plain run): wall contacts 74 / 90 / 111, cleared 82 / 101, stopped ~158 inside wall 3.
import os, sys, subprocess, numpy as np, wave
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
SRC = '/tmp/w3d/'; WK = '/tmp/w3d/comp/'; os.makedirs(WK, exist_ok=True)
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/out/reel.mp4'
FPS = 24; F0, F1 = 73, 176
HITS = [74, 90, 111]; CLEAR = {82: 1, 101: 2}; STOP = 158
RESULT = 'STOPPED AT WALL 3'
FB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
W, H = 1080, 1920
def font(s): return ImageFont.truetype(FB, s)
def txt(d, y, s, size, fill=(255, 255, 255), stroke=10):
    f = font(size); w = d.textlength(s, font=f)
    d.text(((W - w) / 2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
def frame(fr): return Image.open(SRC + 'f%04d.png' % fr).convert('RGB').resize((W, H), Image.LANCZOS)

n = 0
for fr in range(F0, F1 + 1):
    im = frame(fr)
    if any(0 <= fr - h < 3 for h in HITS):          # impact flash/shake
        dx = 14 if (fr % 2) else -14
        im = im.transform(im.size, Image.AFFINE, (1, 0, dx, 0, 1, dx // 2))
    d = ImageDraw.Draw(im)
    txt(d, 140, 'HOW MANY WALLS CAN', 66)
    txt(d, 225, 'A 3-TONNE BALL BREAK?', 70, fill=(255, 210, 40))
    done = max([v for k, v in CLEAR.items() if fr >= k] or [0])
    txt(d, 1480, 'WALLS BROKEN: %d / 6' % done, 84, stroke=11)
    nxt = [i + 1 for i, h in enumerate(HITS) if fr < h + 4]
    if fr >= STOP:
        txt(d, 1600, RESULT, 76, fill=(255, 80, 60), stroke=11)
    elif nxt:
        txt(d, 1610, 'next: wall %d · %d brick%s thick' % (nxt[0], nxt[0], '' if nxt[0] == 1 else 's'), 48, stroke=8)
    im.save(WK + 'c%04d.png' % n); n += 1
NLIVE = n
last = ImageEnhance.Brightness(frame(F1).filter(ImageFilter.GaussianBlur(6))).enhance(.45)
d = ImageDraw.Draw(last)
txt(d, 470, '3-TONNE BALL', 100, fill=(255, 210, 40))
txt(d, 600, 'WALL 3 STOPPED IT', 90)
txt(d, 730, 'smashed through walls 1 and 2', 54, stroke=8)
txt(d, 900, 'walls 4–6 (4, 5, 6 bricks thick)', 50, stroke=7)
txt(d, 970, 'were never touched', 50, stroke=7)
txt(d, 1250, 'FOLLOW @CRUSH.MULTIPLY', 68, fill=(255, 210, 40))
txt(d, 1350, 'new 3D physics tests every day', 52, stroke=7)
for i in range(int(2.6 * FPS)):
    last.save(WK + 'c%04d.png' % n); n += 1
TOT = n / FPS

SR = 44100; a = np.zeros(int(TOT * SR) + SR); rng = np.random.default_rng(2)
def at(t): return int(t * SR)
def add(t, s):
    i = at(t); a[i:i + len(s)] += s[:max(0, len(a) - i)]
def boom(t, amp=1.0, f=50, dur=1.1):
    k = np.arange(int(dur * SR)) / SR
    add(t, amp * (np.sin(2 * np.pi * f * k * (1 - .3 * k)) * np.exp(-k * 4) + .55 * rng.standard_normal(len(k)) * np.exp(-k * 10)))
def clatter(t0, t1, rate, amp=.3):
    for _ in range(int((t1 - t0) * rate)):
        L = int(.05 * SR); k = np.arange(L) / SR; f = rng.uniform(300, 900)
        add(rng.uniform(t0, t1), amp * rng.uniform(.3, 1) * (np.sin(2 * np.pi * f * k) + .6 * rng.standard_normal(L)) * np.exp(-k * 70))
# rolling rumble until stop
L = at((STOP - F0) / FPS); s = np.convolve(rng.standard_normal(L), np.ones(200) / 200, 'same')
a[:L] += .5 * s / (np.abs(s).max() + 1e-9) * np.linspace(1, .4, L)
for i, h in enumerate(HITS):
    t = (h - F0) / FPS; boom(t, .8 + .1 * i, 55 - 6 * i); clatter(t, t + 1.2, 50)
e0 = NLIVE / FPS; k = np.arange(at(TOT - e0)) / SR
add(e0, .15 * np.sin(2 * np.pi * 220 * k) * np.exp(-k * 1.2))
a = a[:at(TOT)]; a /= np.max(np.abs(a)) + 1e-9; a *= .9
with wave.open(WK + 'a.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())
m = subprocess.run(['ffmpeg', '-hide_banner', '-i', WK + 'a.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
I = float([l for l in m.splitlines() if 'I:' in l][-1].split()[1]); G = -14.5 - I
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', WK + 'c%04d.png', '-i', WK + 'a.wav',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', '30',
                '-af', 'volume=%.1fdB,alimiter=limit=0.89:level=false' % G, '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-shortest', OUT], check=True)
print('OUT', OUT, 'dur %.1f' % TOT)
