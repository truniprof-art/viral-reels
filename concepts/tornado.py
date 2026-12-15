"""SAME WEIGHT, WHICH SHAPE HOLDS? (exp_tornado, reel 1+, started 2026-12-15 15:47 slot).
Front view, 5 rows. Five faceless 2D vehicles, ALL 2,000 kg and ALL the same side area (9 m^2; a taller body is
shorter), stand on their own identical road strip while one shared, rising tornado wind (the SAME wind curve for
every row) pushes them from the left. Wind force = 0.5*rho*v^2*Cd*A on the side area, applied at the side-area
centre; drag Cd set by shape. Plain pymunk rigid bodies (tyre friction 0.9). FLIPPED = rolled past 90 deg;
BLOWN OFF = slid past the road edge. Vehicle params and the wind curve are fixed before the run; the result is
whatever the sim does.
Reference genre: Oddly Engineered Animations 'TIV 2 or Dominator: Which One Holds Its Ground?'
youtube.com/shorts/9rS9AepRW3U (1.97M) -- own 2D drawing, own synth sound, nothing borrowed.
usage: EP=N python3 -B tornado.py OUT.mp4   (DRY=1 prints the outcome only)
"""
import math, os, sys
import numpy as np
import pymunk
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1]); EP = os.environ.get("EP", "")
V0 = float(os.environ.get("V0", "130")); SL = float(os.environ.get("SL", "7.0"))   # km/h at t=0, km/h per s
TEND = float(os.environ.get("TEND", "19"))
NEXT = os.environ.get("NEXT", "NEXT: THE WINNER vs A STRONGER TORNADO")
MASS, AREA, MU, RHO, G = 2000.0, 9.0, 0.9, 1.2, 9.81
EDGE = 6.5                                    # m from start to the road edge (downwind)
# name, colour, base width, body height, clearance, top-width ratio, Cd
VEH = [("FLAT CAR", (.95, .35, .3), 2.4, 1.2, .25, .80, .80),
       ("WEDGE", (.3, .62, .95), 2.2, 1.6, .30, .20, .55),
       ("PICKUP", (.97, .80, .25), 2.0, 1.8, .40, .85, .90),
       ("LIFTED", (.35, .80, .45), 2.3, 1.8, 1.00, .85, 1.00),
       ("VAN", (.78, .5, .95), 1.9, 2.6, .35, .92, 1.05)]
DT = 1 / 240


def wind(t):                                   # identical for every row
    return V0 + SL * t + 6 * math.sin(2.1 * t) + 4 * math.sin(5.3 * t + 1.0)


def build(v):
    name, col, w, h, c, top, cd = v
    sp = pymunk.Space(); sp.gravity = (0, -G)
    g = pymunk.Segment(sp.static_body, (-30, 0), (EDGE, 0), .02); g.friction = MU; sp.add(g)
    b = pymunk.Body()
    tw = w * top
    poly = [(-w / 2, c), (w / 2, c), (tw / 2, c + h), (-tw / 2, c + h)]
    if name == "WEDGE": poly = [(-w / 2, c), (w / 2, c), (w / 2 - .25, c + h * .45), (tw / 2, c + h), (-tw / 2, c + h)]
    ps = pymunk.Poly(b, poly); ps.mass = MASS * .86; ps.friction = .5
    r = max(.32, c * .58)
    wheels = []
    for sx in (-1, 1):
        s = pymunk.Circle(b, r, (sx * (w / 2 - r * .9), r)); s.mass = MASS * .07; s.friction = MU; wheels.append(s)
    sp.add(b, ps, *wheels)
    # side-area centre (body part, local) -- wind acts here
    cy = c + h * (1 + 2 * top) / (3 * (1 + top))
    return dict(name=name, col=col, w=w, h=h, c=c, cd=cd, sp=sp, b=b, poly=poly, r=r,
                wx=[sx * (w / 2 - r * .9) for sx in (-1, 1)], cy=cy, state="", t=None, v=None, maxang=0.0)


cars = [build(v) for v in VEH]
frames = []; t = 0.0; step = 0
while t < TEND:
    vk = wind(t); vm = vk / 3.6; q = .5 * RHO * vm * vm
    for c in cars:
        b = c["b"]
        if c["state"] and t > c["t"] + 1.5: continue
        th = b.angle
        expo = (c["h"] * abs(math.cos(th)) + c["w"] * abs(math.sin(th))) / c["h"]
        if not c["state"]: b.apply_force_at_world_point((q * c["cd"] * AREA * expo, 0), b.local_to_world((0, c["cy"])))
        c["sp"].step(DT)
        c["maxang"] = max(c["maxang"], abs(b.angle))
        if not c["state"]:
            if abs(b.angle) > math.pi / 2: c["state"] = "FLIPPED"; c["t"] = t; c["v"] = vk
            elif b.position.x > EDGE + .2: c["state"] = "BLOWN OFF"; c["t"] = t; c["v"] = vk
    if step % 8 == 0:
        frames.append((t, vk, [(c["b"].position.x, c["b"].position.y, c["b"].angle, c["state"], c["t"]) for c in cars]))
    t += DT; step += 1
    if all(c["state"] for c in cars) and t > max(c["t"] for c in cars) + 1.5: break
SIM = t
for c in cars:
    if not c["state"]: c["state"] = "HELD"; c["t"] = SIM
held = [c for c in cars if c["state"] == "HELD"]
for c in sorted(cars, key=lambda c: c["t"]):
    print(f'{c["name"]:9s} {c["state"]:9s} {c["t"]:.2f}s at {c["v"] or 0:.0f} km/h  maxang {math.degrees(c["maxang"]):.0f}')
print("HELD", len(held), "sim", round(SIM, 2), "wind end", round(wind(SIM)))
if os.environ.get("DRY"): sys.exit()

RES = (f"{held[0]['name']} HELD" if len(held) == 1 else (f"{len(held)} OF 5 HELD" if held else "NONE HELD"))
END = 2.5; DUR = SIM + END
# ---------------------------------------------------------------- audio (own synth)
syn = Synth(DUR + 1)
n = int(SIM * SR); tt = np.arange(n) / SR
rng = np.random.default_rng(3); wn = rng.normal(0, 1, n)
lp = np.zeros(n); a = 0.0
vk = np.array([wind(x) for x in tt[::441]]); vk = np.repeat(vk, 441)[:n]
k = 0.02 + 0.06 * (vk - 100) / 200
for i in range(n): a += k[i] * (wn[i] - a); lp[i] = a          # wind noise, brighter as it rises
env = (vk / 250) ** 2 * np.minimum(1, tt / .05)
syn._add(0, .5 * lp * env, -.2)
syn.pad(0, [36, 43, 48], SIM, .05)
for c in cars:
    if c["state"] == "FLIPPED": syn.kick(c["t"], .8); syn.mallet(c["t"] + .02, 38, .5)
    elif c["state"] == "BLOWN OFF": syn.kick(c["t"], .6); syn.pluck(c["t"] + .05, 45, .4)
syn.bell(SIM + .05, 72, .5); syn.bell(SIM + .3, 79, .5)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .2)

# ---------------------------------------------------------------- drawing
PX = 92.0; X0 = 400.0; ROW0, RH = 400.0, 296.0
EDGEX = X0 + EDGE * PX
drng = np.random.default_rng(11)
DEB = [(drng.uniform(0, 1), drng.uniform(0, 1), drng.uniform(.5, 1.5), drng.uniform(2, 7)) for _ in range(90)]


def tornado(ctx, tv):
    cx = 150
    for k in range(26):
        y = 330 + k * 62; wdt = 80 + k * 12 + 10 * math.sin(tv * 3 + k)
        ph = tv * 5 + k * .7
        ctx.set_source_rgba(.62, .64, .7, .55); ctx.save(); ctx.translate(cx + 25 * math.sin(tv * 1.3 + k * .25), y)
        ctx.scale(1, .28); ctx.arc(0, 0, wdt, 0, 2 * math.pi); ctx.restore(); ctx.fill()
        ctx.set_source_rgba(.9, .92, .95, .5); ctx.set_line_width(7)
        ctx.save(); ctx.translate(cx + 25 * math.sin(tv * 1.3 + k * .25), y); ctx.scale(1, .28)
        ctx.arc(0, 0, wdt * .8, ph, ph + 2.2); ctx.restore(); ctx.stroke()


def draw_car(ctx, c, x, y, ang, fade):
    ctx.save(); ctx.translate(X0 + x * PX, 0); ctx.scale(PX, -PX); ctx.translate(0, -y)
    ctx.rotate(ang)
    for wx in c["wx"]:
        ctx.set_source_rgba(.07, .07, .09, fade); ctx.arc(wx, c["r"], c["r"], 0, 2 * math.pi); ctx.fill()
        ctx.set_source_rgba(.45, .45, .5, fade); ctx.arc(wx, c["r"], c["r"] * .4, 0, 2 * math.pi); ctx.fill()
    r_, g_, b_ = c["col"]
    ctx.set_source_rgba(r_, g_, b_, fade)
    ctx.move_to(*c["poly"][0])
    for p in c["poly"][1:]: ctx.line_to(*p)
    ctx.close_path(); ctx.fill()
    # windscreen (front view) + lights
    top = c["c"] + c["h"]; ww = c["w"] * .55
    ctx.set_source_rgba(.12, .15, .2, .85 * fade)
    if c["name"] == "WEDGE": ww = c["w"] * .35
    ctx.rectangle(-ww / 2, top - c["h"] * .42, ww, c["h"] * .28); ctx.fill()
    ctx.set_source_rgba(1, .95, .7, fade)
    for sx in (-1, 1):
        ctx.arc(sx * c["w"] * .33, c["c"] + c["h"] * .18, .11, 0, 2 * math.pi); ctx.fill()
    ctx.restore()


def frame_at(T0):
    return frames[min(len(frames) - 1, int(T0 / (8 * DT)))]


BADGE = {"FLIPPED": (.85, .15, .15), "BLOWN OFF": (.9, .45, .1), "HELD": (.15, .7, .35)}
VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
for f in range(int(DUR * FPS)):
    tv = f / FPS
    ft, vk, st = frame_at(min(tv, SIM - 1e-3))
    ctx = vid.ctx()
    # stormy sky
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, .16, .18, .22); g.add_color_stop_rgb(1, .3, .3, .32)
    ctx.set_source(g); ctx.paint()
    tornado(ctx, tv)
    sp = (vk - 80) / 3.6 * 9
    for (dx, dy, sz, ln) in DEB:                                 # debris streaks, speed = wind
        x = (dx * W + sp * tv * (.6 + sz * .4)) % (W + 200) - 100; y = ROW0 - 40 + dy * (H - ROW0)
        ctx.set_source_rgba(.85, .8, .7, .45); ctx.set_line_width(2 * sz)
        ctx.move_to(x, y); ctx.line_to(x - ln * vk / 30, y + 2); ctx.stroke()
    for i, c in enumerate(cars):
        y0 = ROW0 + i * RH; gy = y0 + RH - 34
        x, y, ang, s, tc = st[i]
        ctx.save(); ctx.rectangle(0, y0 - 40, W, RH + 40); ctx.clip()
        ctx.set_source_rgb(.22, .22, .24); ctx.rectangle(0, gy, EDGEX, 34); ctx.fill()
        ctx.set_source_rgb(.95, .85, .3)
        for k in range(0, int(EDGEX), 60): ctx.rectangle(k, gy + 4, 30, 5); ctx.fill()
        ctx.set_source_rgb(.85, .15, .15); ctx.rectangle(EDGEX - 10, gy - 40, 10, 74); ctx.fill()
        ctx.translate(0, gy)
        draw_car(ctx, c, x, y, ang, 1.0)
        ctx.restore()
        text(ctx, c["name"], 150, gy + 28, 26, (1, 1, 1, 1), True, 3)
        if s and tv >= tc:
            col = BADGE[s]; ctx.set_source_rgba(*col, .95); ctx.rectangle(620, y0 + 10, 440, 60); ctx.fill()
            text(ctx, f"{s} AT {c['v']:.0f} KM/H" if c["v"] else s, 840, y0 + 51, 32, (1, 1, 1, 1), True, 1)
    for i, c in enumerate(cars):                                # big event banner for 1.2 s
        x, y, ang, s_, tc = st[i]
        if s_ and s_ != "HELD" and 0 <= tv - tc < 1.2:
            y0 = ROW0 + i * RH; a = min(1, (tv - tc) / .12)
            ctx.set_source_rgba(*BADGE[s_], .92 * a); ctx.rectangle(0, y0 + 70, W, 130); ctx.fill()
            text(ctx, f"{c['name']} {s_}!", 540, y0 + 158, 76, (1, 1, 1, a), True, 2)
    # header
    ctx.set_source_rgba(BG[0], BG[1], BG[2], .94); ctx.rectangle(0, 0, W, 340); ctx.fill()
    text(ctx, "WHICH ONE HOLDS?", 540, 120, 92, (1, 1, 1, 1), True, 1)
    text(ctx, "ALL 2 TONS · SAME SIDE AREA · SAME WIND", 540, 185, 36, (1, .76, .2, 1), True, 2)
    wc = (1, 1, 1, 1) if vk < 180 else ((1, .7, .2, 1) if vk < 220 else (1, .3, .25, 1))
    text(ctx, f"WIND {vk:.0f} km/h", 540, 290, 84, wc, True, 3)
    if SIM - 2.0 <= tv < SIM:
        if True:
            a = min(1, (tv - SIM + 2.0) / .3)
            ctx.set_source_rgba(.93, .68, .2, .95 * a); ctx.rectangle(60, 1790, 960, 120); ctx.fill()
            text(ctx, NEXT, 540, 1842, 38, (.08, .08, .1, a), True, 1)
            text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1888, 32, (.08, .08, .1, a), True, 3)
    if tv >= SIM:
        end_card(ctx, min(1, (tv - SIM) / .25), EP, RES, NEXT.lower())
    vid.push()
vid.close()
OFF = float(os.environ.get("OFF", "0"))
if OFF > 0:                                     # clip opens later in the SAME run (sim unchanged)
    FULL = OUT[:-4] + "_full.mp4"; mux(VID, WAV, FULL, DUR)
    import subprocess
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(OFF), "-i", FULL, "-af", "loudnorm=I=-14:TP=-2:LRA=9,aresample=44100",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", OUT], check=True)
    DUR -= OFF
else:
    mux(VID, WAV, OUT, DUR)
print("done", OUT, round(DUR, 2), RES)
