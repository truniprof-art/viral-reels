# exp_giant #2: two honest attempts back to back (no replay): A = ratio that fails early, B = next lower ratio.
# usage: SA=out/dfA SIMA=out/dom15.json LASTA=40 SB=out/dfB SIMB=out/dom145.json LASTB=203 python3 domino_attempts_compose.py OUT.mp4
import os, sys, json, math, subprocess, wave, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
E = os.environ.get; OUT = sys.argv[1]; FPS = 24; W, H = 1080, 1920; WK = 'out/attcomp/'; os.makedirs(WK, exist_ok=True)
FB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
def font(s): return ImageFont.truetype(FB, s)
def txt(d, y, s, size, fill=(255, 255, 255), stroke=10):
    f = font(size); w = d.textlength(s, font=f)
    while w > W - 60: size -= 4; f = font(size); w = d.textlength(s, font=f)
    d.text(((W - w) / 2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
def hs(h): return '%d cm' % round(h * 100) if h < 1 else '%.1f m' % h
def look(im): return ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.2)).enhance(1.06)
def load(sim, last):
    S = json.load(open(sim)); FR = S['frames']; N = len(S['slabs'])
    def tilt(f, i):
        w, x, y, z = FR[f][i][3:]; return math.degrees(math.acos(max(-1, min(1, 1 - 2 * (x * x + y * y)))))
    T = np.array([[tilt(f, i) for i in range(N)] for f in range(last + 1)])
    start = [next((f for f in range(last + 1) if T[f, i] > 12), None) for i in range(N)]   # truly tipping (sim 'fall' threshold)
    fallen = [i for i in range(N) if start[i] is not None]
    held = max(fallen) + 1                       # first slab that never tipped
    return S, start, held
A = (E('SA', 'out/dfA'), *load(E('SIMA', 'out/dom15.json'), int(E('LASTA', 40))), int(E('LASTA', 40)))
B = (E('SB', 'out/dfB'), *load(E('SIMB', 'out/dom145.json'), int(E('LASTB', 203))), int(E('LASTB', 203)))
YEL, BLU, RED = (255, 215, 60), (140, 230, 255), (255, 120, 80)
seq = []; n = 0; hits = []
for ai, (src, S, start, held, last) in enumerate((A, B)):
    SL = S['slabs']; N = len(SL); R = S['params']['RATIO']; t0 = n / FPS
    for f in range(last + 1):
        im = look(Image.open('%s/f%04d.jpg' % (src, f)).convert('RGB').resize((W, H), Image.LANCZOS)); d = ImageDraw.Draw(im)
        if ai == 0:
            txt(d, 90, 'EACH DOMINO 1.5x BIGGER', 90, fill=YEL, stroke=12); txt(d, 200, 'WILL THE CHAIN HOLD?', 90, fill=YEL, stroke=12)
        else:
            txt(d, 90, '1.5x FAILED. TRY %gx' % R, 90, fill=YEL, stroke=12); txt(d, 200, 'WILL IT HOLD NOW?', 90, fill=YEL, stroke=12)
        txt(d, 315, 'ATTEMPT %d · %d dominoes · giant %s' % (ai + 1, N, hs(SL[-1]['h'])), 50, stroke=7)
        k = max([i for i in range(N) if start[i] is not None and start[i] <= f] or [0])
        stalled = f > int(E('STA', 20)) if ai == 0 else f >= (start[held - 1] or 0) + 20
        if not stalled:
            txt(d, 1540, 'DOMINO %d / %d' % (k + 1, N), 104, stroke=12); txt(d, 1665, 'this one: %s tall' % hs(SL[k]['h']), 66, fill=BLU, stroke=9)
        else:
            txt(d, 1500, 'DOMINO %d WON\'T FALL!' % (held + 1), 104, fill=RED, stroke=13)
            txt(d, 1640, 'the chain died at %s' % hs(SL[held]['h']), 64, stroke=9)
        im.save(WK + 'c%04d.png' % n); n += 1
    for i in range(N):
        if start[i] is not None: hits.append((t0 + start[i] / FPS, SL[i]['h'], i))
    seq.append((t0, n / FPS, SL, held))
endc = Image.open('%s/f%04d.jpg' % (B[0], B[4])).convert('RGB').resize((W, H), Image.LANCZOS)
endc = ImageEnhance.Brightness(endc.filter(ImageFilter.GaussianBlur(8))).enhance(.45); d = ImageDraw.Draw(endc)
txt(d, 330, 'BOTH CHAINS DIED', 120, fill=RED, stroke=13)
txt(d, 500, '1.5x: stopped at domino %d' % (A[3] + 1), 64, stroke=9)
txt(d, 590, '%gx: stopped at domino %d' % (B[1]['params']['RATIO'], B[3] + 1), 64, stroke=9)
txt(d, 680, '1.35x made it to a 3.7 m giant', 54, fill=(120, 255, 140), stroke=8)
txt(d, 870, E('NEXTL', 'NEXT: 1.4x — can it reach a 5.7 m giant?'), 56, fill=BLU, stroke=8)
txt(d, 1030, 'FOLLOW @CRUSH.MULTIPLY', 84, fill=YEL, stroke=11)
txt(d, 1140, 'to find the exact limit with us', 54, stroke=7)
for i in range(int(3.0 * FPS)): endc.save(WK + 'c%04d.png' % n); n += 1
TOT = n / FPS; SR = 44100; a = np.zeros(int(TOT * SR) + SR); rng = np.random.default_rng(6)
def add(t, s):
    i = int(t * SR); a[i:i + len(s)] += s[:max(0, len(a) - i)]
def knock(size, amp):
    L = int(SR * (.06 + .25 * size ** .5)); t = np.arange(L) / SR; f0 = 1800 / (1 + 2.2 * size)
    s = sum(np.sin(2 * np.pi * f0 * m * t) / m for m in (1, 2.7, 5.1)) * np.exp(-t * (40 / (1 + size)))
    nz = rng.standard_normal(L) * np.exp(-t * 120); return amp * (s + .6 * nz)
for t, h, i in hits:
    add(t, knock(h, .3 + .1 * min(1, h))); add(t + .25 + .15 * h ** .5, knock(h * 1.5, .35 + .4 * min(1, h / 2)))
for t0, t1, SL, held in seq:   # rising drone per attempt, cut at the stall; low thud of 'failure' when the stall text appears
    tt = np.arange(int((t1 - t0) * SR)) / SR; add(t0, .05 * np.sin(2 * np.pi * (55 + 25 * tt / tt[-1]) * tt) * (tt / tt[-1]))
L = int(SR * 2.4); t = np.arange(L) / SR; add(seq[-1][1] + .15, .12 * sum(np.sin(2 * np.pi * f * t) for f in (220., 261.6, 329.6)) * np.exp(-t * 1.2))
a = a[:int(TOT * SR)]; a /= np.max(np.abs(a)) + 1e-9; a *= .9
with wave.open(WK + 'a.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())
m = subprocess.run(['ffmpeg', '-hide_banner', '-i', WK + 'a.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
I = float([l for l in m.splitlines() if 'I:' in l][-1].split()[1]); G = -15 - I
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', WK + 'c%04d.png', '-i', WK + 'a.wav',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', '30',
                '-af', 'volume=%.1fdB,alimiter=limit=0.89:level=false' % G, '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-shortest', OUT], check=True)
print('OUT', OUT, 'dur %.1f' % TOT, 'held', A[3], B[3], 'starts', A[2], B[2])
