"""WORLD (2026-12-07, Kolya's brief): '+1 follower = +10 years of our world's life'. Episode 1 = the birth of the planet.
Own procedural 3D: a ray-cast sphere with a baked procedural lava/basalt texture (bump-lit, emissive cracks, flicker),
atmosphere rim + glow, parallax starfield/nebula, ballistic eruption particles, meteors, birth shockwave, camera moves.
Own synth music/SFX; Ukrainian voice = ElevenLabs premade (key ONLY from env ELEVENLABS_API_KEY), mixed by voice_mix.py.
usage: AGE=0 FOLLOWERS=0 EP=1 python3 -B world.py OUT.mp4"""
import os, sys, math, json, subprocess, wave
import numpy as np, cairo
from scipy.ndimage import zoom, gaussian_filter
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
W, H, FPS, T = 1080, 1920, 30, 36.0
K = 1.0          # visual timeline stretch (set from the real voice length); visuals run on tv = t / K
FINAL = 31.8     # final card start, visual time
TEMPO = 1.12     # Callum on v3 speaks slowly
OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else "/tmp/world.mp4"
FOL = int(os.environ.get("FOLLOWERS", "0")); AGE = FOL * 10; EP = os.environ.get("EP", "1")
VOICE = os.environ.get("VOICE_ID", "N2lVS1w4EtoT3dr4eOWO")      # 'Callum' premade (Kolya picked #6, 2026-12-07)
VMODEL = os.environ.get("VOICE_MODEL", "eleven_v3")             # v3 = audio tags for intonation
FONT = "Fira Sans"
TEX_W, TEX_H = 6144, 3072
CACHE = "/tmp/world_tex.npy"

def sm(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def smf(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def lerp(a, b, u): return a + (b - a) * u

# ------------------------------------------------------------------ texture (baked once)
def vnoise(rng, cy, cx):
    g = rng.random((cy, cx)).astype(np.float32)
    return zoom(g, (TEX_H / cy, TEX_W / cx), order=3, mode="grid-wrap", grid_mode=True)[:TEX_H, :TEX_W]

def fbm(seed, base, octs, gain=.5):
    rng = np.random.default_rng(seed); acc = np.zeros((TEX_H, TEX_W), np.float32); a, tot = 1.0, 0
    for o in range(octs):
        acc += a * vnoise(rng, base * 2 ** o, base * 2 ** (o + 1)); tot += a; a *= gain
    return acc / tot

def build_tex():
    if os.path.exists(CACHE): return np.load(CACHE, mmap_mode="r")
    h = fbm(1, 4, 8); h = (h - h.min()) / (h.max() - h.min())
    n2 = fbm(2, 6, 7, .55); n2 = (n2 - n2.mean()) / n2.std()
    ridge = 1 - np.abs(np.tanh(n2 * 1.3))                    # thin bright lines where n2 crosses 0
    n3 = fbm(3, 12, 5, .6); n3 = (n3 - n3.mean()) / n3.std()
    ridge2 = 1 - np.abs(np.tanh(n3 * 2.2))
    crack = np.maximum(ridge ** 18, .7 * ridge2 ** 30)
    phase = fbm(4, 8, 3) * 12.0
    tex = np.stack([h, crack, phase], -1).astype(np.float32)
    np.save(CACHE, tex); return np.load(CACHE, mmap_mode="r")

def sample(tex, u, v):                                        # bilinear, wraps in u
    x = u * TEX_W - .5; y = np.clip(v * TEX_H - .5, 0, TEX_H - 1.001)
    x0 = np.floor(x).astype(np.int32); y0 = y.astype(np.int32); fx = (x - x0)[:, None]; fy = (y - y0)[:, None]
    x0 %= TEX_W; x1 = (x0 + 1) % TEX_W; y1 = np.minimum(y0 + 1, TEX_H - 1)
    return (tex[y0, x0] * (1 - fx) + tex[y0, x1] * fx) * (1 - fy) + (tex[y1, x0] * (1 - fx) + tex[y1, x1] * fx) * fy

# ------------------------------------------------------------------ camera / planet
TILT, OMEGA = math.radians(22), 0.035
def rot(t):
    a = OMEGA * t + 1.3; ca, sa = math.cos(a), math.sin(a); ct, st = math.cos(TILT), math.sin(TILT)
    Ry = np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]]); Rz = np.array([[ct, -st, 0], [st, ct, 0], [0, 0, 1]])
    return (Ry @ Rz).astype(np.float32)                    # view -> planet

CAM = [(0.0, 250, 540, 930), (3.0, 300, 540, 960), (8.5, 520, 540, 1000), (13.5, 1250, 600, 1950),
       (18.5, 1700, 470, 2330), (21.0, 1650, 520, 2250), (24.5, 560, 540, 1200), (30.5, 500, 540, 1140), (32.3, 330, 540, 700), (36.5, 345, 540, 700)]
def cam(t):
    for (ta, *a), (tb, *b) in zip(CAM, CAM[1:]):
        if t <= tb:
            u = smf((t - ta) / (tb - ta)); return tuple(lerp(x, y, u) for x, y in zip(a, b))
    return tuple(CAM[-1][1:])

LV = np.array([-.62, -.48, .62], np.float32); LV /= np.linalg.norm(LV)      # star light, view space (y down)

# ------------------------------------------------------------------ events (deterministic)
rs = np.random.default_rng(11)
METEORS = [(float(t), *rs.uniform(-.75, .75, 2), float(rs.uniform(0, 2 * math.pi))) for t in [1.9, 5.4, 7.6, 11.2, 14.8, 17.2, 20.6, 26.4, 28.9, 33.1]]
ERUPT = [(float(t), *rs.uniform(-.85, .85, 2)) for t in np.sort(rs.uniform(1.0, 35.5, 34))] + [(m[0], m[1], m[2]) for m in METEORS]
def view_to_planet_dir(t, x, y):
    z = math.sqrt(max(.05, 1 - x * x - y * y)); v = np.array([x, y, z], np.float32); v /= np.linalg.norm(v)
    return rot(t) @ v
ERUPT = [(te, view_to_planet_dir(te, x, y), np.random.default_rng(int(te * 1000))) for te, x, y in ERUPT]
PARTS = []
for te, n, r in ERUPT:
    tang = np.cross(n, [0, 1, 0]); tang /= np.linalg.norm(tang); bit = np.cross(n, tang)
    for k in range(60):
        sp = r.uniform(.03, .11); a = r.uniform(0, 2 * math.pi); spread = r.uniform(0, .55)
        v = sp * (n + spread * (math.cos(a) * tang + math.sin(a) * bit))
        PARTS.append((te + r.uniform(0, .5), n, v, r.uniform(.6, 1.4)))
P_T0 = np.array([p[0] for p in PARTS], np.float32); P_N = np.array([p[1] for p in PARTS], np.float32)
P_V = np.array([p[2] for p in PARTS], np.float32); P_S = np.array([p[3] for p in PARTS], np.float32)
G = .16

# ------------------------------------------------------------------ text
LINES = [(0.15, "А що, якби ми створили цілий світ… разом?"),
         (3.3, "Він щойно народився. А кожен твій підписник — плюс десять років його життя."),
         (8.6, "Зараз тут нічого немає. Ну… майже нічого."),
         (12.4, "Магма, вулкани, метеорити… Ні океану, ні рослин, ні життя."),
         (19.2, "Підписників у нього поки нуль. Тож йому рівно нуль років."),
         (23.6, "Але все це ще попереду. І ти вирішуєш, як швидко він ростиме."),
         (28.7, "Один підписник — десять років. Ну що, дамо йому шанс?")]

def font(ctx, size, bold=True):
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL); ctx.set_font_size(size)

def txt(ctx, s, x, y, size, col, a=1.0, bold=True, track=0, shadow=True):
    if a <= 0: return
    font(ctx, size, bold)
    ws = [ctx.text_extents(ch).x_advance for ch in s]; tw = sum(ws) + track * (len(s) - 1); x0 = x - tw / 2
    for dx, dy, c, aa in ([(0, 4, (0, 0, 0), .55 * a)] if shadow else []) + [(0, 0, col, a)]:
        ctx.set_source_rgba(*c, aa); xx = x0 + dx
        for ch, w_ in zip(s, ws): ctx.move_to(xx, y + dy); ctx.show_text(ch); xx += w_ + track

def wrap(ctx, s, size, maxw):
    font(ctx, size, False); out, cur = [], ""
    for w_ in s.split():
        tr = (cur + " " + w_).strip()
        if ctx.text_extents(tr).x_advance > maxw and cur: out.append(cur); cur = w_
        else: cur = tr
    return out + [cur]

def pill(ctx, x, y, w, h, fill, a):
    r = h / 2; ctx.new_sub_path(); ctx.arc(x + w - r, y + r, r, -math.pi / 2, math.pi / 2); ctx.arc(x + r, y + r, r, math.pi / 2, 3 * math.pi / 2); ctx.close_path()
    ctx.set_source_rgba(*fill, a); ctx.fill()

def yrs(n):
    n10, n100 = n % 10, n % 100
    if n10 == 1 and n100 != 11: return "РІК"
    if 2 <= n10 <= 4 and not 12 <= n100 <= 14: return "РОКИ"
    return "РОКІВ"
def subs(n):
    n10, n100 = n % 10, n % 100
    if n10 == 1 and n100 != 11: return "ПІДПИСНИК"
    if 2 <= n10 <= 4 and not 12 <= n100 <= 14: return "ПІДПИСНИКИ"
    return "ПІДПИСНИКІВ"

# ------------------------------------------------------------------ background
def build_bg():
    r = np.random.default_rng(5); bw, bh = 1500, 2400; bg = np.zeros((bh, bw, 3), np.float32)
    for k in range(2):                                      # nebula
        n = zoom(r.random((12, 8)).astype(np.float32), (bh / 12, bw / 8), order=3)
        n = np.clip((n - .55) * 2.2, 0, 1) ** 2
        col = np.array([[.22, .10, .35], [.06, .14, .32]][k], np.float32)
        bg += n[..., None] * col * .35
    for cnt, br, sz in [(2600, .5, 0), (500, 1.0, .8), (80, 1.6, 1.4)]:
        ys, xs = r.integers(0, bh, cnt), r.integers(0, bw, cnt); b = r.uniform(.2, 1, cnt) * br
        tint = np.stack([np.ones(cnt), r.uniform(.85, 1, cnt), r.uniform(.8, 1.1, cnt)], 1)
        lay = np.zeros((bh, bw, 3), np.float32); lay[ys, xs] = (b[:, None] * tint)
        if sz: lay = gaussian_filter(lay, (sz, sz, 0)) * (1 + sz * 4)
        bg += lay
    return bg

# ------------------------------------------------------------------ frame
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
TEX = BG = None

def render(t):
    tr = t; t = t / K
    global TEX, BG
    if TEX is None: TEX = build_tex(); BG = build_bg()
    R, cx, cy = cam(t)
    ox = int(210 + (cx - 540) * .06 + t * 2.0); oy = int(240 + (cy - 960) * .04)
    img = BG[oy:oy + H, ox:ox + W].copy()
    dx = (XX - cx) / R; dy = (YY - cy) / R; rr = dx * dx + dy * dy
    hot = 1 - smf(t / 5.0)                                   # newborn: white-hot, cooling
    # outer glow
    d = np.sqrt(rr) - 1; out = d > 0
    lit = np.clip(.55 - (dx * LV[0] + dy * LV[1]) / np.maximum(np.sqrt(rr), 1e-3) * .45, .1, 1)
    g = (np.exp(-np.maximum(d, 0) / .045) * .9 + np.exp(-np.maximum(d, 0) / .35) * .22) * lit * (1 + 1.5 * hot)
    gc = np.array([1.0, .42, .14], np.float32)
    img[out] += g[out][:, None] * gc
    # planet
    m = ~out; idx = np.nonzero(m)
    x, y = dx[m], dy[m]; z = np.sqrt(np.maximum(0, 1 - x * x - y * y))
    nv = np.stack([x, y, z], 1); M = rot(t)
    npl = nv @ M.T; lat = np.arcsin(np.clip(npl[:, 1], -1, 1)); lon = np.arctan2(npl[:, 0], npl[:, 2])
    u = lon / (2 * np.pi) + .5; v = .5 - lat / np.pi
    s = sample(TEX, u, v); hgt, crk, ph = s[:, 0], s[:, 1], s[:, 2]
    du = 1.0 / TEX_W; sx = sample(TEX[..., :1], u + du * 2, v)[:, 0]; sy = sample(TEX[..., :1], u, v + du * 2)[:, 0]
    gx, gy_ = (sx - hgt), (sy - hgt)
    cl = np.maximum(np.cos(lat), .05)
    east = np.stack([np.cos(lon), np.zeros_like(lon), -np.sin(lon)], 1); north = np.stack([-np.sin(lat) * np.sin(lon), np.cos(lat), -np.sin(lat) * np.cos(lon)], 1)
    k = 260.0
    nb = npl - k * (gx / cl)[:, None] * east + k * gy_[:, None] * north
    nb /= np.linalg.norm(nb, axis=1, keepdims=True)
    Lp = M @ LV
    dif = np.clip(nb @ Lp, 0, 1); dif0 = np.clip(npl @ Lp, 0, 1)
    crust = np.stack([lerp(.05, .23, hgt), lerp(.04, .16, hgt), lerp(.04, .12, hgt)], 1)
    col = crust * (.035 + 1.25 * dif[:, None] * (.25 + .75 * dif0[:, None] ** .5))
    flick = .72 + .28 * np.sin(t * 2.3 + ph)
    lake = sm((.27 - hgt) / .03)
    em = np.clip(crk * 1.6 + lake * .55, 0, 1.6) * flick
    heat = np.clip(crk ** .25 * .35 + lake * .3, 0, 1)
    col += heat[:, None] * np.array([.55, .07, .02], np.float32)
    col += em[:, None] * np.array([1.0, .45, .09], np.float32) + (em ** 3)[:, None] * np.array([.6, .5, .25], np.float32)
    col = col * (1 - .7 * hot) + hot * np.array([1.5, 1.05, .6], np.float32) * (.7 + .3 * flick[:, None])
    rim = (1 - z) ** 2.6
    col += rim[:, None] * (.25 + .9 * dif0[:, None]) * np.array([1.0, .45, .18], np.float32) * .9
    img[idx] = col
    # tone map
    img = 1 - np.exp(-img * 1.35)
    fl = .45 * max(0.0, 1 - t / .5)                            # birth flash (frame 0 text must stay readable)
    if fl > 0: img = img * (1 - fl) + fl * np.array([1, .95, .85], np.float32)
    rgb = (np.clip(img, 0, 1) ** (1 / 1.15) * 255).astype(np.uint8)
    buf = np.empty((H, W, 4), np.uint8); buf[..., 0] = rgb[..., 2]; buf[..., 1] = rgb[..., 1]; buf[..., 2] = rgb[..., 0]; buf[..., 3] = 255
    sf = cairo.ImageSurface.create_for_data(memoryview(buf), cairo.FORMAT_ARGB32, W, H); ctx = cairo.Context(sf)
    overlay(ctx, t, R, cx, cy, M, tr)
    sf.flush()
    return buf[..., [2, 1, 0]].copy()

def proj(M, p, R, cx, cy):
    v = p @ M                                                 # planet -> view (M orthonormal)
    return cx + R * v[..., 0], cy + R * v[..., 1], v[..., 2]

def overlay(ctx, t, R, cx, cy, M, tr):
    ctx.set_operator(cairo.OPERATOR_ADD)
    # shockwave
    if t < 2.4:
        u = t / 2.4; rr_ = R * (1.05 + 5 * u ** .7)
        for w_, a in ((40, .25), (12, .7)):
            ctx.arc(cx, cy, rr_, 0, 2 * math.pi); ctx.set_line_width(w_ * (1 - u) + 2); ctx.set_source_rgba(1, .75, .45, a * (1 - u)); ctx.stroke()
    # eruption particles
    tau = t - P_T0; alive = (tau > 0)
    if alive.any():
        n, vv, ta, sc = P_N[alive], P_V[alive], tau[alive][:, None], P_S[alive]
        p = n + vv * ta - .5 * G * n * ta ** 2
        hgt = np.einsum("ij,ij->i", p, n) - 1; keep = hgt > -.002
        p, ta, sc = p[keep], ta[keep, 0], sc[keep]
        if len(p):
            X, Y, Z = proj(M, p, R, cx, cy); rr2 = ((X - cx) ** 2 + (Y - cy) ** 2) / R ** 2
            vis = (Z > 0) | (rr2 > 1)
            for xx, yy, a_, s_ in zip(X[vis], Y[vis], ta[vis], sc[vis]):
                if not (-50 < xx < W + 50 and -50 < yy < H + 50): continue
                k = min(1, a_ / 1.6); size = max(1.2, R / 330 * s_ * (1 - .5 * k))
                c = (1, lerp(.85, .25, k), lerp(.5, .05, k)); al = .9 * (1 - .6 * k)
                g = cairo.RadialGradient(xx, yy, 0, xx, yy, size * 3); g.add_color_stop_rgba(0, *c, al); g.add_color_stop_rgba(1, *c, 0)
                ctx.set_source(g); ctx.arc(xx, yy, size * 3, 0, 2 * math.pi); ctx.fill()
    for te, n, _r in ERUPT:                                     # vent glow
        a = t - te
        if 0 <= a < 1.6:
            X, Y, Z = proj(M, n, R, cx, cy)
            if Z > 0:
                rad = R * .07 * (1 + a); al = .7 * (1 - a / 1.6)
                g = cairo.RadialGradient(X, Y, 0, X, Y, rad); g.add_color_stop_rgba(0, 1, .7, .3, al); g.add_color_stop_rgba(1, 1, .3, .05, 0)
                ctx.set_source(g); ctx.arc(X, Y, rad, 0, 2 * math.pi); ctx.fill()
    # meteors
    for th, mx, my, ang in METEORS:
        a = th - t
        if 0 < a < 1.0:
            X, Y, Z = proj(M, view_to_planet_dir(th, mx, my), R, cx, cy)
            L = 2400 * a; hx, hy = X + math.cos(ang) * L, Y - abs(math.sin(ang)) * L - 200 * a
            tx_, ty_ = hx + math.cos(ang) * 260, hy - abs(math.sin(ang)) * 260 - 30
            g = cairo.LinearGradient(hx, hy, tx_, ty_); g.add_color_stop_rgba(0, 1, .92, .7, .95); g.add_color_stop_rgba(1, 1, .5, .2, 0)
            ctx.set_source(g); ctx.set_line_width(6); ctx.move_to(hx, hy); ctx.line_to(tx_, ty_); ctx.stroke()
            g = cairo.RadialGradient(hx, hy, 0, hx, hy, 26); g.add_color_stop_rgba(0, 1, 1, .9, 1); g.add_color_stop_rgba(1, 1, .6, .2, 0)
            ctx.set_source(g); ctx.arc(hx, hy, 26, 0, 2 * math.pi); ctx.fill()
        elif -.5 < a <= 0:
            X, Y, Z = proj(M, view_to_planet_dir(th, mx, my), R, cx, cy); u = -a / .5
            rad = R * (.06 + .25 * u); g = cairo.RadialGradient(X, Y, 0, X, Y, rad)
            g.add_color_stop_rgba(0, 1, 1, .9, 1 - u); g.add_color_stop_rgba(1, 1, .5, .1, 0); ctx.set_source(g); ctx.arc(X, Y, rad, 0, 2 * math.pi); ctx.fill()
    ctx.set_operator(cairo.OPERATOR_OVER)
    texts(ctx, t, tr)

def texts(ctx, t, tr):
    # hook (frame 0 readable)
    a = 1 - smf((t - 2.9) / .35)
    if a > 0:
        txt(ctx, "А ЩО, ЯКБИ", 540, 330, 92, (1, 1, 1), a, track=2)
        txt(ctx, "МИ СТВОРИЛИ", 540, 435, 92, (1, 1, 1), a, track=2)
        txt(ctx, "СВІТ РАЗОМ?", 540, 540, 92, (1, .78, .3), a, track=2)
    # HUD
    a = smf((t - 3.4) / .4) * (1 - smf((t - 18.9) / .3)) + smf((t - 23.6) / .4) * (1 - smf((t - 30.8) / .3))
    if a > 0:
        s1 = f"{FOL} {subs(FOL)}"; s2 = f"ВІК СВІТУ: {AGE} {yrs(AGE)}"
        pill(ctx, 90, 215, 420, 74, (0, 0, 0), .45 * a); txt(ctx, s1, 300, 264, 32, (1, 1, 1), a, track=1, shadow=False)
        pill(ctx, 530, 215, 460, 74, (.85, .3, .08), .75 * a); txt(ctx, s2, 760, 264, 32, (1, 1, 1), a, track=1, shadow=False)
    # centre block
    a = smf((t - 19.1) / .35) * (1 - smf((t - 23.3) / .3))
    if a > 0:
        pill(ctx, 110, 640, 860, 330, (0, 0, 0), .5 * a)
        txt(ctx, f"{FOL} {subs(FOL)}", 540, 770, 88, (1, 1, 1), a, track=2)
        txt(ctx, f"ВІК СВІТУ: {AGE} {yrs(AGE)}", 540, 890, 70, (1, .7, .3), a, track=1)
    # rule
    a = smf((t - 24.4) / .35) * (1 - smf((t - 30.8) / .3))
    if a > 0:
        pop = 1 + .08 * math.exp(-max(0, t - 24.4) * 5)
        ctx.save(); ctx.translate(540, 400); ctx.scale(pop, pop)
        txt(ctx, "+1 ПІДПИСНИК", 0, 0, 104, (1, 1, 1), a, track=2)
        txt(ctx, "= +10 РОКІВ", 0, 120, 104, (1, .78, .3), a, track=2)
        ctx.restore()
    # final
    a = smf((t - FINAL) / .4)
    if a > 0:
        txt(ctx, "ПІДПИСУЙСЯ.", 540, 1150, 96, (1, 1, 1), a, track=3)
        txt(ctx, "ДАМО ЦЬОМУ СВІТУ ЖИТИ", 540, 1240, 60, (1, .78, .3), a, track=2)
        a2 = smf((t - FINAL - .6) / .4); p = 1 + .05 * math.sin(max(0, t - FINAL - 1) * 6) * smf((t - FINAL - 1) / .3)
        ctx.save(); ctx.translate(540, 1370); ctx.scale(p, p)
        pill(ctx, -250, -58, 500, 116, (1, .36, .2), a2); txt(ctx, "ПІДПИСАТИСЯ", 0, 18, 50, (1, 1, 1), a2, track=2, shadow=False)
        ctx.restore()
        a3 = smf((t - FINAL - 1.2) / .4)
        txt(ctx, f"ЕПІЗОД {EP} · ВІК СВІТУ: {AGE} {yrs(AGE)}", 540, 1500, 32, (.85, .9, 1), a3, False, 2)
        txt(ctx, "наступний епізод — з реальною кількістю підписників", 540, 1548, 30, (.75, .8, .9), a3, False)
    # subtitles
    for i, (t0, s) in enumerate(LINES):
        t1 = t0 + DUR[i] + .15
        if t0 - .05 <= tr < t1:
            al = smf((tr - t0 + .05) / .12) * (1 - smf((tr - t1 + .15) / .15))
            ls = wrap(ctx, s, 44, 860); y0 = 1440 - 30 * (len(ls) - 1)
            font(ctx, 44, False); bw = max(ctx.text_extents(l).x_advance for l in ls) + 60
            if True:
                ctx.set_source_rgba(0, 0, 0, .55 * al); ctx.rectangle(540 - bw / 2, y0 - 50, bw, 60 * len(ls) + 24); ctx.fill()
            for j, l in enumerate(ls): txt(ctx, l, 540, y0 + j * 60, 44, (1, 1, 1), al, False, shadow=False)

# what the voice actually reads (v3 audio tags steer the intonation; subtitles use LINES without tags)
TAGGED = ["[curious] А що, якби ми створили цілий світ... [short pause] разом?",
          "[excited] Він щойно народився! [warmly] А кожен твій підписник — плюс десять років його життя.",
          "[softly] Зараз тут нічого немає. [chuckles] Ну... майже нічого.",
          "[impressed] Магма, вулкани, метеорити... [matter-of-fact] Ні океану, ні рослин, ні життя.",
          "[playfully] Підписників у нього поки — нуль. Тож йому рівно... [short pause] нуль років.",
          "[mysteriously] Але все це ще попереду. [sincere] І ти вирішуєш, як швидко він ростиме.",
          "[excited] Один підписник — десять років. [warmly] Ну що... дамо йому шанс?"]
DUR = [2.5] * len(LINES)

# ------------------------------------------------------------------ audio (own synth)
def audio(path):
    sr = 44100; n = int(T * sr); tt = np.arange(n) / sr; r = np.random.default_rng(9); out = np.zeros((n, 2), np.float32)
    def add(t0, x, pan=0.0, vol=1.0):
        a0 = int(t0 * sr); x = x[: max(0, n - a0)]
        out[a0:a0 + len(x), 0] += x * vol * (1 - pan) ; out[a0:a0 + len(x), 1] += x * vol * (1 + pan)
    def lp(x, k): return np.convolve(x, np.ones(k) / k, "same")
    # drone + pads (A minor: Am F C G), slow
    for f, v in ((55, .22), (82.4, .10), (110, .08)):
        out += (np.sin(2 * np.pi * f * tt) * v * (.7 + .3 * np.sin(tt * .3 + f)))[:, None]
    chords = [(220, 261.6, 329.6), (174.6, 220, 261.6), (196, 261.6, 329.6), (196, 246.9, 293.7)]
    for i in range(int(T / 6) + 1):
        t0 = i * 6.0; L = int(7.5 * sr); x = np.arange(L) / sr; env = np.minimum(1, x / 2.0) * np.clip((7.5 - x) / 2.5, 0, 1)
        s = sum(np.sin(2 * np.pi * f * x) + .3 * np.sin(2 * np.pi * f * 2.003 * x) for f in chords[i % 4]) * env * .045
        add(t0, s, -.2); add(t0 + .02, s, .2)
    for i, t0 in enumerate(np.arange(24.0 * K, 34.0 * K, .5)):                 # soft bells of 'wonder' near the end
        f = [659.3, 523.3, 440, 523.3][i % 4]; L = int(1.5 * sr); x = np.arange(L) / sr
        add(t0, np.sin(2 * np.pi * f * x) * np.exp(-x * 3) * .05, .3 * math.sin(i))
    # rumble (louder close up)
    br = np.cumsum(r.normal(0, 1, n)).astype(np.float32); br -= lp(br, 3000); br /= np.abs(br).max()
    close = np.array([cam(x / K)[0] for x in tt[::441]], np.float32); close = np.repeat(np.clip((close - 300) / 1400, 0, 1), 441)[:n]
    out[:, 0] += br * (.18 + .5 * close); out[:, 1] += np.roll(br, 500) * (.18 + .5 * close)
    # crackle
    for k in range(900):
        t0 = r.uniform(0, T - .1); x = r.normal(0, 1, int(.004 * sr)) * np.exp(-np.arange(int(.004 * sr)) / 40)
        cc = float(cam(t0 / K)[0] - 300) / 1400; add(t0, x, r.uniform(-.8, .8), .06 + .25 * max(0, min(1, cc)))
    def boom(t0, vol=1.0, dur=2.2):
        L = int(dur * sr); x = np.arange(L) / sr
        s = np.sin(2 * np.pi * np.cumsum(32 + 70 * np.exp(-x * 7)) / sr) * np.exp(-x * 2.2) + lp(r.normal(0, 1, L), 6) * np.exp(-x * 5) * .5
        add(t0, s.astype(np.float32), 0, vol)
    boom(0.0, 1.4, 3.0)
    for th, *_ in METEORS: boom(th * K, .55, 1.6)
    for te, *_ in ERUPT[:34]: boom(te * K, .18, 1.0)
    def whoosh(t0, d=1.2, vol=.35):
        L = int(d * sr); x = np.arange(L) / sr; s = lp(r.normal(0, 1, L), 4) * np.sin(np.pi * x / d) ** 2
        add(t0, s.astype(np.float32), 0, vol)
    for t0 in (8.4, 12.8, 21.4, 28.9, 30.4): whoosh(t0 * K)
    out *= (np.clip((T - tt) / 1.2, 0, 1))[:, None]
    out /= np.abs(out).max() / .8
    w = wave.open(path, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes((out * 32767).astype(np.int16).tobytes()); w.close()

def chunk(args):
    i0, i1, path = args
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for i in range(i0, i1): p.stdin.write(render(i / FPS).tobytes())
    p.stdin.close(); p.wait(); return path

def voice_durations(vo_dir):
    import voice_mix
    voice_mix.MODEL = VMODEL
    os.makedirs(vo_dir, exist_ok=True); d = []
    for i, (_, s) in enumerate(LINES):
        raw, src = f"{vo_dir}/l{i}.mp3", f"{vo_dir}/r{i}.mp3"
        if not os.path.exists(src): voice_mix.tts_eleven(TAGGED[i], src, VOICE, 0.0 if VMODEL == "eleven_v3" else 0.35)
        if not os.path.exists(raw):                           # keep the acted pauses but cap each at 0.3 s
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af",
                            f"silenceremove=stop_periods=-1:stop_duration=0.3:stop_threshold=-40dB:stop_silence=0.3,atempo={TEMPO}", "-b:a", "192k", raw], check=True)
        tr = f"{vo_dir}/m{i}.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af",
                        "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse", tr], check=True)
        d.append(voice_mix.dur(tr))
    return d

if __name__ == "__main__":
    snap = os.environ.get("SNAP")
    if snap:
        from PIL import Image
        for s in snap.split(","): Image.fromarray(render(float(s))).save(f"{OUT}_{s}.png")
        sys.exit()
    build_tex()
    os.environ["VOICE_ID"] = VOICE
    vo = OUT + "_vo"
    DUR[:] = voice_durations(vo); print("voice durations", [round(x, 2) for x in DUR])
    for i in range(1, len(LINES)):                            # never let a line start before the previous one ends
        st = max(LINES[i][0], LINES[i - 1][0] + DUR[i - 1] + .25)
        if st != LINES[i][0]: print("shift line", i, LINES[i][0], "->", round(st, 2))
        LINES[i] = (round(st, 2), LINES[i][1])
    end = LINES[-1][0] + DUR[-1]
    T = max(36.0, round(end + 4.6, 1)); K = T / 36.0; FINAL = (end + .3) / K
    print("voice ends", round(end, 2), "-> video", T, "s, K", round(K, 3))
    if os.environ.get("VOICE_ONLY"): sys.exit()
    for i in range(len(LINES) - 1):
        room = LINES[i + 1][0] - LINES[i][0]
        if DUR[i] > room * 1.12: print("WARN line", i, "too long", DUR[i], room)
    nf = int(T * FPS); half = nf // 2
    with Pool(2) as pool: parts = pool.map(chunk, [(0, half, OUT + "_p0.mp4"), (half, nf, OUT + "_p1.mp4")])
    open(OUT + "_list.txt", "w").write("".join(f"file '{p}'\n" for p in parts))
    silent = OUT + "_silent.mp4"; wav = OUT + "_a.wav"; audio(wav)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", OUT + "_list.txt", "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", silent], check=True)
    lines = [{"t": t0, "text": s} for t0, s in LINES]; lj = OUT + "_lines.json"; json.dump(lines, open(lj, "w"), ensure_ascii=False)
    import voice_mix
    voice_mix.VOICE = VOICE; voice_mix.MODEL = VMODEL
    voice_mix.main(lj, silent, OUT)
    print("ok", OUT)
