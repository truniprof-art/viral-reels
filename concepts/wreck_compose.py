# exp_wreck composer: clean HUD (question + PARTS LEFT counter + part pop-ups), synth sound design timed to sim events, end card.
# usage: SRC=dir SIM=sim.json F0=5 F1=334 python3 wreck_compose.py OUT.mp4    (LAST=n: use fewer frames for a preview)
import os, sys, json, subprocess, wave, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
E = os.environ.get; SRC = E('SRC'); S = json.load(open(E('SIM'))); M = json.load(open(SRC + '/meta.json')); OUT = sys.argv[1]
F0, F1 = int(E('F0', 5)), int(E('F1', 330)); FPS = 24; W, H = 1080, 1920; T0 = F0 / FPS
lost = [(t, n) for t, n, _ in S['lost']]; NP = len(S['parts'])
LAB = dict(bumper_f='FRONT BUMPER', bumper_r='REAR BUMPER', hood='HOOD', door_l='DOOR', door_r='DOOR', lightbar='LIGHTS', tailgate='TAILGATE', fender_fl='FENDER', fender_fr='FENDER', fender_rl='FENDER', fender_rr='FENDER', spare='SPARE WHEEL', stack_l='EXHAUST', stack_r='EXHAUST')
FB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'; font = lambda s: ImageFont.truetype(FB, int(s))
def label(im, xy, s, size, fill, a=1., anchor='mm', shadow=.75):
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay); d.text((xy[0], xy[1] + 5), s, font=font(size), fill=(0, 0, 0, int(255 * shadow * a)), anchor=anchor, stroke_width=5, stroke_fill=(0, 0, 0, int(255 * shadow * a)))
    lay = lay.filter(ImageFilter.GaussianBlur(7)); d = ImageDraw.Draw(lay); d.text(xy, s, font=font(size), fill=(*fill, int(255 * a)), anchor=anchor, stroke_width=2, stroke_fill=(0, 0, 0, int(200 * a))); im.alpha_composite(lay)
vg = Image.new('L', (W, H), 0); ImageDraw.Draw(vg).ellipse((-420, -300, W + 420, H + 300), fill=255); vg = vg.filter(ImageFilter.GaussianBlur(220))
def grade(im):
    im = im.resize((W, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2.2, 70, 2)); im = ImageEnhance.Color(im).enhance(1.18); im = ImageEnhance.Contrast(im).enhance(1.10)
    return Image.composite(im, ImageEnhance.Brightness(im).enhance(.62), vg)
def hud(im, t):
    n = NP - sum(1 for tt, _ in lost if tt <= t); last = max([tt for tt, _ in lost if tt <= t], default=-9); k = max(0, 1 - (t - last) / .28)
    label(im, (W / 2, 262), 'HOW MUCH OF THE TRUCK', 62, (255, 255, 255)); label(im, (W / 2, 336), 'WILL BE LEFT?', 80, (255, 205, 60))
    d = ImageDraw.Draw(im); x0, gap = 170, 8; w = (W - 2 * x0 - gap * (NP - 1)) / NP
    for i in range(NP):
        x = x0 + i * (w + gap); on = i < n; fresh = (not on) and i < n + sum(1 for tt, _ in lost if tt <= t and t - tt < .28)
        d.rounded_rectangle((x, 402, x + w, 430), 8, fill=(255, 120, 30, 255) if on else ((255, 255, 255, 255) if fresh else (30, 30, 34, 170)), outline=(0, 0, 0, 160), width=2)
    label(im, (W / 2, 486), 'PARTS LEFT: %d / %d' % (n, NP), 58 * (1 + .22 * k), (255, 255, 255) if n > 4 else (255, 90, 70))
rng = np.random.default_rng(3); pops = []; used = []
for t, n in lost:   # one pop-up per part, stacked when several come off together
    f = min(int(t * FPS) + 1, len(M['meta']) - 1); x, y, z = M['meta'][f][n]; c = M['meta'][f]['chassis']
    if not (0 < x < 1 and 0 < y < 1 and z > 0): x, y = c[0], c[1] - .08
    X, Y = min(max(x * W, 260), W - 260), min(max(y * H, 640), 1450)
    while any(abs(t - u[0]) < .75 and abs(Y - u[2]) < 62 for u in used): Y += 64 if Y < 1500 else -500
    used.append((t, X, Y)); pops.append((t, LAB[n], X, Y))
def popups(im, t):
    for tt, s, x, y in pops:
        a = t - tt
        if 0 <= a < .8: label(im, (x, y - 70 * a), '- ' + s, 56 * (1 + .35 * max(0, 1 - a / .12)), (255, 225, 90), a=min(1, (.8 - a) / .25))
last = int(E('LAST', F1)); N = last - F0
ENDN = 46; TOT = (N + ENDN) / FPS
# ---------- sound ----------
SR = 44100; L = int(TOT * SR) + SR; a = np.zeros(L); tt = np.arange(L) / SR
def add(t, s, g=1.):
    i = int((t - T0) * SR)
    if i < 0: s = s[-i:]; i = 0
    s = s[:max(0, L - i)]; a[i:i + len(s)] += g * s
def lp(x, fc): 
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X / (1 + (f / fc) ** 4) ** .5, len(x))
def hp(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X * (f / fc) ** 2 / (1 + (f / fc) ** 4) ** .5, len(x))
nz = lambda d: rng.normal(0, 1, int(d * SR)); ev = lambda d, r: np.exp(-np.arange(int(d * SR)) / SR * r)
def boom(f0=70, d=.7): k = np.arange(int(d * SR)) / SR; return np.sin(2 * np.pi * np.cumsum(f0 * (.45 + .9 * np.exp(-k * 14))) / SR) * ev(d, 6) + .5 * lp(nz(d), 220) * 4 * ev(d, 10)
def crunch(d=.5): 
    x = np.zeros(int(d * SR))
    for _ in range(26): i = int(rng.random() ** 2 * d * .8 * SR); b = hp(nz(.05), 500) * ev(.05, 90) * rng.uniform(.3, 1); x[i:i + len(b)] += b[:len(x) - i]
    return x
def clang(f=520, d=.9): k = np.arange(int(d * SR)) / SR; return sum(g * np.sin(2 * np.pi * f * r * k + r) * np.exp(-k * q) for r, g, q in ((1, .5, 6), (1.51, .5, 7), (2.32, .4, 9), (3.13, .35, 11), (4.57, .3, 14), (6.1, .2, 18))) + .5 * hp(nz(d), 2000) * ev(d, 45)
def drumhit(f=170): d = .45; k = np.arange(int(d * SR)) / SR; return sum(g * np.sin(2 * np.pi * f * r * k) * np.exp(-k * q) for r, g, q in ((1, .8, 11), (1.6, .5, 13), (2.7, .4, 17), (4.1, .3, 24))) + .3 * nz(d) * ev(d, 60)
def shatter():
    d = 1.3; x = hp(nz(d), 3000) * ev(d, 9) * .9
    for _ in range(70): i = int(rng.random() ** 1.6 * 1.0 * SR); f = rng.uniform(2600, 9000); k = np.arange(int(.18 * SR)) / SR; b = np.sin(2 * np.pi * f * k) * np.exp(-k * rng.uniform(25, 60)) * rng.uniform(.1, .45); x[i:i + len(b)] += b[:len(x) - i]
    return x
P = np.array([f[0][:3] for f in S['frames']]); v = np.clip(np.gradient(P[:, 0]) * FPS, 0, 30); ft = np.arange(len(v)) / FPS
air = np.array([1. if min(f[1][2], f[3][2]) > S['wr'] + .25 else 0. for f in S['frames']]); air = np.convolve(air, np.ones(3) / 3, 'same')
ts = tt + T0; vi = np.interp(ts, ft, v); ai = np.interp(ts, ft, air); gear = 1 + .10 * np.sign(np.sin(ts * 2.1))
rpm = (46 + 2.6 * vi * gear + 26 * ai); rpm = np.convolve(rpm, np.ones(2205) / 2205, 'same'); ph = 2 * np.pi * np.cumsum(rpm) / SR
eng = sum(g * np.sin(h * ph + 1.3 * h) for h, g in ((.5, .5), (1, 1), (1.5, .55), (2, .8), (3, .5), (4, .45), (6, .28), (8, .2))); eng = np.tanh(1.6 * eng) * (1 + .25 * np.sin(ph * .5)) + .35 * lp(rng.normal(0, 1, L), 900) * (1 + np.sin(ph))
on = ts < 12.75; fade = np.clip((12.95 - ts) / .3, 0, 1); a += .17 * eng * fade
gr = lp(rng.normal(0, 1, L), 500) * 2.2; a += .13 * gr * (1 - ai) * np.clip(vi / 17, 0, 1) * fade
add(.43, crunch(.6), 1.3); add(.43, boom(80), .9); add(.44, clang(330, .5), .3)
[add(t, boom(95, .3), .5) for t in (1.27, 1.45, 1.53, 1.71, 1.78, 1.97)]
[add(4.98 + rng.random() ** 1.5 * .9, drumhit(rng.uniform(130, 260)), rng.uniform(.25, .6)) for _ in range(20)]; add(4.98, boom(75), .8)
add(5.86, shatter(), 1.0); add(5.86, boom(90), .6)
for t in (7.08, 7.66): add(t, boom(52, 1.), 1.5); add(t, crunch(.4), .8); add(t, clang(210, 1.), .6)
add(8.86, clang(400, 1.2), .8); add(8.86, boom(60), .8)
for f in range(1, len(air) - 1):   # landings
    if air[f - 1] > .5 and air[f] <= .5: add(f / FPS, boom(62, .8), .9); add(f / FPS, crunch(.25), .35)
for i, (t, n) in enumerate(lost): add(t + .015 * (i % 4), clang(rng.uniform(430, 900), .8), .32); add(t + rng.uniform(.35, .6), clang(rng.uniform(600, 1300), .4), .14)
add(12.58, boom(45, 1.4), 1.8); add(12.58, crunch(.7), 1.2); add(12.6, clang(180, 1.4), .8)
wh = nz(1.0); k = np.arange(len(wh)) / SR; add(12.95, lp(wh, 900) * 2 * np.sin(np.pi * k) ** 2, .35)
tc = T0 + N / FPS; add(tc - .02, boom(38, 1.8), 2.0); add(tc, crunch(.9), 1.2); [add(tc + .1 + rng.random() * .9, clang(rng.uniform(300, 900), .7), .25) for _ in range(6)]
bpm = 140; bt = 60 / bpm; k = 0   # driving beat under everything, stops when the truck hits the rim
while k * bt / 2 < 12.55 - T0:
    t = T0 + k * bt / 2
    if k % 4 == 0: add(t, boom(58, .28), .42)
    if k % 8 == 4: add(t, hp(nz(.16), 900) * ev(.16, 26), .22)
    add(t, hp(nz(.04), 7000) * ev(.04, 110), .10)
    f = (55, 55, 65.4, 49)[(k // 16) % 4]; q = np.arange(int(bt / 2 * SR)) / SR; add(t, np.tanh(2 * np.sin(2 * np.pi * f * q)) * np.exp(-q * 7), .15); k += 1
a = a[:int(TOT * SR)]; a = np.tanh(a / (np.percentile(np.abs(a), 99.5) + 1e-9) * 1.1); a /= np.abs(a).max() / .92; a[-int(.25 * SR):] *= np.linspace(1, 0, int(.25 * SR))
with wave.open('/tmp/wreck/a.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())
m = subprocess.run(['ffmpeg', '-hide_banner', '-i', '/tmp/wreck/a.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr; I = float([l for l in m.splitlines() if 'I:' in l][-1].split()[1])
print('dur', TOT, 'LUFS', I)
if E('AUDIO'): sys.exit()
# ---------- video ----------
ff = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', '24', '-i', '-', '-i', '/tmp/wreck/a.wav', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p',
                       '-af', 'volume=%.1fdB,alimiter=limit=0.89:level=false' % (-14.5 - I), '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
for f in range(F0, last):
    im = grade(Image.open(SRC + '/f%04d.jpg' % f).convert('RGB')).convert('RGBA'); t = f / FPS; hud(im, t); popups(im, t); im = im.convert('RGB')
    if E('STILLS') and str(f) in E('STILLS').split(','): im.save('/tmp/wreck/still%04d.jpg' % f)
    ff.stdin.write(im.tobytes())
base = grade(Image.open(SRC + '/f%04d.jpg' % (last - 1)).convert('RGB')).filter(ImageFilter.GaussianBlur(14)); n = NP - len(lost)
for i in range(ENDN):
    k = min(1, i / 5); im = ImageEnhance.Brightness(base).enhance(1 - .62 * k).convert('RGBA'); p = 1 + .5 * (1 - k)
    label(im, (W / 2, 700), '%d / %d' % (n, NP), 250 * p, (255, 90, 60)); label(im, (W / 2, 880), 'PARTS LEFT', 84, (255, 255, 255))
    if i > 9: label(im, (W / 2, 1130), 'FOLLOW @CRUSH.MULTIPLY', 68, (255, 205, 60)); label(im, (W / 2, 1220), 'to see what drives this track next', 48, (255, 255, 255))
    ff.stdin.write(im.convert('RGB').tobytes())
ff.stdin.close(); ff.wait(); print('OUT', OUT)
