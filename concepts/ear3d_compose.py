# exp_ear WRONG NOTE: same frames as tune3d.py, ONE note detuned on purpose (WRONG=1-based note no., SEMI=+/-semitones,
# chosen before the render and logged). Bar colour/length stay the TRUE note so only the ear can find it.
# Compose exp_tune reels from tune3d.py frames + tune.json: NAME THE TUNE text from frame 0, note counter,
# own xylophone synth at the exact keyframed hit times (+ soft shaker on the beat), answer on the end card.
# usage: SRC=/tmp/tune/ TITLE='JINGLE BELLS' CREDIT='J. L. Pierpont, 1857 · public domain' python3 tune3d_compose.py OUT.mp4
import os, sys, json, subprocess, wave, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
SRC = os.environ.get('SRC', '/tmp/tune/'); WK = SRC + 'comp/'; os.makedirs(WK, exist_ok=True)
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/out/reel.mp4'
os.makedirs(os.path.dirname(OUT), exist_ok=True)
TITLE = os.environ.get('TITLE', 'JINGLE BELLS'); CREDIT = os.environ.get('CREDIT', 'J. L. Pierpont, 1857 · public domain')
NEXTL = os.environ.get('NEXTL', 'NEXT: a new tune to name')
FPS = 24; tj = json.load(open(SRC + 'tune.json')); TIMES = tj['times']; NOTES = list(tj['notes']); N = len(TIMES)
WRONG = int(os.environ['WRONG']); SEMI = int(os.environ.get('SEMI', 1)); NOTES[WRONG - 1] += SEMI
NAMES = ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
def nm(m): return NAMES[m % 12]
FRAMES = sorted(int(f[1:5]) for f in os.listdir(SRC) if f.startswith('f') and f.endswith('.png'))
FB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
W, H = 1080, 1920
def font(s): return ImageFont.truetype(FB, s)
def txt(d, y, s, size, fill=(255, 255, 255), stroke=10):
    f = font(size); w = d.textlength(s, font=f)
    while w > W - 60 and size > 30: size -= 4; f = font(size); w = d.textlength(s, font=f)
    d.text(((W - w) / 2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
def look(im): return ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.25)).enhance(1.08)
n = 0
for f in FRAMES:
    t = (f - 1) / FPS
    im = look(Image.open(SRC + 'f%04d.png' % f).convert('RGB').resize((W, H), Image.LANCZOS)); d = ImageDraw.Draw(im)
    played = sum(1 for x in TIMES if x <= t + 1e-6)
    txt(d, 140, 'SPOT THE WRONG NOTE', 104, fill=(255, 90, 90), stroke=13)
    txt(d, 280, 'one bar is out of tune · which number?', 54, stroke=8)
    txt(d, 1560, 'NOTE %d / %d' % (max(1, played), N), 92, stroke=12)
    txt(d, 1790, 'sound on · count the bars', 46, stroke=7)
    im.save(WK + 'c%04d.png' % n); n += 1
live_n = n
last = Image.open(SRC + 'f%04d.png' % FRAMES[-1]).convert('RGB').resize((W, H), Image.LANCZOS)
last = ImageEnhance.Brightness(last.filter(ImageFilter.GaussianBlur(7))).enhance(.45); d = ImageDraw.Draw(last)
txt(d, 380, 'THE WRONG NOTE WAS', 76)
txt(d, 480, '#%d' % WRONG, 200, fill=(255, 90, 90), stroke=14)
txt(d, 730, 'played %s instead of %s' % (nm(NOTES[WRONG - 1]), nm(NOTES[WRONG - 1] - SEMI)), 56, stroke=8)
txt(d, 830, TITLE + ' · ' + CREDIT, 40, stroke=6)
txt(d, 960, 'Did you hear it?', 66, stroke=9)
txt(d, 1120, NEXTL, 60)
txt(d, 1300, 'FOLLOW @CRUSH.MULTIPLY', 68, fill=(255, 215, 60))
txt(d, 1400, os.environ.get('FOLLOWL', 'to test your ear again'), 54, stroke=7)
for i in range(int(3.2 * FPS)): last.save(WK + 'c%04d.png' % n); n += 1
TOT = n / FPS

SR = 44100; a = np.zeros(int(TOT * SR) + SR); rng = np.random.default_rng(5)
def at(t): return int(t * SR)
def add(t, s):
    i = at(t); a[i:i + len(s)] += s[:max(0, len(a) - i)]
def xylo(t, m, amp=.7):
    f = 440 * 2 ** ((m + 12 - 69) / 12)   # one octave up: brighter, xylophone range
    k = np.arange(int(1.4 * SR)) / SR
    s = (np.sin(2 * np.pi * f * k) * np.exp(-k * 4) + .45 * np.sin(2 * np.pi * f * 3.93 * k) * np.exp(-k * 14)
         + .2 * np.sin(2 * np.pi * f * 9.2 * k) * np.exp(-k * 30))
    add(t, amp * s * np.minimum(1, k * 1500))
def shaker(t, amp=.06):
    k = np.arange(int(.09 * SR)) / SR
    nz = rng.standard_normal(len(k)); nz = nz - np.convolve(nz, np.ones(4) / 4, 'same')
    add(t, amp * nz * np.exp(-k * 50))
for t, m in zip(TIMES, NOTES): xylo(t, m)
q = float(os.environ.get('Q', 0.3)); t = TIMES[0]
while t < TIMES[-1] + .3: shaker(t); t += q
e0 = live_n / FPS; k = np.arange(at(TOT - e0)) / SR
add(e0, .25 * sum(np.sin(2 * np.pi * f * k) for f in (523.3, 659.3, 784.0)) * np.exp(-k * 1.1))
a = a[:at(TOT)]; a /= np.max(np.abs(a)) + 1e-9; a *= .9
with wave.open(WK + 'a.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())
m = subprocess.run(['ffmpeg', '-hide_banner', '-i', WK + 'a.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
I = float([l for l in m.splitlines() if 'I:' in l][-1].split()[1]); G = -15 - I
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', WK + 'c%04d.png', '-i', WK + 'a.wav',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', '30',
                '-af', 'volume=%.1fdB,alimiter=limit=0.89:level=false' % G, '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-shortest', OUT], check=True)
print('OUT', OUT, 'dur %.1f' % TOT)
