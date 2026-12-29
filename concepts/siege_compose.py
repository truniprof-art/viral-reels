# Compose exp_siege reels from siege_render.py frames + siege_sim.py json (D92 text rule: ONE title line + ONE live meter).
# Meter 'WALL n% · SHOT k' from the sim (n = blocks still within 12 cm of where they were built); BREACHED! call-out at the sim's
# breach time; short end card. Own synth sound: whoosh, impact, crumble driven by real block motion.
# env NOHIT (D94: no HIT! pops) END3 (3-line end card)
# usage: SRC=fr SIM=s12.json NFR=178 python3 siege_compose.py OUT.mp4  (env TITLE WHYL NEXTL FOLL ENDBIG)
import os, sys, json, subprocess, wave, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
E = os.environ.get; SRC = E('SRC', 'fr'); WK = SRC + '/comp/'; os.makedirs(WK, exist_ok=True); OUT = sys.argv[1]
S = json.load(open(E('SIM', 's12.json'))); FPS = 24; NF = int(E('NFR', len(S['frames']))); HT = [h for h in S['hitt'] if h is not None]; PC = S['pct']
BRT = S['breach']; SH0 = S['shot0']
if E('NOBR'): BRT = None   # wall already breached in an earlier reel
GDT = S.get('goldt') if E('GOLD') else None   # GOLD env: outcome call-out = gold block knocked off (sim: moved > 30 cm)
TGT = float(E('TGT', 0)); TGTT = next((f / FPS for f, p in enumerate(PC) if p < TGT), None) if TGT else None
FB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'; W, H = 1080, 1920
def font(s): return ImageFont.truetype(FB, s)
def txt(d, y, s, size, fill=(255, 255, 255), stroke=10):
    f = font(size); w = d.textlength(s, font=f)
    while w > W - 60: size -= 4; f = font(size); w = d.textlength(s, font=f)
    d.text(((W - w) / 2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
def look(im): return ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.15)).enhance(1.08)
def frame(f):
    t = f / FPS; im = look(Image.open('%s/f%04d.jpg' % (SRC, f)).convert('RGB').resize((W, H), Image.LANCZOS)); d = ImageDraw.Draw(im)
    txt(d, 110, E('TITLE', 'HOW MANY SHOTS TO BREACH IT?'), 92, fill=(255, 215, 60), stroke=12)
    k = kh = sum(1 for h in HT if h <= t + .02); pc = PC[f]
    if E('SHOTBYTIME'): k = sum(1 for i in range(S['params']['SHOTS']) if .4 + i * S['params']['PERIOD'] <= t + .02)
    col = (255, 255, 255) if pc > 85 else (255, 190, 90) if pc > 60 else (255, 90, 70)
    txt(d, 1560, ('WALL %.1f%%  ·  SHOT %d' if E('DEC') else 'WALL %d%%  ·  SHOT %d') % ((pc if E('DEC') else round(pc)), SH0 + max(1, k)), 104, fill=col, stroke=12)
    if GDT is not None and t >= GDT and t - GDT < 1.8:
        age = t - GDT; txt(d, 1340, E('GOLDL', 'GOLD DOWN!'), int(150 * (1 + .25 * max(0, 1 - age / .2))), fill=(255, 215, 60), stroke=14)
    elif TGTT is not None and t >= TGTT and t - TGTT < 1.6:
        age = t - TGTT; txt(d, 1340, E('TGTL', 'UNDER %d%%!' % TGT), int(150 * (1 + .25 * max(0, 1 - age / .2))), fill=(255, 90, 70), stroke=14)
    elif BRT is not None and t >= BRT and t - BRT < 1.6:
        age = t - BRT; txt(d, 1340, 'BREACHED!', int(150 * (1 + .25 * max(0, 1 - age / .2))), fill=(255, 90, 70), stroke=14)
    elif not E('NOHIT') and kh and t - HT[kh - 1] < .5 and (BRT is None or t < BRT) and (TGTT is None or t < TGTT):
        age = t - HT[kh - 1]; txt(d, 1380, 'HIT!', int(120 * (1 + .3 * max(0, 1 - age / .15))), stroke=12)
    return im
for f in range(NF): frame(f).save(WK + 'c%04d.png' % f)
n = NF
endc = Image.open('%s/f%04d.jpg' % (SRC, NF - 1)).convert('RGB').resize((W, H), Image.LANCZOS)
endc = ImageEnhance.Brightness(endc.filter(ImageFilter.GaussianBlur(8))).enhance(.45); d = ImageDraw.Draw(endc)
txt(d, 330, E('ENDBIG', 'BREACHED' if BRT is not None else 'IT HELD'), 160, fill=(255, 90, 70) if BRT is not None else (120, 255, 140), stroke=14)
if not E('END3'):   # END3 (D94): end card = 3 lines only (ENDBIG + FOLLOW + FOLL)
    txt(d, 530, E('WHYL', ''), 56, stroke=7)
    txt(d, 780, E('NEXTL', 'NEXT: SAME WALL, MORE SHOTS'), 58, fill=(140, 230, 255), stroke=8)
txt(d, 960, 'FOLLOW @CRUSH.MULTIPLY', 84, fill=(255, 215, 60), stroke=11)
txt(d, 1070, E('FOLL', 'the damage carries over: same wall every reel'), 52, stroke=7)
for i in range(int(2.4 * FPS)): endc.save(WK + 'c%04d.png' % n); n += 1
TOT = n / FPS; SR = 44100; a = np.zeros(int(TOT * SR) + SR); rng = np.random.default_rng(7)
def add(t, s):
    i = max(0, int(t * SR)); a[i:i + len(s)] += s[:max(0, len(a) - i)]
# wind bed
nz = rng.standard_normal(int(NF / FPS * SR)); a[:len(nz)] += np.convolve(nz, np.ones(200) / 200, 'same') * .6
for h in HT:
    if h > NF / FPS: continue
    L = int(SR * .45); tt = np.arange(L) / SR; wh = np.convolve(rng.standard_normal(L), np.ones(30) / 30, 'same') * np.sin(np.pi * tt / tt[-1]) ** 2 * 1.2
    add(h - .45, wh)
    L = int(SR * .8); tt = np.arange(L) / SR
    add(h, (np.sin(2 * np.pi * 55 * tt) * 1.2 + np.convolve(rng.standard_normal(L), np.ones(6) / 6, 'same') * 2) * np.exp(-tt * 9))
# crumble: block motion per frame from the sim
FR = S['frames']
for f in range(1, NF):
    mv = sum(min(.2, abs(FR[f][i][0] - FR[f - 1][i][0]) + abs(FR[f][i][1] - FR[f - 1][i][1]) + abs(FR[f][i][2] - FR[f - 1][i][2])) for i in range(len(FR[f])))
    if mv > .02:
        L = int(SR / FPS * 2); tt = np.arange(L) / SR
        add(f / FPS, np.convolve(rng.standard_normal(L), np.ones(3) / 3, 'same') * min(1.5, mv * .8) * np.exp(-tt * 20))
L2 = int(SR * 2.2); t3 = np.arange(L2) / SR; add(NF / FPS + .1, .12 * sum(np.sin(2 * np.pi * f * t3) for f in (220., 277.2, 329.6)) * np.exp(-t3 * 1.2))
a = a[:int(TOT * SR)]; a /= np.max(np.abs(a)) + 1e-9; a *= .9
with wave.open(WK + 'a.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())
m = subprocess.run(['ffmpeg', '-hide_banner', '-i', WK + 'a.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
I = float([l for l in m.splitlines() if 'I:' in l][-1].split()[1]); G = -15 - I
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', WK + 'c%04d.png', '-i', WK + 'a.wav',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', '30',
                '-af', 'volume=%.1fdB,alimiter=limit=0.89:level=false' % G, '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-shortest', OUT], check=True)
print('OUT', OUT, 'dur %.1f' % TOT, 'breach', BRT, 'gain', round(G, 1))
