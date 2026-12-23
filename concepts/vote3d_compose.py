# exp_vote — WHICH ONE IS BEST? Three public-domain melodies, each played on its own tune3d.py scene (own wall +
# marble colour), big number + title + year on screen from frame 0, own xylophone synth at the keyframed hit times,
# end card shows all three side by side and asks which one is best. No promise to act on the vote.
# usage: SEGS='/tmp/vote/s1/|HARK! THE HERALD|Mendelssohn · 1840;/tmp/vote/s2/|...' HEAD='WHICH CAROL IS BEST?' \
#        python3 vote3d_compose.py OUT.mp4
import os, sys, json, subprocess, wave, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/out/reel.mp4'
WK = '/tmp/vote/comp/'; os.makedirs(WK, exist_ok=True)
HEAD = os.environ.get('HEAD', 'WHICH CAROL IS BEST?')
SUBL = os.environ.get('SUBL', 'a new 3-way music vote every day')
SEGS = [s.split('|') for s in os.environ['SEGS'].split(';')]
COLS = [(90, 220, 230), (255, 200, 70), (200, 210, 255)]
FPS = 24; W, H = 1080, 1920
FB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
def font(s): return ImageFont.truetype(FB, s)
def txt(d, y, s, size, fill=(255, 255, 255), stroke=10, cx=W / 2, maxw=W - 60):
    f = font(size); w = d.textlength(s, font=f)
    while w > maxw and size > 26: size -= 4; f = font(size); w = d.textlength(s, font=f)
    d.text((cx - w / 2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
def look(im): return ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.2)).enhance(1.06)
n = 0; hits = []; thumbs = []
for k, (src, title, year, *_r) in enumerate(SEGS):
    tj = json.load(open(src + 'tune.json'))
    frames = sorted(int(f[1:5]) for f in os.listdir(src) if f.startswith('f') and f.endswith('.png'))
    t0 = n / FPS
    for t, m in zip(tj['times'], tj['notes']): hits.append((t0 + t, m, k))
    for f in frames:
        im = look(Image.open(src + 'f%04d.png' % f).convert('RGB').resize((W, H), Image.LANCZOS)); d = ImageDraw.Draw(im)
        txt(d, 120, HEAD, 104, fill=(255, 215, 60), stroke=12)
        # progress chips 1 2 3
        for j in range(3):
            cx = W / 2 + (j - 1) * 150; on = j == k
            d.ellipse((cx - 52, 280, cx + 52, 384), fill=COLS[j] if on else (40, 40, 50), outline=(0, 0, 0), width=6)
            txt(d, 286, str(j + 1), 70, fill=(0, 0, 0) if on else (150, 150, 160), stroke=0, cx=cx)
        txt(d, 1420, str(k + 1), 250, fill=COLS[k], stroke=16)
        txt(d, 1700, title, 74, stroke=10)
        txt(d, 1800, year, 46, stroke=7)
        im.save(WK + 'c%04d.png' % n); n += 1
    mid = frames[len(frames) // 2]
    thumbs.append(look(Image.open(src + 'f%04d.png' % mid).convert('RGB')))
live_n = n
# end card: the three scenes side by side
card = Image.new('RGB', (W, H), (12, 10, 20)); d = ImageDraw.Draw(card)
tw, th = 330, 587
for j, im in enumerate(thumbs):
    x = 30 + j * (tw + 15); card.paste(im.resize((tw, th), Image.LANCZOS), (x, 420))
    d.rectangle((x, 420, x + tw, 420 + th), outline=COLS[j], width=8)
    txt(d, 1030, str(j + 1), 120, fill=COLS[j], stroke=10, cx=x + tw / 2)
    lab = (SEGS[j][3] if len(SEGS[j]) > 3 else SEGS[j][1]).split('/')
    for li, ln in enumerate(lab): txt(d, 1180 + li * 60, ln, 46, stroke=6, cx=x + tw / 2, maxw=tw - 16)
txt(d, 150, HEAD, 100, fill=(255, 215, 60), stroke=12)
txt(d, 290, '1, 2 or 3 — which one?', 60, stroke=8)
txt(d, 1360, 'all three are public domain', 40, stroke=6)
txt(d, 1520, 'FOLLOW @CRUSH.MULTIPLY', 72, fill=(255, 215, 60))
txt(d, 1620, SUBL, 50, stroke=7)
for i in range(int(3.0 * FPS)): card.save(WK + 'c%04d.png' % n); n += 1
TOT = n / FPS

SR = 44100; a = np.zeros(int(TOT * SR) + SR)
def at(t): return int(t * SR)
def add(t, s):
    i = at(t); a[i:i + len(s)] += s[:max(0, len(a) - i)]
TIMBRE = [(4, 3.93, 14), (2.6, 2.0, 6), (5.5, 5.4, 20)]   # xylophone / soft bell / glass, one per option
for t, m, k in hits:
    dec, h2, d2 = TIMBRE[k]; f = 440 * 2 ** ((m + 12 - 69) / 12); kk = np.arange(int(1.3 * SR)) / SR
    s = np.sin(2 * np.pi * f * kk) * np.exp(-kk * dec) + .4 * np.sin(2 * np.pi * f * h2 * kk) * np.exp(-kk * d2)
    add(t, .7 * s * np.minimum(1, kk * 1500))
e0 = live_n / FPS; kk = np.arange(at(TOT - e0)) / SR
add(e0, .25 * sum(np.sin(2 * np.pi * f * kk) for f in (523.3, 659.3, 784.0)) * np.exp(-kk * 1.1))
a = a[:at(TOT)]; a /= np.max(np.abs(a)) + 1e-9; a *= .9
with wave.open(WK + 'a.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())
m = subprocess.run(['ffmpeg', '-hide_banner', '-i', WK + 'a.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
I = float([l for l in m.splitlines() if 'I:' in l][-1].split()[1]); G = -15 - I
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', WK + 'c%04d.png', '-i', WK + 'a.wav',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', '30',
                '-af', 'volume=%.1fdB,alimiter=limit=0.89:level=false' % G, '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-shortest', OUT], check=True)
print('OUT', OUT, 'dur %.1f' % TOT, 'live', live_n)
