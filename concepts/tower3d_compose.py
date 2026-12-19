# Compose Ep179 from Blender frames (/tmp/t3d/fNNNN.png): text layers, half-speed replay, end card, synth sound, -14 LUFS.
# Numbers below come from `tower3d.py sim` (one plain run): contact ~frame 31, top brick below 2.5 m at frame 65.
import os, sys, subprocess, numpy as np, wave
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
SRC = '/tmp/t3d/'; WK = '/tmp/t3d/comp/'; os.makedirs(WK, exist_ok=True)
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/out/reel.mp4'
os.makedirs(os.path.dirname(OUT), exist_ok=True)
FPS = 24; F0, F1 = 26, 150; CONTACT, DOWN = 31, 65
DOWN_S = (DOWN - CONTACT) / FPS
ROWS = [8] * 4 + [6] * 4 + [4] * 12
NBR = 2 * sum(n - (1 if (k % 2 and n == ROWS[k - 1]) else 0) for k, n in enumerate(ROWS))
FB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
W, H = 1080, 1920
def font(s): return ImageFont.truetype(FB, s)

def txt(d, y, s, size, fill=(255, 255, 255), stroke=10):
    f = font(size); w = d.textlength(s, font=f)
    d.text(((W - w) / 2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))

def frame(fr):
    return Image.open(SRC + 'f%04d.png' % fr).convert('RGB').resize((W, H), Image.LANCZOS)

seq = []   # (blender_frame, mode)
for fr in range(F0, F1 + 1): seq.append((fr, 'live'))
for fr in range(CONTACT - 3, DOWN + 12):
    seq += [(fr, 'replay'), (fr, 'replay')]
END_N = int(2.8 * FPS)

n = 0
for fr, mode in seq:
    im = frame(fr); d = ImageDraw.Draw(im)
    if mode == 'live':
        txt(d, 150, "CAN A 1.5-TONNE BALL", 66)
        txt(d, 240, "DROP THIS TOWER?", 74, fill=(255, 210, 40))
        if fr >= CONTACT:
            t = min(fr, DOWN) - CONTACT
            s = 'DOWN IN %.1f s' % DOWN_S if fr >= DOWN else '%.1f s' % (t / FPS)
            txt(d, 1500, s, 120, fill=(255, 80, 60) if fr >= DOWN else (255, 255, 255), stroke=12)
        txt(d, 1700, 'TOWER V3 · stepped base · %d bricks' % NBR, 44, stroke=7)
    else:
        txt(d, 160, 'REPLAY 0.5x', 70, fill=(255, 210, 40))
        txt(d, 1700, 'one plain physics run · nothing tuned', 44, stroke=7)
    im.save(WK + 'c%04d.png' % n); n += 1
last = frame(F1).filter(ImageFilter.GaussianBlur(6)); last = ImageEnhance.Brightness(last).enhance(.45)
d = ImageDraw.Draw(last)
txt(d, 470, 'TOWER V3', 110, fill=(255, 210, 40))
txt(d, 610, 'DOWN IN %.1f s' % DOWN_S, 110)
txt(d, 800, 'the wide base beat the cart,', 54, stroke=7)
txt(d, 875, 'not a 1.5 t wrecking ball', 54, stroke=7)
txt(d, 1060, 'TOWER SERIES CLOSED', 66, fill=(255, 120, 90))
txt(d, 1300, 'FOLLOW @CRUSH.MULTIPLY', 68, fill=(255, 210, 40))
txt(d, 1400, 'new 3D physics tests every day', 52, stroke=7)
for i in range(END_N):
    last.save(WK + 'c%04d.png' % n); n += 1
TOT = n / FPS

# sound: whoosh → impact boom → brick clatter decaying, replay repeats at half pitch/speed, soft outro tone
SR = 44100; a = np.zeros(int(TOT * SR) + SR); rng = np.random.default_rng(1)
def at(t): return int(t * SR)
def boom(t, amp=1.0, f=55, dur=1.2):
    k = np.arange(int(dur * SR)) / SR
    s = amp * (np.sin(2 * np.pi * f * k * (1 - .3 * k)) * np.exp(-k * 4) + .5 * rng.standard_normal(len(k)) * np.exp(-k * 9))
    a[at(t):at(t) + len(s)] += s[:len(a) - at(t)]
def clatter(t0, t1, rate, amp=.35, pitch=1.0):
    for _ in range(int((t1 - t0) * rate)):
        t = rng.uniform(t0, t1); L = int(.05 * SR); k = np.arange(L) / SR
        f = rng.uniform(300, 900) * pitch
        s = amp * rng.uniform(.3, 1) * (np.sin(2 * np.pi * f * k) + .6 * rng.standard_normal(L)) * np.exp(-k * 70)
        i = at(t); a[i:i + L] += s[:len(a) - i]
def whoosh(t0, t1, amp=.25):
    L = at(t1) - at(t0); s = rng.standard_normal(L); s = np.convolve(s, np.ones(40) / 40, 'same')
    a[at(t0):at(t1)] += amp * s * np.linspace(0, 1, L) ** 2
c = (CONTACT - F0) / FPS; dn = (DOWN - F0) / FPS
whoosh(0, c); boom(c, 1.0); clatter(c, c + 1.0, 60); boom(dn, .7, 45); clatter(dn, dn + 1.5, 40, .3)
r0 = (F1 - F0 + 1) / FPS; rc = r0 + 3 * 2 / FPS; rd = rc + (DOWN - CONTACT) * 2 / FPS
whoosh(r0, rc, .15); boom(rc, .9, 38, 1.8); clatter(rc, rc + 2.0, 30, .3, .6); boom(rd, .6, 32, 1.6); clatter(rd, rd + 2, 20, .25, .6)
e0 = len(seq) / FPS; k = np.arange(at(TOT - e0)) / SR
a[at(e0):at(e0) + len(k)] += .15 * np.sin(2 * np.pi * 220 * k) * np.exp(-k * 1.2)
a = a[:at(TOT)]; a /= np.max(np.abs(a)) + 1e-9; a *= .9
with wave.open(WK + 'a.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())
m = subprocess.run(['ffmpeg', '-hide_banner', '-i', WK + 'a.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
I = float([l for l in m.splitlines() if 'I:' in l][-1].split()[1]); G = -14.5 - I
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', WK + 'c%04d.png', '-i', WK + 'a.wav',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', '30',
                '-af', 'volume=%.1fdB,alimiter=limit=0.89:level=false' % G, '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-shortest', OUT], check=True)
print('OUT', OUT, 'dur %.1f' % TOT, 'down %.2f s' % DOWN_S)
