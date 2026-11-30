"""SCALE IT 'paper collage' look (Kolya 11-30: '#vox-director' -> option 2 = our own free, local version of the
editorial paper-collage explainer look; no paid APIs, no third-party assets, nothing copied).
Elements: cream/kraft paper grain over everything; torn-paper strata sheets with shadows; halftone-dot skies and water;
cut-outs with a white paper fringe + drop shadow (landmarks, labels); masking-tape strips; marker highlight on numbers;
ransom-free clean cut-out headlines; 8-fps 'boil' (torn edges and scraps jitter slightly, stop-motion feel).
The yellow measuring tape and the SCALE IT badge stay as the series marks. Same API as scale_look.py."""
import math, random
import numpy as np, cairo
from scale_it import W, H, FONT
import scale_look as SL

INK = (0.11, 0.10, 0.10)
CREAM = (0.95, 0.91, 0.82)
PAPER = (0.99, 0.98, 0.95)
YEL = (0.98, 0.78, 0.16)
RED = (0.86, 0.27, 0.20)
TEAL = (0.13, 0.45, 0.52)
CYAN = (0.45, 0.78, 0.86)
WHITE = PAPER
SKY_TOP, SKY_BOT = (0.55, 0.74, 0.82), (0.86, 0.90, 0.86)
STRATA = [(0.55, 0.40, 0.26), (0.72, 0.47, 0.27), (0.50, 0.42, 0.45), (0.30, 0.25, 0.30)]
person, bus, building, eiffel, burj, everest = SL.person, SL.bus, SL.building, SL.eiffel, SL.burj, SL.everest
fmt_m, nice_step = SL.fmt_m, SL.nice_step
_T = [0.0]                                   # current time for the boil


def set_time(t): _T[0] = t
def boil(): return int(_T[0] * 8)            # changes 8x per second


def _surface(arr):
    a = np.ascontiguousarray(arr.astype(np.uint8)); h, w = a.shape[:2]
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); st = s.get_stride()
    buf = np.ndarray((h, st // 4, 4), np.uint8, s.get_data()); buf[:, :w, :] = a; s.mark_dirty(); return s


def _grain():
    rng = np.random.default_rng(5)
    n = rng.normal(0, 1, (H // 2, W // 2)); n = np.kron(n, np.ones((2, 2)))[:H, :W]
    fib = np.zeros((H, W))
    for _ in range(500):   # paper fibres
        x, y = rng.integers(0, W), rng.integers(0, H); L = rng.integers(10, 40); ang = rng.uniform(0, math.pi)
        for k in range(L):
            xx, yy = int(x + k * math.cos(ang)), int(y + k * math.sin(ang))
            if 0 <= xx < W and 0 <= yy < H: fib[yy, xx] -= 1
    v = np.clip(235 + n * 9 + fib * 22, 170, 255)
    a = np.zeros((H, W, 4)); a[..., 0] = a[..., 1] = a[..., 2] = v; a[..., 3] = 255
    return _surface(a)


def _halftone(spacing=16):
    """Full-frame halftone: dot radius grows from top (0) to bottom (max)."""
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
    c.set_source_rgba(0, 0, 0, 1)
    for j, y in enumerate(range(0, H + spacing, spacing)):
        r = spacing * 0.45 * (y / H) ** 1.2
        if r < 0.6: continue
        off = spacing / 2 if j % 2 else 0
        for x in range(0, W + spacing, spacing): c.new_path(); c.arc(x + off, y, r, 0, 2 * math.pi); c.fill()
    return s


GRAIN = _grain(); HALF = _halftone()


def grain_all(c):
    """Multiply paper grain over the whole frame (call last)."""
    c.save(); c.set_operator(cairo.OPERATOR_MULTIPLY); c.set_source_surface(GRAIN, 0, 0); c.paint(); c.restore()


def halftone_in(c, path, col, a=0.25):
    c.save(); path(c); c.clip(); c.set_source_rgba(*col, a); c.mask_surface(HALF, 0, 0); c.restore()


def torn_poly(c, pts, seed, amp=5, step=14):
    """Path along pts (closed) with jagged torn edges."""
    r = random.Random(seed); c.new_path(); first = True
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        d = math.hypot(x1 - x0, y1 - y0); n = max(1, int(d / step)); nx, ny = (-(y1 - y0) / (d or 1), (x1 - x0) / (d or 1))
        for k in range(n):
            u = k / n; j = r.uniform(-amp, amp)
            x, y = x0 + (x1 - x0) * u + nx * j, y0 + (y1 - y0) * u + ny * j
            (c.move_to if first else c.line_to)(x, y); first = False
    c.close_path()


def torn_rect(c, x, y, w, h, seed, amp=4): torn_poly(c, [(x, y), (x + w, y), (x + w, y + h), (x, y + h)], seed, amp)


def tape_strip(c, x, y, w, ang, a=1.0, seed=0):
    c.save(); c.translate(x, y); c.rotate(ang)
    torn_poly(c, [(-w / 2, -14), (w / 2, -14), (w / 2, 14), (-w / 2, 14)], seed, 2.5, 7)
    c.set_source_rgba(0.93, 0.88, 0.70, 0.78 * a); c.fill(); c.restore()


def cutout(c, draw, bbox, fringe=7, shadow=(9, 11), a=1.0):
    """Render draw(c) as a paper cut-out: drop shadow + white fringe + the art. bbox = (x, y, w, h) to keep it cheap."""
    x, y, w, h = bbox; pad = fringe + 16
    x0, y0, x1, y1 = max(0, x - pad), max(0, y - pad), min(W, x + w + pad), min(H, y + h + pad)
    if x1 <= x0 or y1 <= y0: return
    c.save(); c.rectangle(x0, y0, x1 - x0, y1 - y0); c.clip()
    c.push_group(); draw(c); art = c.pop_group()
    c.reset_clip(); c.rectangle(x0 - 30, y0 - 30, x1 - x0 + 60, y1 - y0 + 60); c.clip()
    c.save(); c.translate(*shadow); c.set_source_rgba(0, 0, 0, 0.28 * a); c.mask(art); c.restore()
    c.set_source_rgba(*PAPER, a)
    for k in range(8):
        an = k * math.pi / 4; c.save(); c.translate(fringe * math.cos(an), fringe * math.sin(an)); c.mask(art); c.restore()
    c.set_source(art); c.paint_with_alpha(a); c.restore()


# ---------- scene parts (same API as scale_look) ----------
def blueprint(c, y0=0, y1=H, step=None, a=1.0):
    g = cairo.LinearGradient(0, y0, 0, y1); g.add_color_stop_rgb(0, *SKY_TOP); g.add_color_stop_rgb(1, *SKY_BOT)
    c.set_source(g); c.rectangle(0, y0, W, y1 - y0); c.fill()
    halftone_in(c, lambda c: c.rectangle(0, y0, W, y1 - y0), (0.25, 0.45, 0.60), 0.18)
    r = random.Random(11)   # a few torn paper clouds
    for i in range(4):
        cx, cy, cw = r.uniform(60, W - 300), r.uniform(y0 + 120, max(y0 + 130, y1 - 250)), r.uniform(180, 320)
        if cy > y1 - 60: continue
        c.save(); c.translate(0, 0); torn_poly(c, [(cx, cy), (cx + cw, cy - 10), (cx + cw * 0.9, cy + 50), (cx + 20, cy + 46)], 100 + i * 7 + boil() % 2, 5, 12)
        c.set_source_rgba(*PAPER, 0.85); c.fill(); c.restore()


def strata(c, g, px_per_m, layer_m=3000):
    for i, col in enumerate(STRATA):
        top = g + i * layer_m * px_per_m
        if top > H: break
        # sheet of paper torn along its top edge, shadow above it
        def sheet(c, top=top, i=i):
            r = random.Random(300 + i * 13 + boil()); c.new_path(); c.move_to(-20, top)
            for x in range(-20, W + 30, 18): c.line_to(x, top + r.uniform(-6, 6) + (0 if i == 0 else 10 * math.sin(x / 110 + i)))
            c.line_to(W + 20, H + 20); c.line_to(-20, H + 20); c.close_path()
        c.save(); c.translate(0, -7); sheet(c); c.set_source_rgba(0, 0, 0, 0.25); c.fill(); c.restore()
        c.save(); c.translate(0, -3); sheet(c); c.set_source_rgb(*PAPER); c.fill(); c.restore()
        sheet(c); c.set_source_rgb(*col); c.fill()
        halftone_in(c, sheet, (0, 0, 0), 0.10)
    c.set_source_rgb(0.36, 0.62, 0.36); torn_rect(c, -10, g - 10, W + 20, 16, 9 + boil(), 3); c.fill()


def tape(c, x, y_top, length_px, m_per_px, w=46, a=1.0):
    y_bot = min(H + 5, y_top + length_px)
    if y_bot <= y_top: return
    c.save(); c.translate(7, 7); c.set_source_rgba(0, 0, 0, 0.25 * a); c.rectangle(x, y_top, w, y_bot - y_top); c.fill(); c.restore()
    c.set_source_rgba(*YEL, a); c.rectangle(x, y_top, w, y_bot - y_top); c.fill()
    step = nice_step(m_per_px); sp = step / m_per_px
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); k = 0
    while True:
        y = y_top + k * sp
        if y > y_bot: break
        for j in range(1, 5):
            yy = y + j * sp / 5
            if yy < y_bot: c.move_to(x, yy); c.line_to(x + w * 0.28, yy)
        c.set_line_width(2); c.set_source_rgba(*INK, a); c.stroke()
        c.set_line_width(4); c.move_to(x, y); c.line_to(x + w * 0.6, y); c.stroke()
        if k > 0 and y < H - 60:
            s = fmt_m(k * step); c.set_font_size(30); e = c.text_extents(s)
            c.set_source_rgba(*PAPER, a); torn_rect(c, x + w + 6, y - 22, e.width + 18, 34, k * 7 + boil(), 2.5); c.fill()
            c.set_source_rgba(*INK, a); c.move_to(x + w + 15, y + 6); c.show_text(s)
        k += 1


def callout(c, name, value, x, y, col=YEL, a=1.0, size=36, anchor=None, side="right"):
    """Torn paper scrap with black name + value on a marker highlight, taped at one corner."""
    if a <= 0: return
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
    e1 = c.text_extents(name); e2 = c.text_extents(value) if value else None
    wtot = e1.x_advance + (e2.x_advance + size * 0.6 if e2 else 0) + size * 0.9; h = size * 1.5
    x = min(max(x, 22), W - 22 - wtot); top = y - size * 1.08
    seed = hash(name) % 997 + boil()
    if anchor:
        ax, ay = anchor; lx = x if ax < x else x + wtot
        c.set_source_rgba(*INK, a); c.set_line_width(3); c.set_dash([8, 6]); c.move_to(ax, ay); c.line_to(lx, top + h / 2); c.stroke(); c.set_dash([])
        c.new_path(); c.arc(ax, ay, 7, 0, 2 * math.pi); c.set_source_rgba(*RED, a); c.fill()
    ang = ((seed % 5) - 2) * 0.006
    c.save(); c.translate(x + wtot / 2, top + h / 2); c.rotate(ang); c.translate(-(x + wtot / 2), -(top + h / 2))
    c.save(); c.translate(6, 7); torn_rect(c, x, top, wtot, h, seed); c.set_source_rgba(0, 0, 0, 0.25 * a); c.fill(); c.restore()
    torn_rect(c, x, top, wtot, h, seed); c.set_source_rgba(*PAPER, a); c.fill()
    c.set_source_rgba(*INK, a); c.move_to(x + size * 0.45, y); c.show_text(name)
    if e2:
        vx = x + size * 0.45 + e1.x_advance + size * 0.6
        hl = YEL if col in (YEL, WHITE, SL.WHITE, SL.YEL) else col
        c.set_source_rgba(*hl, 0.85 * a); torn_rect(c, vx - 8, y - size * 0.82, e2.x_advance + 16, size * 1.02, seed + 1, 2); c.fill()
        c.set_source_rgba(*(PAPER if hl in (RED, TEAL) else INK), a); c.move_to(vx, y); c.show_text(value)
    c.restore()
    tape_strip(c, x + 8, top + 4, 54, -0.6, a, seed)


def badge(c, ep, a=1.0):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(38)
    e = c.text_extents("SCALE IT"); x, y, h = 30, 46, 62; w1 = e.x_advance + 36
    s = f"#{ep}"; e2 = c.text_extents(s); w2 = e2.x_advance + 30
    c.save(); c.translate(6, 7); torn_rect(c, x, y, w1 + w2, h, 41); c.set_source_rgba(0, 0, 0, 0.3 * a); c.fill(); c.restore()
    torn_rect(c, x, y, w1, h, 41); c.set_source_rgba(*YEL, a); c.fill()
    c.set_source_rgba(*INK, a); c.set_line_width(3)
    for i in range(int(w1 / 12) + 1):
        tx = x + i * 12; c.move_to(tx, y + h); c.line_to(tx, y + h - (14 if i % 5 == 0 else 7))
    c.stroke(); c.move_to(x + 18, y + 42); c.show_text("SCALE IT")
    torn_rect(c, x + w1, y, w2, h, 43); c.set_source_rgba(*INK, a); c.fill()
    c.set_source_rgba(*PAPER, a); c.move_to(x + w1 + 15, y + 42); c.show_text(s)
    tape_strip(c, x + w1 + w2 - 6, y + 6, 60, 0.7, a, 44)


def headline(c, s, y, size=74, col=YEL, a=1.0):
    """Cut-out headline: each word on its own torn scrap, alternating paper / ink, slight tilt."""
    if a <= 0: return
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
    words = s.split(); sp = size * 0.28
    ws = [c.text_extents(wd).x_advance + size * 0.5 for wd in words]; total = sum(ws) + sp * (len(words) - 1)
    lines = [[]]; cur = 0
    for wd, ww in zip(words, ws):   # wrap if too wide
        if cur + ww > W - 80 and lines[-1]: lines.append([]); cur = 0
        lines[-1].append((wd, ww)); cur += ww + sp
    yy = y - (len(lines) - 1) * size * 0.75
    for li, line in enumerate(lines):
        lw = sum(ww for _, ww in line) + sp * (len(line) - 1); x = (W - lw) / 2
        for k, (wd, ww) in enumerate(line):
            seed = hash(wd) % 991 + li * 31 + k * 7 + boil(); r = random.Random(seed)
            dark = (k + li) % 2 == 1; ang = r.uniform(-0.035, 0.035); hgt = size * 1.3; top = yy - size * 1.0
            c.save(); c.translate(x + ww / 2, yy - size * 0.35); c.rotate(ang); c.translate(-(x + ww / 2), -(yy - size * 0.35))
            c.save(); c.translate(7, 8); torn_rect(c, x, top, ww, hgt, seed); c.set_source_rgba(0, 0, 0, 0.3 * a); c.fill(); c.restore()
            torn_rect(c, x, top, ww, hgt, seed); c.set_source_rgba(*(INK if dark else PAPER), a); c.fill()
            c.set_source_rgba(*((col if col != INK else PAPER) if dark else INK), a); c.move_to(x + size * 0.25, yy); c.show_text(wd)
            c.restore(); x += ww + sp
        yy += size * 1.5


def ocean(c, x, g, w, depth_px, a=1.0, t=0.0):
    def p(c):
        c.new_path(); c.move_to(x, g)
        for i in range(0, int(w) + 1, 10): c.line_to(x + i, g - 4 * math.sin(i / 14 + t * 3))
        c.line_to(x + w, g + depth_px); c.line_to(x, g + depth_px); c.close_path()
    c.save(); c.translate(7, 8); p(c); c.set_source_rgba(0, 0, 0, 0.25 * a); c.fill(); c.restore()
    p(c); gr = cairo.LinearGradient(0, g, 0, g + depth_px); gr.add_color_stop_rgba(0, *CYAN, a); gr.add_color_stop_rgba(1, 0.06, 0.24, 0.36, a)
    c.set_source(gr); c.fill()
    halftone_in(c, p, (0.02, 0.10, 0.20), 0.25 * a)


def endbg(c):
    """Dark ink-paper board for the payoff / end cards (white text stays readable)."""
    c.set_source_rgb(0.16, 0.15, 0.18); c.paint()
    halftone_in(c, lambda c: c.rectangle(0, 0, W, H), (0.45, 0.42, 0.50), 0.18)
    r = random.Random(77 + boil() % 2)
    for i, col in enumerate((TEAL, RED, YEL)):   # three torn colour scraps in the margins
        x, y = (40, 1500, 860)[i], (1520, 140, 1640)[i]
        torn_rect(c, x, y, 180, 90, 500 + i, 6); c.set_source_rgba(*col, 0.55); c.fill()
