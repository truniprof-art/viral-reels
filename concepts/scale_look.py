"""SCALE IT signature look (Kolya 11-30: 'make the graphics more interesting and recognizable').
One look for every SCALE IT episode so the series is recognisable in the feed in frame 0:
 - BLUEPRINT sky: navy gradient + cyan blueprint grid + a few stars;
 - STICKER objects: flat fill, thick dark outline, one light highlight face (lit side / shadow side);
 - the YELLOW TAPE: a yellow measuring tape with black ticks and live numbers runs along the thing being measured;
 - CALLOUT pills: dark pill, white name + coloured value, with a dot + leader line to the object;
 - SERIES BADGE top-left: yellow tab 'SCALE IT' + episode number, on every frame.
Geometry helpers take screen px; callers convert metres -> px."""
import math, random
import cairo
from scale_it import W, H, FONT, YEL, WHITE, BLUE, RED

INK = (0.06, 0.06, 0.10)                       # outline colour
NAVY0, NAVY1 = (0.03, 0.05, 0.14), (0.10, 0.16, 0.36)
GRID = (0.35, 0.75, 1.0)
CYAN = (0.35, 0.85, 1.0)
STRATA = [((0.47, 0.31, 0.18), (0.55, 0.38, 0.22)),   # topsoil
          ((0.66, 0.40, 0.20), (0.74, 0.47, 0.25)),   # clay
          ((0.44, 0.37, 0.44), (0.52, 0.44, 0.52)),   # rock
          ((0.27, 0.22, 0.30), (0.34, 0.28, 0.37))]   # deep basalt
_r = random.Random(7)
STARS = [(_r.uniform(0, W), _r.uniform(0, H), _r.uniform(1.2, 3.0), _r.uniform(0.25, 0.8)) for _ in range(90)]
PEBBLES = [(_r.uniform(0, W), _r.uniform(0, 1), _r.uniform(6, 22), _r.uniform(0.5, 1.6), _r.random()) for _ in range(160)]


def lerp(a, b, u): return tuple(x + (y - x) * u for x, y in zip(a, b))


def sticker(c, path, fill, lw=6, hi=None, hipath=None):
    """Fill + optional highlight face + thick dark outline."""
    path(c); c.set_source_rgb(*fill); c.fill_preserve(); c.save(); c.clip()
    if hi and hipath: hipath(c); c.set_source_rgb(*hi); c.fill()
    c.restore()
    if lw > 0.6: path(c); c.set_source_rgb(*INK); c.set_line_width(lw); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
    c.new_path()


def olw(size_px, k=0.04, lo=1.5, hi=7): return max(lo, min(hi, size_px * k))


# ---------- backgrounds ----------
def blueprint(c, y0=0, y1=H, step=54, a=1.0):
    g = cairo.LinearGradient(0, y0, 0, y1); g.add_color_stop_rgb(0, *NAVY0); g.add_color_stop_rgb(1, *NAVY1)
    c.set_source(g); c.rectangle(0, y0, W, y1 - y0); c.fill()
    c.save(); c.rectangle(0, y0, W, y1 - y0); c.clip()
    for k, lw, al in ((1, 1, 0.07), (5, 2, 0.13)):
        c.set_line_width(lw); c.set_source_rgba(*GRID, al * a)
        s = step * k
        x = 0
        while x <= W: c.move_to(x, y0); c.line_to(x, y1); x += s
        y = y1
        while y >= y0: c.move_to(0, y); c.line_to(W, y); y -= s
        c.stroke()
    for x, y, r, al in STARS:
        if y0 < y < y1: c.new_path(); c.arc(x, y, r, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, al * a); c.fill()
    c.restore()


def strata(c, g, px_per_m, layer_m=3000):
    """Wavy, pebbled ground layers below the ground line g (layer thickness in metres)."""
    for i, (col, hi) in enumerate(STRATA):
        top = g + i * layer_m * px_per_m
        if top > H: break
        bot = H + 10 if i == len(STRATA) - 1 else g + (i + 1) * layer_m * px_per_m
        amp = 0 if i == 0 else min(14, (bot - top) * 0.08)
        c.new_path(); c.move_to(0, top)
        for x in range(0, W + 41, 40): c.line_to(x, top + amp * math.sin(x / 90 + i * 1.7))
        c.line_to(W, bot + 20); c.line_to(0, bot + 20); c.close_path(); c.set_source_rgb(*col); c.fill()
        band = min(bot, H) - top
        if band > 30:   # pebbles inside this band (screen-space texture)
            c.save(); c.rectangle(0, top + amp + 4, W, band); c.clip()
            for (x, v, r, sq, k) in PEBBLES:
                if int(k * 4) != i and k > 0.3: continue
                y = top + amp + 8 + v * (band - 16)
                c.save(); c.translate(x, y); c.scale(1, 0.6 * sq); c.new_path(); c.arc(0, 0, r, 0, 2 * math.pi); c.restore()
                c.set_source_rgb(*hi); c.fill()
            c.restore()
    # grass lip + bright ground line
    c.set_source_rgb(0.30, 0.72, 0.38); c.rectangle(0, g - 2, W, 12); c.fill()
    c.set_source_rgb(*INK); c.set_line_width(3); c.move_to(0, g - 2); c.line_to(W, g - 2); c.stroke()


# ---------- the signature yellow tape ----------
def nice_step(m_per_px, min_px=150):
    for v in (0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000):
        if v / m_per_px >= min_px: return v
    return 10000


def fmt_m(v):
    if v >= 1000: return f"{v / 1000:g} km"
    if v < 1: return f"{v * 100:g} cm"
    return f"{v:g} m"


def tape(c, x, y_top, length_px, m_per_px, w=46, a=1.0):
    """Vertical yellow measuring tape from y_top down length_px; ticks every nice step, labelled."""
    y_bot = min(H + 5, y_top + length_px)
    if y_bot <= y_top: return
    c.set_source_rgba(*YEL, a); c.rectangle(x, y_top, w, y_bot - y_top); c.fill()
    c.set_source_rgba(*INK, a); c.set_line_width(3); c.rectangle(x, y_top, w, y_bot - y_top); c.stroke()
    step = nice_step(m_per_px); sp = step / m_per_px
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    k = 0
    while True:
        y = y_top + k * sp
        if y > y_bot: break
        for j in range(1, 5):   # minor ticks
            yy = y + j * sp / 5
            if yy < y_bot: c.move_to(x, yy); c.line_to(x + w * 0.28, yy)
        c.set_line_width(2); c.set_source_rgba(*INK, a); c.stroke()
        c.set_line_width(4); c.move_to(x, y); c.line_to(x + w * 0.6, y); c.stroke()
        if k > 0 and y < H - 60:
            s = fmt_m(k * step); c.set_font_size(30); e = c.text_extents(s)
            c.set_source_rgba(0, 0, 0, 0.55 * a); c.rectangle(x + w + 4, y - 18, e.width + 12, 30); c.fill()
            c.set_source_rgba(*YEL, a); c.move_to(x + w + 10, y + 7); c.show_text(s)
        k += 1


# ---------- labels ----------
def callout(c, name, value, x, y, col=YEL, a=1.0, size=36, anchor=None, side="right"):
    """Dark rounded pill 'NAME  value' at (x, y baseline); optional dot + leader line to anchor (ax, ay)."""
    if a <= 0: return
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
    e1 = c.text_extents(name); e2 = c.text_extents(value) if value else None
    wtot = e1.x_advance + (e2.x_advance + size * 0.5 if e2 else 0) + size * 0.9
    h = size * 1.45
    x = min(max(x, 18), W - 18 - wtot); top = y - size * 1.05
    if anchor:
        ax, ay = anchor; lx = x if ax < x else x + wtot
        c.set_source_rgba(*WHITE, a); c.set_line_width(3); c.move_to(ax, ay); c.line_to(lx, top + h / 2); c.stroke()
        c.new_path(); c.arc(ax, ay, 7, 0, 2 * math.pi); c.fill()
    r = h / 2; c.new_path()
    c.arc(x + r, top + r, r, math.pi / 2, 3 * math.pi / 2); c.arc(x + wtot - r, top + r, r, -math.pi / 2, math.pi / 2); c.close_path()
    c.set_source_rgba(*INK, 0.88 * a); c.fill_preserve(); c.set_source_rgba(*col, a); c.set_line_width(3); c.stroke()
    c.set_source_rgba(*WHITE, a); c.move_to(x + size * 0.45, y); c.show_text(name)
    if e2: c.set_source_rgba(*col, a); c.move_to(x + size * 0.45 + e1.x_advance + size * 0.5, y); c.show_text(value)


def badge(c, ep, a=1.0):
    """Series badge, top-left: yellow tab SCALE IT + white tab #n."""
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(38)
    e = c.text_extents("SCALE IT"); x, y, h = 28, 44, 62
    c.set_source_rgba(*YEL, a); c.rectangle(x, y, e.x_advance + 36, h); c.fill()
    # tape ticks along the bottom of the yellow tab = the series mark
    c.set_source_rgba(*INK, a); c.set_line_width(3)
    for i in range(int((e.x_advance + 36) / 12) + 1):
        tx = x + i * 12; c.move_to(tx, y + h); c.line_to(tx, y + h - (14 if i % 5 == 0 else 7))
    c.stroke()
    c.move_to(x + 18, y + 42); c.show_text("SCALE IT")
    s = f"#{ep}"; e2 = c.text_extents(s); x2 = x + e.x_advance + 36
    c.set_source_rgba(*INK, 0.9 * a); c.rectangle(x2, y, e2.x_advance + 30, h); c.fill()
    c.set_source_rgba(*YEL, a); c.set_line_width(3); c.rectangle(x2, y, e2.x_advance + 30, h); c.stroke()
    c.set_source_rgba(*WHITE, a); c.move_to(x2 + 15, y + 42); c.show_text(s)


def headline(c, s, y, size=74, col=YEL, a=1.0):
    """Big hook line on a dark tape strip with yellow tick edge."""
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
    e = c.text_extents(s); w = e.width + 70; x = (W - w) / 2; h = size * 1.55; top = y - size * 1.12
    c.set_source_rgba(*INK, 0.9 * a); c.rectangle(x, top, w, h); c.fill()
    c.set_source_rgba(*YEL, a); c.rectangle(x, top + h - 10, w, 10); c.fill()
    c.set_source_rgba(*INK, a); c.set_line_width(2)
    for i in range(int(w / 14)): c.move_to(x + i * 14, top + h - 10); c.line_to(x + i * 14, top + h - (10 if i % 5 else 2))
    c.stroke()
    c.set_source_rgba(*col, a); c.move_to(x + 35 - e.x_bearing, y); c.show_text(s)


# ---------- sticker landmarks (x, ground g, true height h in px) ----------
def person(c, x, g, h):
    lw = olw(h, 0.035); r = h * 0.11
    def body(c):
        c.new_path(); c.arc(x, g - h + r, r, 0, 2 * math.pi)
        c.rectangle(x - h * 0.14, g - h + 2.25 * r, h * 0.28, h * 0.42)
        c.rectangle(x - h * 0.13, g - h * 0.34, h * 0.1, h * 0.34); c.rectangle(x + h * 0.03, g - h * 0.34, h * 0.1, h * 0.34)
    body(c); c.set_source_rgb(*INK); c.set_line_width(lw * 2); c.stroke()
    body(c); c.set_source_rgb(*WHITE); c.fill()
    c.set_source_rgb(0.98, 0.42, 0.30); c.rectangle(x - h * 0.14, g - h + 2.25 * r, h * 0.28, h * 0.42); c.fill()   # red shirt


def bus(c, x, g, L, h):
    lw = olw(h, 0.05)
    def p(c): c.new_path(); c.rectangle(x, g - h, L, h * 0.85)
    sticker(c, p, (0.98, 0.78, 0.18), lw, (1.0, 0.88, 0.45), lambda c: c.rectangle(x, g - h, L, h * 0.14))
    c.set_source_rgb(0.85, 0.25, 0.22); c.rectangle(x, g - h * 0.38, L, h * 0.08); c.fill()
    c.set_source_rgb(0.20, 0.32, 0.48)
    for i in range(6): c.rectangle(x + L * (0.05 + i * 0.155), g - h * 0.86, L * 0.11, h * 0.34); c.fill()
    for wx in (0.18, 0.8):
        c.new_path(); c.arc(x + L * wx, g - h * 0.15, h * 0.16, 0, 2 * math.pi); c.set_source_rgb(*INK); c.fill()
        c.new_path(); c.arc(x + L * wx, g - h * 0.15, h * 0.07, 0, 2 * math.pi); c.set_source_rgb(0.7, 0.7, 0.75); c.fill()


def building(c, x, g, w, h):
    lw = olw(w, 0.05)
    sticker(c, lambda c: (c.new_path(), c.rectangle(x, g - h, w, h)), (0.42, 0.50, 0.70), lw,
            (0.52, 0.60, 0.80), lambda c: c.rectangle(x, g - h, w * 0.35, h))
    if h > 40:
        for fl in range(10):
            for j in range(3):
                c.set_source_rgb(*((1.0, 0.86, 0.45) if (fl * 3 + j) % 4 else (0.25, 0.3, 0.45)))
                c.rectangle(x + w * (0.12 + j * 0.28), g - h + h * (0.035 + fl * 0.096), w * 0.18, h * 0.055); c.fill()


def eiffel(c, x, g, h):
    b = h * 0.40; lw = olw(h, 0.012, 1.2, 5)
    def p(c):
        c.new_path(); c.move_to(x - b / 2, g)
        c.curve_to(x - b * 0.22, g - h * 0.3, x - h * 0.025, g - h * 0.68, x - h * 0.012, g - h * 0.93)
        c.line_to(x, g - h); c.line_to(x + h * 0.012, g - h * 0.93)
        c.curve_to(x + h * 0.025, g - h * 0.68, x + b * 0.22, g - h * 0.3, x + b / 2, g)
        c.line_to(x + b * 0.30, g); c.curve_to(x + b * 0.2, g - h * 0.13, x - b * 0.2, g - h * 0.13, x - b * 0.30, g); c.close_path()
    p(c); c.set_source_rgb(0.62, 0.45, 0.30); c.fill_preserve(); c.save(); c.clip()
    if h > 120:   # lattice
        c.set_source_rgba(0.38, 0.26, 0.17, 0.9); c.set_line_width(max(1, h * 0.006)); n = 18
        for i in range(-n, n + 1):
            c.move_to(x + i * b / n * 1.2, g); c.line_to(x + i * b / n * 1.2 + h, g - h)
            c.move_to(x + i * b / n * 1.2, g); c.line_to(x + i * b / n * 1.2 - h, g - h)
        c.stroke()
    c.restore()
    c.set_source_rgb(0.62, 0.45, 0.30)
    for fy, fw in ((0.25, 0.34), (0.5, 0.17)):   # platforms
        c.rectangle(x - b * fw, g - h * fy - h * 0.012, 2 * b * fw, h * 0.024); c.fill()
    p(c); c.set_source_rgb(*INK); c.set_line_width(lw); c.stroke()


def burj(c, x, g, h):
    w = h * 0.10; lw = olw(h, 0.008, 1.2, 5)
    tiers = [(1, .30), (.82, .45), (.64, .58), (.48, .70), (.33, .80), (.20, .88), (.06, 1.0)]
    for fw, fh in tiers:
        def p(c, fw=fw, fh=fh): c.new_path(); c.rectangle(x - w * fw / 2, g - h * fh, w * fw, h * fh)
        sticker(c, p, (0.72, 0.84, 0.95), lw, (0.88, 0.94, 1.0), lambda c, fw=fw, fh=fh: c.rectangle(x - w * fw / 2, g - h * fh, w * fw * 0.4, h * fh))


def everest(c, x, g, h):
    hw = h * 0.62; lw = olw(h, 0.01, 1.5, 6)
    def p(c):
        c.new_path(); c.move_to(x - hw, g); c.line_to(x - hw * 0.45, g - h * 0.55); c.line_to(x - hw * 0.3, g - h * 0.5)
        c.line_to(x, g - h); c.line_to(x + hw * 0.35, g - h * 0.62); c.line_to(x + hw * 0.5, g - h * 0.66); c.line_to(x + hw, g); c.close_path()
    def shade(c):
        c.new_path(); c.move_to(x, g - h); c.line_to(x + hw * 0.35, g - h * 0.62); c.line_to(x + hw * 0.5, g - h * 0.66)
        c.line_to(x + hw, g); c.line_to(x + hw * 0.1, g); c.close_path()
    sticker(c, p, (0.52, 0.55, 0.68), 0, (0.38, 0.40, 0.54), shade)
    c.save(); p(c); c.clip()
    c.new_path(); c.move_to(x, g - h)
    for k, (dx, dy) in enumerate([(-0.33, 0.70), (-0.2, 0.76), (-0.1, 0.72), (0.05, 0.78), (0.2, 0.71), (0.38, 0.74), (0.5, 0.62)]):
        c.line_to(x + hw * dx, g - h * dy)
    c.close_path(); c.set_source_rgb(0.96, 0.97, 1.0); c.fill()
    c.restore(); p(c); c.set_source_rgb(*INK); c.set_line_width(lw); c.stroke()


def ocean(c, x, g, w, depth_px, a=1.0, t=0.0):
    gr = cairo.LinearGradient(0, g, 0, g + depth_px); gr.add_color_stop_rgba(0, 0.20, 0.60, 0.95, a); gr.add_color_stop_rgba(1, 0.04, 0.12, 0.40, a)
    c.set_source(gr); c.new_path(); c.move_to(x, g)
    for i in range(0, int(w) + 1, 10): c.line_to(x + i, g - 4 * math.sin(i / 14 + t * 3))
    c.line_to(x + w, g + depth_px); c.line_to(x, g + depth_px); c.close_path(); c.fill_preserve()
    c.set_source_rgba(*INK, a); c.set_line_width(3); c.stroke()


def endbg(c): blueprint(c)
