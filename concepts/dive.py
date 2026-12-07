"""THE DIVE (2026-12-07, from Kolya's reference: the follow IS the content).
Every real IG follower takes our submarine 1 metre deeper. N = real followers_count at render time (env N) — honest.
Own 2D vector graphics (pycairo), own synth sound; voice lines via concepts/voice_mix.py (ElevenLabs premade voice).
usage: N=63 EP=111 python3 -B dive.py OUT_silent.mp4   (writes OUT_silent.mp4 + OUT_silent.lines.json for voice_mix)"""
import os, sys, math, json, subprocess, random
import numpy as np, cairo

W, H, FPS, T = 1080, 1920, 30, 30.0
N = int(os.environ.get("N", "63"))
EP = os.environ.get("EP", "")
OUT = os.path.abspath(sys.argv[1])
LANG = os.environ.get("LANG_UI", "en")            # "uk" = Ukrainian version (2026-12-07, Kolya: test on a fresh 0-follower account)
HANDLE = os.environ.get("HANDLE", "@CRUSH.MULTIPLY" if LANG == "en" else "")
FONT = "Poppins" if LANG == "en" else "Fira Sans"   # Poppins has no Cyrillic
S = 55.0                     # px per metre in the dive scene
SUBY = 800.0                 # screen y of the submarine

# ---- true facts (public sources: NOAA Ocean Explorer, PADI, Guinness) ----
FACTS = [(10, "PRESSURE HAS ALREADY DOUBLED", "2 atmospheres pushing on the hull"),
         (20, "RED LIGHT IS GONE", "water swallows it — everything turns blue"),
         (40, "RECREATIONAL DIVERS STOP HERE", "the usual scuba depth limit"),
         (100, "TWICE THE SCUBA LIMIT", "only technical divers come this deep"),
         (150, "THE LAST BLUE GLOW", "sunlight is almost spent")]
LOCKS = [(200, "THE SUNLIGHT ZONE ENDS", "the twilight zone begins"),
         (332, "DEEPEST SCUBA DIVE EVER", "one human, 332 m"),
         (1000, "TOTAL DARKNESS", "no sunlight at all below here"),
         (3800, "THE TITANIC", "the wreck lies about 3,800 m down"),
         (10935, "THE BOTTOM OF THE OCEAN", "Challenger Deep, ~10,935 m")]
if LANG == "uk":
    FACTS = [(10, "ТИСК УЖЕ ПОДВОЇВСЯ", "2 атмосфери тиснуть на корпус"),
             (20, "ЧЕРВОНЕ СВІТЛО ЗНИКЛО", "вода його поглинає — все стає синім"),
             (40, "ТУТ ЗУПИНЯЮТЬСЯ ДАЙВЕРИ", "звична межа для аквалангістів"),
             (100, "ВДВІЧІ ГЛИБШЕ ЗА МЕЖУ", "сюди пірнають лише технічні дайвери"),
             (150, "ОСТАННЄ СИНЄ СВІТІННЯ", "сонячне світло майже згасло")]
    LOCKS = [(200, "КІНЕЦЬ СОНЯЧНОЇ ЗОНИ", "починається зона сутінків"),
             (332, "РЕКОРД ПІРНАННЯ З АКВАЛАНГОМ", "одна людина, 332 м"),
             (1000, "ПОВНА ТЕМРЯВА", "сонячне світло сюди не доходить"),
             (3800, "ТИТАНІК", "уламки лежать на глибині ~3 800 м"),
             (10935, "ДНО ОКЕАНУ", "Безодня Челленджера, ~10 935 м")]
TX = {"en": dict(followers="FOLLOWERS", depth="DEPTH", m="m", locked="STILL LOCKED", every="every follow = 1 metre deeper",
                 surface="0 m · SURFACE", scale="not to scale", here="WE ARE HERE", now="RIGHT NOW", yours="YOUR FOLLOW = +1 m",
                 btn="FOLLOW", nextl="NEXT LOCK", log="DIVE LOG · EP", t1="EVERY FOLLOWER", t2="= 1 METRE DEEPER", fl="followers",
                 first=("FIRST METRE", "your follow starts the dive"), goal="THIS SUB'S GOAL", bottom="THE OCEAN FLOOR", far="AND WHERE IT IS NOW...", wait=("THE SUB IS STILL ON THE SURFACE", "first follower = first metre")),
      "uk": dict(followers="ПІДПИСНИКІВ", depth="ГЛИБИНА", m="м", locked="ЩЕ ЗАКРИТО", every="кожна підписка = 1 метр глибше",
                 surface="0 м · ПОВЕРХНЯ", scale="не в масштабі", here="МИ ТУТ", now="ПРЯМО ЗАРАЗ", yours="ТВОЯ ПІДПИСКА = +1 м",
                 btn="ПІДПИШИСЬ", nextl="НАСТУПНИЙ ЗАМОК", log="ЖУРНАЛ ЗАНУРЕННЯ · №", t1="КОЖЕН ПІДПИСНИК", t2="= 1 МЕТР ГЛИБШЕ", fl="підписників",
                 first=("ПЕРШИЙ МЕТР", "твоя підписка — і ми пірнаємо"), goal="ЦІЛЬ ЦЬОГО ЧОВНА", bottom="ДНО ОКЕАНУ", far="А ДЕ ВІН ЗАРАЗ...", wait=("ЧОВЕН ЩЕ НА ПОВЕРХНІ", "перший підписник = перший метр"))}[LANG]
facts = [f for f in FACTS if f[0] < N][-3:]
locks = [l for l in LOCKS if l[0] > N]
if N == 0:                                   # fresh account: nothing reached yet -> the first depths become locks too (honest)
    locks = [(1,) + TX["first"]] + [f for f in FACTS if f[0] in (10, 20, 40)] + locks

def sm(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def lerp(a, b, u): return a + (b - a) * u
def mix(c1, c2, u): return tuple(lerp(a, b, u) for a, b in zip(c1, c2))
def hexc(h): return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))

# ---- timeline: dive keyframes with holds at each fact ----
T_DIVE0, T_HERE = (2.8, 15.2) if N else (4.2, 5.0)
INTRO = 0.0 if N else 1.9     # N=0 hook: open at the goal (the abyss, 10,935 m), whip up to the surface where we really are
keys = [(T_DIVE0, 0.0)]
span = (T_HERE - 0.6 - T_DIVE0) / (len(facts) + 1)
for i, (d, _, _) in enumerate(facts):
    t1 = T_DIVE0 + span * (i + 1); keys += [(t1 - .55, d), (t1 + .35, d)]
keys.append((T_HERE - 0.4, float(N)))
FACT_T = [T_DIVE0 + span * (i + 1) - .55 for i in range(len(facts))]
def depth(t):
    if t <= keys[0][0]: return 0.0
    for (ta, da), (tb, db) in zip(keys, keys[1:]):
        if t <= tb: return lerp(da, db, sm((t - ta) / (tb - ta)))
    return float(N)
T_OV0, T_OV1 = (15.8, 23.4) if N else (6.6, 22.6)    # overview of the locked depths
LOCK_T = [T_OV0 + 1.3 + i * (1.15 if N else 1.45) for i in range(len(locks))]

# ---- water colour by depth ----
WSTOPS = [(0, hexc("#5fd0db")), (12, hexc("#27a3c4")), (35, hexc("#14709f")), (80, hexc("#0c4777")),
          (200, hexc("#082a4f")), (1000, hexc("#030c1c")), (12000, hexc("#01040a"))]
def wcol(d):
    d = max(0, d)
    for (a, ca), (b, cb) in zip(WSTOPS, WSTOPS[1:]):
        if d <= b: return mix(ca, cb, (d - a) / (b - a))
    return WSTOPS[-1][1]

def font(ctx, size, bold=True):
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
def text(ctx, s, x, y, size, col, bold=True, align="c", a=1.0, track=0):
    font(ctx, size, bold)
    if track:
        ws = [ctx.text_extents(ch).x_advance + track for ch in s]; tw = sum(ws) - track
    else:
        tw = ctx.text_extents(s).x_advance
    x0 = x - tw / 2 if align == "c" else (x - tw if align == "r" else x)
    ctx.set_source_rgba(*col[:3], a)
    if track:
        for ch, w_ in zip(s, ws): ctx.move_to(x0, y); ctx.show_text(ch); x0 += w_
    else:
        ctx.move_to(x0, y); ctx.show_text(s)
    return tw
def rrect(ctx, x, y, w, h, r):
    ctx.new_sub_path(); ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); ctx.close_path()
def shadow_card(ctx, x, y, w, h, r, fill, a=1.0, sh=.25):
    for k in range(6):
        rrect(ctx, x - k * 1.5, y + 10 - k * .5, w + k * 3, h + k * 2, r + k); ctx.set_source_rgba(0, 0, 0, sh * a / 6); ctx.fill()
    rrect(ctx, x, y, w, h, r); ctx.set_source_rgba(*fill[:3], a); ctx.fill()

def person(ctx, x, y, s, col, a=1.0):
    ctx.set_source_rgba(*col, a); ctx.arc(x, y - s * .55, s * .32, 0, 2 * math.pi); ctx.fill()
    ctx.move_to(x - s * .52, y + s * .5); ctx.curve_to(x - s * .52, y - s * .15, x + s * .52, y - s * .15, x + s * .52, y + s * .5); ctx.close_path(); ctx.fill()
def lock(ctx, x, y, s, col, a=1.0):
    ctx.set_source_rgba(*col, a); ctx.set_line_width(s * .16)
    ctx.arc(x, y - s * .2, s * .3, math.pi, 0); ctx.stroke()
    rrect(ctx, x - s * .45, y - s * .2, s * .9, s * .7, s * .12); ctx.fill()

R = random.Random(7)
SNOW = [(R.uniform(0, W), R.uniform(-5, 260), R.uniform(1.5, 4.5), R.uniform(.35, 1.0)) for _ in range(900)]   # x, depth m, radius, parallax
FISH = [(R.uniform(-1, 1), R.uniform(-1, 1), R.uniform(.7, 1.2)) for _ in range(26)]
BUB = [(R.uniform(0, 1), R.uniform(0, 1), R.uniform(3, 9)) for _ in range(60)]

def sub(ctx, x, y, t, dep, a=1.0, scale=1.0, lamp=None):
    ctx.save(); ctx.translate(x, y); ctx.scale(scale, scale)
    ctx.rotate(.03 * math.sin(t * 1.3))
    lamp = sm((dep - 18) / 25) if lamp is None else lamp
    if lamp > 0:                                               # headlight cone (drawn first, behind the hull)
        g = cairo.LinearGradient(150, 0, 700, 0); g.add_color_stop_rgba(0, 1, .97, .8, .55 * lamp * a); g.add_color_stop_rgba(1, 1, .97, .8, 0)
        ctx.move_to(150, -12); ctx.line_to(760, -190); ctx.line_to(760, 230); ctx.line_to(150, 18); ctx.close_path(); ctx.set_source(g); ctx.fill()
    for k in range(5):                                         # soft shadow under the hull
        ctx.save(); ctx.scale(1, .32); ctx.arc(0, 330 + k * 4, 170 - k * 8, 0, 2 * math.pi); ctx.restore(); ctx.set_source_rgba(0, 0, 0, .03 * a); ctx.fill()
    Y1, Y2 = hexc("#ffc93c"), hexc("#f0a020")
    ctx.save(); ctx.scale(1, .52)                              # hull (capsule)
    g = cairo.LinearGradient(0, -170, 0, 170); g.add_color_stop_rgba(0, *Y1, a); g.add_color_stop_rgba(.62, *Y1, a); g.add_color_stop_rgba(.63, *Y2, a); g.add_color_stop_rgba(1, *Y2, a)
    ctx.arc(0, 0, 170, 0, 2 * math.pi); ctx.restore(); ctx.set_source(g); ctx.fill()
    rrect(ctx, -70, -150, 120, 80, 22); ctx.set_source_rgba(*Y1, a); ctx.fill()                     # tower
    rrect(ctx, -70, -150, 120, 18, 9); ctx.set_source_rgba(1, 1, 1, .25 * a); ctx.fill()
    ctx.set_source_rgba(*hexc("#4a4f5c"), a); ctx.set_line_width(10); ctx.move_to(-20, -150); ctx.line_to(-20, -200); ctx.line_to(20, -200); ctx.stroke()  # periscope
    for px in (-60, 30):                                       # portholes
        ctx.arc(px, -6, 34, 0, 2 * math.pi); ctx.set_source_rgba(*hexc("#e2e6ee"), a); ctx.fill()
        ctx.arc(px, -6, 25, 0, 2 * math.pi); ctx.set_source_rgba(*mix(hexc("#1b4d78"), (1, .95, .7), lamp * .8), a); ctx.fill()
        ctx.arc(px - 8, -14, 8, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, .55 * a); ctx.fill()
    ctx.arc(150, 2, 20, 0, 2 * math.pi); ctx.set_source_rgba(*mix(hexc("#c9ced8"), (1, .98, .85), lamp), a); ctx.fill()   # lamp
    ctx.set_source_rgba(*hexc("#4a4f5c"), a); rrect(ctx, -210, -16, 46, 32, 10); ctx.fill()                   # propeller hub
    ph = t * 14
    for k in range(3):
        aa = ph + k * 2 * math.pi / 3; ctx.save(); ctx.translate(-222, 0); ctx.scale(.35, 1); ctx.rotate(aa)
        ctx.move_to(0, 0); ctx.curve_to(18, -10, 50, -10, 58, 0); ctx.curve_to(50, 10, 18, 10, 0, 0); ctx.restore()
        ctx.set_source_rgba(*hexc("#6b7180"), a); ctx.fill()
    ctx.restore()

def sky_and_surface(ctx, t, top):
    """top = screen y of the sea surface (sky above)."""
    if top <= -40: return
    g = cairo.LinearGradient(0, top - 900, 0, top); g.add_color_stop_rgb(0, *hexc("#ffb58a")); g.add_color_stop_rgb(1, *hexc("#ffe2b8"))
    ctx.rectangle(0, 0, W, max(0, top + 40)); ctx.set_source(g); ctx.fill()
    ctx.arc(760, top - 330, 110, 0, 2 * math.pi); ctx.set_source_rgba(*hexc("#fff3d6"), 1); ctx.fill()
    for cx, cy, s, sp in ((180, -620, 1.0, 9), (860, -760, .8, 6), (520, -520, .6, 12)):
        x = (cx + t * sp) % (W + 400) - 200
        ctx.set_source_rgba(1, 1, 1, .92)
        for dx, dy, r in ((0, 0, 46), (52, -18, 58), (110, 0, 44), (55, 12, 50)):
            ctx.arc(x + dx * s, top + cy + dy * s, r * s, 0, 2 * math.pi); ctx.fill()

def waves(ctx, t, top, front):
    cols = [hexc("#8fe3ea"), hexc("#5fd0db"), hexc("#46bccd")]
    layers = (0, 1) if not front else (2,)
    for i in layers:
        amp, k, sp, off = 14 - i * 3, .011 + i * .004, 1.2 + i * .5, i * 14
        band = 70 if front else 110
        ctx.move_to(0, top + off + band)
        for x in range(0, W + 21, 20): ctx.line_to(x, top + off + amp * math.sin(x * k + t * sp + i))
        ctx.line_to(W, top + off + band); ctx.close_path()
        g = cairo.LinearGradient(0, top + off - amp, 0, top + off + band)
        g.add_color_stop_rgba(0, *cols[i], .95 if front else 1); g.add_color_stop_rgba(1, *cols[i], 0)
        ctx.set_source(g); ctx.fill()

def water(ctx, t, d, top):
    y0 = max(0, top)
    g = cairo.LinearGradient(0, 0, 0, H)
    for k in range(9):
        yy = k * H / 8; g.add_color_stop_rgb(k / 8, *wcol(d + (yy - SUBY) / S))
    ctx.rectangle(0, y0, W, H - y0); ctx.set_source(g); ctx.fill()
    ray = (1 - sm((d - 20) / 140)) * .9                         # sun rays from the surface
    if ray > 0:
        for i in range(7):
            x = 90 + i * 160 + 40 * math.sin(t * .4 + i * 1.7); w = 60 + 30 * math.sin(i * 2.1)
            gr = cairo.LinearGradient(0, y0, 0, y0 + 1500); gr.add_color_stop_rgba(0, 1, 1, .92, .16 * ray); gr.add_color_stop_rgba(1, 1, 1, .92, 0)
            ctx.move_to(x, y0); ctx.line_to(x + w, y0); ctx.line_to(x + w * 2.6 - 160, y0 + 1500); ctx.line_to(x - 220, y0 + 1500); ctx.close_path()
            ctx.set_source(gr); ctx.fill()

def snow(ctx, t, d, a=1.0):
    for x, dm, r, p in SNOW:
        y = SUBY + (dm - d * p) * S * 1.0 - t * 6 * p
        y = (y % (H + 200)) - 100 if d > 1 else y
        if not (-10 < y < H + 10): continue
        if dm < 0 and d < 1: continue
        ctx.arc(x + 8 * math.sin(t * .5 + dm), y, r * p, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, .18 * p * a); ctx.fill()

def fish_school(ctx, t, cx, cy, n, col, s=1.0, a=1.0):
    for i, (fx, fy, fs) in enumerate(FISH[:n]):
        x = cx + fx * 190 + 30 * math.sin(t * .9 + i); y = cy + fy * 90 + 12 * math.sin(t * 1.4 + i * .7)
        ctx.save(); ctx.translate(x, y); ctx.scale(-s * fs, s * fs)
        ctx.move_to(-22, 0); ctx.curve_to(-10, -11, 12, -11, 22, 0); ctx.curve_to(12, 11, -10, 11, -22, 0); ctx.close_path()
        wag = 4 * math.sin(t * 9 + i)
        ctx.move_to(20, 0); ctx.line_to(36, -10 + wag); ctx.line_to(36, 10 + wag); ctx.close_path()
        ctx.restore(); ctx.set_source_rgba(*col, a); ctx.fill()

def turtle(ctx, t, x, y, a=1.0):
    ctx.save(); ctx.translate(x, y); ctx.rotate(-.1 + .05 * math.sin(t))
    c = hexc("#0f5b6e"); ctx.set_source_rgba(*c, a)
    fl = .4 * math.sin(t * 2)
    for sx, sy, rot in ((-40, -40, -.6 - fl), (60, -40, .6 + fl), (-40, 40, -2.4 + fl), (60, 40, 2.4 - fl)):
        ctx.save(); ctx.translate(sx, sy); ctx.rotate(rot); ctx.scale(1, .35); ctx.arc(0, -50, 50, 0, 2 * math.pi); ctx.restore(); ctx.fill()
    ctx.save(); ctx.scale(1.25, .85); ctx.arc(10, 0, 70, 0, 2 * math.pi); ctx.restore(); ctx.fill()
    ctx.arc(120, 0, 26, 0, 2 * math.pi); ctx.fill()
    ctx.set_source_rgba(*hexc("#1b7488"), a)
    for hx, hy in ((-10, -20), (30, -20), (-10, 22), (30, 22), (10, 0)):
        ctx.arc(hx, hy, 15, 0, 2 * math.pi); ctx.fill()
    ctx.restore()

def jelly(ctx, t, x, y, s, a=1.0):
    ctx.save(); ctx.translate(x, y + 10 * math.sin(t * 1.2)); ctx.scale(s, s)
    p = .1 * math.sin(t * 2.4)
    ctx.set_source_rgba(1, .72, .9, .55 * a)
    for i in range(5):
        ctx.move_to(-30 + i * 15, 10)
        for k in range(1, 8): ctx.line_to(-30 + i * 15 + 6 * math.sin(t * 2 + k + i), 10 + k * 18)
        ctx.set_line_width(3); ctx.stroke()
    ctx.save(); ctx.scale(1 + p, 1 - p); ctx.arc(0, 10, 48, math.pi, 0); ctx.close_path(); ctx.restore()
    g = cairo.RadialGradient(0, -10, 5, 0, 0, 60); g.add_color_stop_rgba(0, 1, .9, .97, .95 * a); g.add_color_stop_rgba(1, 1, .55, .85, .6 * a)
    ctx.set_source(g); ctx.fill(); ctx.restore()

def bubbles(ctx, t, x0, y0, dep, a=1.0):
    if dep < .5: return
    for bx, by, r in BUB:
        age = (t * .45 + by) % 1.0
        x = x0 - 30 + 50 * math.sin(age * 9 + bx * 6) + bx * 40; y = y0 - age * 900
        ctx.arc(x, y, r * (.6 + age), 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, .45 * (1 - age) * a); ctx.set_line_width(2); ctx.stroke()

def ruler(ctx, d, a=1.0):
    x = W - 64
    for m in range(int(d) - 20, int(d) + 25):
        if m < 0: continue
        y = SUBY + (m - d) * S
        if not (230 < y < H - 120): continue
        big = m % 10 == 0; mid = m % 5 == 0
        ctx.set_source_rgba(1, 1, 1, (.8 if big else .45) * a); ctx.set_line_width(4 if big else 2)
        ctx.move_to(W - 20, y); ctx.line_to(W - 20 - (46 if big else 28 if mid else 16), y); ctx.stroke()
        if big: text(ctx, f"{m}", W - 78, y + 12, 34, (1, 1, 1), True, "r", .85 * a)

def hud(ctx, t, d, a=1.0):
    font(ctx, 46); nw = ctx.text_extents(f"{N}").x_advance
    font(ctx, 22); lw = sum(ctx.text_extents(ch).x_advance + 1 for ch in TX["followers"])
    shadow_card(ctx, 60, 70, 140 + nw + lw, 92, 46, (1, 1, 1), .95 * a, .2)
    person(ctx, 118, 122, 44, hexc("#14709f"), a)
    text(ctx, f"{N}", 160, 135, 46, hexc("#14313f"), True, "l", a)
    text(ctx, TX["followers"], 176 + nw, 132, 22, hexc("#6b7b88"), True, "l", a, 1)
    shadow_card(ctx, W - 420, 70, 360, 92, 46, hexc("#ff5a4f"), .97 * a, .2)
    text(ctx, TX["depth"], W - 380, 128, 24, (1, 1, 1), True, "l", .9 * a, 2)
    text(ctx, f"{d:0.0f} {TX['m']}", W - 92, 136, 48, (1, 1, 1), True, "r", a)

def fact_card(ctx, t, t0, dm, l1, l2):
    u = t - t0
    if u < 0 or u > 2.6: return
    a = sm(u / .3) * (1 - sm((u - 2.2) / .4)); dy = (1 - sm(u / .35)) * 60
    y = 1330 + dy
    shadow_card(ctx, 70, y, W - 140, 250, 34, (1, 1, 1), .96 * a)
    rrect(ctx, 110, y + 40, 190, 76, 38); ctx.set_source_rgba(*hexc("#ff5a4f"), a); ctx.fill()
    text(ctx, f"{dm} {TX['m']}", 205, y + 93, 44, (1, 1, 1), True, "c", a)
    text(ctx, l1, W / 2, y + 170, 46 if len(l1) < 24 else 40, hexc("#14313f"), True, "c", a)
    text(ctx, l2, W / 2, y + 220, 32, hexc("#5a6b78"), False, "c", a)

def dive_scene(ctx, t, d, here=0.0):
    top = SUBY + (0 - d) * S + 40          # sea surface screen y
    sky_and_surface(ctx, t, top)
    water(ctx, t, d, top)
    if top > -60: waves(ctx, t, top, False)
    snow(ctx, t, d)
    for dm, fn in ((12, lambda y: fish_school(ctx, t, 300 + 60 * math.sin(t * .3), y, 22, hexc("#0e5f7a"), 1.0)),
                   (27, lambda y: turtle(ctx, t, 760 - t * 8, y, 1.0)),
                   (52, lambda y: jelly(ctx, t, 260, y, 1.3)), (58, lambda y: jelly(ctx, t + 1, 840, y, .9))):
        y = SUBY + (dm - d) * S
        if -300 < y < H + 300: fn(y)
    bob = 10 * math.sin(t * 1.6) if d < .5 else 6 * math.sin(t * 1.1)
    bubbles(ctx, t, 300, SUBY + 10, d)
    sub(ctx, W / 2 - 20, SUBY + bob, t, d)
    if top > -60: waves(ctx, t, top, True)
    ruler(ctx, d)
    # vignette
    g = cairo.RadialGradient(W / 2, H / 2, 500, W / 2, H / 2, 1250); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, .45 * sm(d / 20))
    ctx.rectangle(0, 0, W, H); ctx.set_source(g); ctx.fill()

def gy(dm):                                    # rank-spaced gauge (not to scale, labelled on screen)
    pts = sorted(set([0, N] + [l[0] for l in locks]))
    if dm in pts: return 420 + pts.index(dm) * (1260 / (len(pts) - 1))
    return 420 + (len(pts) - 1) * (1260 / (len(pts) - 1))

def overview(ctx, t):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *hexc("#1b86b4")); g.add_color_stop_rgb(.35, *hexc("#0b3d6b")); g.add_color_stop_rgb(.7, *hexc("#04142b")); g.add_color_stop_rgb(1, *hexc("#01040a"))
    ctx.rectangle(0, 0, W, H); ctx.set_source(g); ctx.fill()
    snow(ctx, t, 300 + t * 3, .8)
    text(ctx, TX["locked"], W / 2, 230, 74, (1, 1, 1), True, "c", 1, 3)
    text(ctx, TX["every"], W / 2, 292, 36, hexc("#9fd6ea"), False, "c")
    X = 170
    ctx.set_line_width(8); ctx.set_source_rgba(1, 1, 1, .9); ctx.move_to(X, gy(0)); ctx.line_to(X, gy(N)); ctx.stroke()
    ctx.set_dash([4, 14]); ctx.set_line_width(6); ctx.set_source_rgba(1, 1, 1, .35); ctx.move_to(X, gy(N)); ctx.line_to(X, gy(locks[-1][0]) if locks else gy(N)); ctx.stroke(); ctx.set_dash([])
    if N: text(ctx, TX["surface"], X + 40, gy(0) + 12, 32, (1, 1, 1), True, "l", .8)
    text(ctx, TX["scale"], W - 60, H - 120, 26, hexc("#6f8aa0"), False, "r", .8)
    ctx.arc(X, gy(N), 22, 0, 2 * math.pi); ctx.set_source_rgba(*hexc("#ffc93c"), 1); ctx.fill()
    sub(ctx, X + 190, gy(N) - 8, t, 0, 1.0, .42, lamp=0)
    shadow_card(ctx, X + 330, gy(N) - 46, 470, 86, 43, hexc("#ffc93c"), 1, .25)
    text(ctx, f"{TX['here']} · {N} {TX['m']}", X + 565, gy(N) + 13, 36, hexc("#3b2a00"), True, "c")
    for i, (dm, l1, l2) in enumerate(locks):
        u = t - LOCK_T[i]
        if u < 0: continue
        a = sm(u / .35); dx = (1 - sm(u / .4)) * 60; y = gy(dm)
        ctx.arc(X, y, 30, 0, 2 * math.pi); ctx.set_source_rgba(*hexc("#ff5a4f"), a); ctx.fill()
        lock(ctx, X, y + 6, 30, (1, 1, 1), a)
        text(ctx, f"{dm:,} {TX['m']}".replace(",", " " if LANG == "uk" else ","), X + 60 + dx, y - 4, 44, (1, 1, 1), True, "l", a)
        text(ctx, l1, X + 60 + dx, y + 40, 34, hexc("#ffd37a"), True, "l", a, 1)
        if u > .2: text(ctx, l2, X + 60 + dx, y + 80, 28, hexc("#a9c3d6"), False, "l", a * sm((u - .2) / .3))

def endcard(ctx, t, u):
    dive_scene(ctx, t, float(N))
    ctx.rectangle(0, 0, W, H); ctx.set_source_rgba(*hexc("#04142b"), .55 * sm(u / .5)); ctx.fill()
    a1 = sm(u / .4)
    text(ctx, TX["now"], W / 2, 330, 44, hexc("#9fd6ea"), True, "c", a1, 6)
    text(ctx, f"{N} {TX['m']}", W / 2, 470, 150, (1, 1, 1), True, "c", a1)
    a2 = sm((u - 1.2) / .4)
    text(ctx, TX["yours"], W / 2, 1210, 62, (1, 1, 1), True, "c", a2)
    p = 1 + .05 * math.sin(max(0, u - 1.6) * 6) * sm((u - 1.6) / .3)
    ctx.save(); ctx.translate(W / 2, 1340); ctx.scale(p, p)
    bw = 230 if LANG == "en" else 290
    shadow_card(ctx, -bw, -62, 2 * bw, 124, 62, hexc("#ff5a4f"), a2, .35)
    person(ctx, -bw + 100, 2, 46, (1, 1, 1), a2)
    text(ctx, TX["btn"], 30 if LANG == "en" else 45, 20, 54 if LANG == "en" else 50, (1, 1, 1), True, "c", a2, 3 if LANG == "en" else 2)
    ctx.restore()
    a3 = sm((u - 2.4) / .4)
    if locks:
        dm, l1, _ = locks[0]
        text(ctx, f"{TX['nextl']}: {dm} {TX['m']} · {l1}", W / 2, 1530, 38, hexc("#ffd37a"), True, "c", a3, 1)
    if HANDLE: text(ctx, HANDLE, W / 2, 1610, 40, (1, 1, 1), True, "c", a3, 4)
    if EP: text(ctx, f"{TX['log']} {EP}" if LANG == "uk" else f"{TX['log']} {EP}", W / 2, 1690, 26, hexc("#9fd6ea"), False, "c", a3, 3)

def abyss(ctx, t):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *hexc("#06203d")); g.add_color_stop_rgb(.6, *hexc("#020a17")); g.add_color_stop_rgb(1, *hexc("#000205"))
    ctx.rectangle(0, 0, W, H); ctx.set_source(g); ctx.fill()
    snow(ctx, t, 8000 + t * 4, 1.0)
    ctx.move_to(0, H)                                          # seabed silhouette
    for x in range(0, W + 41, 40): ctx.line_to(x, 1560 + 60 * math.sin(x * .011) + 30 * math.sin(x * .037 + 1))
    ctx.line_to(W, H); ctx.close_path(); ctx.set_source_rgb(*hexc("#0b1b2c")); ctx.fill()
    gl = cairo.RadialGradient(W / 2, 1180, 20, W / 2, 1180, 380); gl.add_color_stop_rgba(0, 1, .35, .3, .35); gl.add_color_stop_rgba(1, 1, .35, .3, 0)
    ctx.rectangle(0, 700, W, 900); ctx.set_source(gl); ctx.fill()
    p = 1 + .04 * math.sin(t * 7)
    ctx.arc(W / 2, 1180, 110 * p, 0, 2 * math.pi); ctx.set_source_rgb(*hexc("#ff5a4f")); ctx.fill()
    lock(ctx, W / 2, 1200, 110, (1, 1, 1))
    text(ctx, TX["goal"], W / 2, 400, 46, hexc("#9fd6ea"), True, "c", 1, 6)
    text(ctx, "10 935 м" if LANG == "uk" else "10,935 m", W / 2, 600, 170, hexc("#ffc93c"), True, "c")
    text(ctx, TX["bottom"], W / 2, 720, 72, (1, 1, 1), True, "c", 1, 3)
    text(ctx, TX["far"], W / 2, 1420, 52, (1, 1, 1), True, "c", 1, 2)

def frame(t):
    sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); ctx = cairo.Context(sf)
    if t < INTRO:
        u = sm((t - (INTRO - .55)) / .55)
        if u > 0:
            ctx.save(); ctx.translate(0, -H * (1 - u)); dive_scene(ctx, t, 0.0); ctx.restore()
        ctx.save(); ctx.translate(0, H * u); abyss(ctx, t); ctx.restore()
    elif t < T_OV0:
        d = depth(t); dive_scene(ctx, t, d)
        hud(ctx, t, d)
        if t < T_DIVE0 + .3:                                    # title over the sky
            a = (1 - sm((t - T_DIVE0 + .2) / .5)) * (sm((t - INTRO) / .25) if INTRO else 1)
            text(ctx, TX["t1"], W / 2, 360, 84, hexc("#3b1f12"), True, "c", a, 2)
            text(ctx, TX["t2"], W / 2, 470, 84, hexc("#ff5a4f"), True, "c", a, 2)
        for i, (dm, l1, l2) in enumerate(facts): fact_card(ctx, t, FACT_T[i], dm, l1, l2)
        if t > T_HERE - .5:                                     # arrival badge
            u = t - (T_HERE - .5); a = sm(u / .3)
            shadow_card(ctx, W / 2 - 300, 1360, 600, 150, 40, hexc("#ffc93c"), a, .3)
            text(ctx, TX["here"], W / 2, 1418, 38, hexc("#3b2a00"), True, "c", a, 4)
            text(ctx, f"{N} {TX['m']} · {N} {TX['fl']}", W / 2, 1478, 46, hexc("#3b2a00"), True, "c", a)
        if t > T_OV0 - .5:
            ctx.rectangle(0, 0, W, H); ctx.set_source_rgba(0, 0, 0, sm((t - T_OV0 + .5) / .5)); ctx.fill()
    elif t < T_OV1:
        overview(ctx, t)
        if t < T_OV0 + .4: ctx.rectangle(0, 0, W, H); ctx.set_source_rgba(0, 0, 0, 1 - sm((t - T_OV0) / .4)); ctx.fill()
    else:
        endcard(ctx, t, t - T_OV1)
    buf = np.frombuffer(sf.get_data(), np.uint8).reshape(H, W, 4)
    return buf[:, :, [2, 1, 0]].copy()

def audio(path):
    sr = 44100; n = int(T * sr); tt = np.arange(n) / sr; rr = np.random.default_rng(3); out = np.zeros((n, 2))
    def at(t0): return int(t0 * sr)
    brown = np.cumsum(rr.normal(0, 1, n)); brown -= np.convolve(brown, np.ones(4000) / 4000, "same"); brown /= np.abs(brown).max()
    dep = np.array([depth(x) if x < T_OV0 else (300 if x < T_OV1 else N) for x in tt[::441]]); dep = np.repeat(dep, 441)[:n]
    under = np.clip((tt - T_DIVE0) / .8, 0, 1)
    out[:, 0] += .35 * brown * (.4 + .6 * under); out[:, 1] += .35 * np.roll(brown, 300) * (.4 + .6 * under)
    surf = np.convolve(rr.normal(0, 1, n), np.ones(6) / 6, "same") * (1 - under) * (.5 + .5 * np.sin(tt * 1.6) ** 2) * .12
    out += surf[:, None]
    chords = [(110, 164.8, 220, 261.6), (87.3, 130.8, 174.6, 220), (98, 146.8, 196, 246.9), (82.4, 123.5, 164.8, 207.7)]
    for i in range(int(T / 4) + 1):
        t0 = i * 4.0; seg = (tt >= t0) & (tt < t0 + 5.0); x = tt[seg] - t0
        env = np.minimum(1, x / 1.2) * np.clip((5.0 - x) / 1.5, 0, 1)
        s = sum(np.sin(2 * np.pi * f * x + j) * (.5 if j else 1) for j, f in enumerate(chords[i % 4]))
        lp = np.convolve(s, np.ones(8) / 8, "same") * env * .06
        out[seg, 0] += lp; out[seg, 1] += np.roll(lp, 200)
    if INTRO:
        L = int(1.8 * sr); x = np.arange(L) / sr                 # deep boom on frame 0
        boom = np.sin(2 * np.pi * np.cumsum(38 + 40 * np.exp(-x * 6)) / sr) * np.exp(-x * 1.6) * .9
        out[:L, 0] += boom; out[:L, 1] += boom
        a0 = at(INTRO - .6); L = int(.75 * sr); x = np.arange(L) / sr  # whoosh up
        nz = np.convolve(rr.normal(0, 1, L), np.ones(3) / 3, "same") * np.sin(np.pi * x / x[-1]) ** 2 * .35
        out[a0:a0 + L, 0] += nz; out[a0:a0 + L, 1] += np.roll(nz, 120)
        a0 = at(INTRO); L = int(.5 * sr); x = np.arange(L) / sr      # splash at the surface
        sp = np.convolve(rr.normal(0, 1, L), np.ones(2) / 2, "same") * np.exp(-x * 9) * .3
        out[a0:a0 + L, 0] += sp; out[a0:a0 + L, 1] += sp
    def ping(t0, f=1320, vol=.3):
        for k, (dt, g) in enumerate(((0, 1), (.38, .35), (.76, .12))):
            a0 = at(t0 + dt); L = int(1.6 * sr); x = np.arange(L) / sr
            s = np.sin(2 * np.pi * f * x) * np.exp(-x * 4.5) * vol * g
            b = min(n, a0 + L); out[a0:b, k % 2] += s[:b - a0]; out[a0:b, (k + 1) % 2] += .6 * s[:b - a0]
    for ft in FACT_T: ping(ft + .05)
    ping(T_HERE - .45, 990, .35)
    for lt in LOCK_T: ping(lt, 660, .25)
    for k in range(140):                                        # bubbles during the dive
        t0 = rr.uniform(T_DIVE0, T_OV0 - .4); a0 = at(t0); L = int(.06 * sr); x = np.arange(L) / sr
        f = rr.uniform(500, 1400) * (1 + 6 * x)
        s = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-x * 60) * .07; c = k % 2
        out[a0:a0 + L, c] += s[:max(0, min(L, n - a0))]
    a0 = at(T_OV1 + 1.6); L = int(1.5 * sr); x = np.arange(L) / sr     # follow 'ding'
    for f, g in ((880, 1), (1318.5, .6), (1760, .3)):
        s = np.sin(2 * np.pi * f * x) * np.exp(-x * 3) * .22 * g; out[a0:a0 + L, 0] += s; out[a0:a0 + L, 1] += s
    fade = np.clip((T - tt) / 1.0, 0, 1) * np.clip(tt / .3, 0, 1); out *= fade[:, None]
    out /= max(1e-6, np.abs(out).max()) / .7
    import wave
    w = wave.open(path, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((out * 32767).astype(np.int16).tobytes()); w.close()

def lines():
    if LANG == "uk" and N == 0:
        lt = dict(zip([l[0] for l in locks], LOCK_T))
        return [{"t": 0.05, "text": "Цей човен має дістатися дна океану."},
                {"t": round(INTRO + .1, 2), "text": "А зараз він тут. Нуль метрів. Кожен підписник — це метр униз."},
                {"t": round(T_OV0 + .4, 2), "text": "Ось що чекає внизу. Перший метр — це твоя підписка."},
                {"t": round(lt[40] + .1, 2), "text": "На сорока метрах зупиняються дайвери."},
                {"t": round(lt[3800] - .3, 2), "text": "Титанік. І саме дно океану."},
                {"t": round(T_OV1 + 1.2, 2), "text": "Підпишись — і ми пірнаємо. Поїхали!"}]
    L = [{"t": 0.15, "text": "Every follower takes our submarine one metre deeper."}]
    words = {10: "Ten metres. The pressure has already doubled.", 20: "Twenty. The red light is gone.",
             40: "Forty. Most divers stop here.", 100: "A hundred metres.", 150: "One fifty. The last blue glow."}
    for ft, (dm, _, _) in zip(FACT_T, facts): L.append({"t": round(ft + .1, 2), "text": words[dm]})
    L.append({"t": round(T_HERE - .4, 2), "text": f"{N} metres. That's how deep you've taken us."})
    L.append({"t": round(T_OV0 + .5, 2), "text": "Here's what's still locked."})
    L.append({"t": round(LOCK_T[-2] + .3, 2) if len(LOCK_T) > 1 else T_OV1 - 2, "text": "The Titanic. And the very bottom."})
    L.append({"t": round(T_OV1 + 1.3, 2), "text": "Your follow is one more metre. Take us down."})
    return L

if __name__ == "__main__":
    only = os.environ.get("SNAP")
    if only:
        from PIL import Image
        for s in only.split(","): Image.fromarray(frame(float(s))).save(f"{OUT}_{s}.png")
        sys.exit()
    wav = OUT + ".wav"; audio(wav)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", wav, "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", OUT], stdin=subprocess.PIPE)
    for i in range(int(T * FPS)): p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); p.wait()
    json.dump(lines(), open(OUT + ".lines.json", "w"), indent=0)
    print("ok", OUT, "facts", [f[0] for f in facts], "locks", [l[0] for l in locks])
