import os as _os; WORK = _os.environ.get("WORK", "/tmp/vr"); _os.makedirs(WORK, exist_ok=True)
"""D54 OBJECT TANK #1 (2026-12-09): the blender rule inside the OUTLINE OF A CHRISTMAS TREE.
Three zig-zag tiers (each tip has a small shelf that holds 'ornaments'), a round pot-bowl at the bottom where a
spinning blade SLICES shapes (one rule: blade cut = x2). Slices are flung up into the tiers and roll back down.
Star on top, trunk below; tree outline readable from frame 0."""
import sys, os, math
_os.environ.setdefault("HUBY", "1400"); _os.environ.setdefault("ARM", "165"); _os.environ.setdefault("NARM", "3")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pymunk, numpy as np
import base
from base import *
import blender as BL
from blender import Blender

base.BR = float(os.environ.get("TBR", "13")); BL.BR = base.BR; BR = base.BR
base.MAXN = int(os.environ.get("MAXN", "640"))
HUB = BL.HUB; BOWL_R = float(os.environ.get("BOWLR", "205"))
AY = float(os.environ.get("APEX", "590"))          # tree apex (inside of the star)
# right half of the outline (x offset from centre, y); mirrored for the left half
_t = os.environ.get("TIERS", "215,860,135,872;330,1110,240,1122;430,1330")
TIERS = [[float(v) for v in p.split(",")] for p in _t.split(";")]

def outline():
    """closed polygon, clockwise from the apex: right side down, bowl, left side up"""
    R = [(540.0, AY)]
    for p in TIERS:
        R.append((540 + p[0], p[1]))
        if len(p) > 2: R.append((540 + p[2], p[3]))
    a0 = math.radians(float(os.environ.get("BOWLA", "18")))
    bowl = [(HUB[0] + BOWL_R * math.cos(a), HUB[1] + BOWL_R * math.sin(a)) for a in np.linspace(a0, math.pi - a0, 24)]
    L = [(1080 - x, y) for (x, y) in R[1:]][::-1]
    return R + bowl + L

POLY = outline()
_PX = np.array([p[0] for p in POLY]); _PY = np.array([p[1] for p in POLY])

def inside_m(x, y, m=32.0):
    return inside(x, y) and all(inside(x + m * math.cos(k * math.pi / 4), y + m * math.sin(k * math.pi / 4)) for k in range(8))

def inside(x, y):
    j = len(POLY) - 1; c = False
    for i in range(len(POLY)):
        xi, yi, xj, yj = POLY[i][0], POLY[i][1], POLY[j][0], POLY[j][1]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi: c = not c
        j = i
    return c

class Tree(Blender):
    name = "tree"
    tank_walls = False
    def build(self, space):
        Blender.build(self, space)
        for s in self.walls: space.remove(s)          # drop the round jar, keep the blade
        self.walls = []
        n = len(POLY)
        for i in range(n):
            a, b = POLY[i], POLY[(i + 1) % n]
            s = pymunk.Segment(space.static_body, a, b, float(os.environ.get("WALLR", "16"))); s.elasticity = 0.55; s.friction = 0.45
            space.add(s); self.walls.append(s)
    def fix_xy(self, x, y):
        if inside_m(x, y): return x, y
        cx, cy = 540.0, HUB[1] - 120
        for k in range(1, 40):
            u = k / 40; nx, ny = x + (cx - x) * u, y + (cy - y) * u
            if inside_m(nx, ny): return nx, ny
        return cx, cy
    def spawn_xy(self, x0, y0, sgn):
        d = np.array([x0, y0]) - np.array(HUB); L = max(1.0, np.hypot(*d)); u = d / L
        n = np.array([-u[1], u[0]])
        p = np.array([x0, y0]) + n * sgn * BR * 1.05 - np.array([0, BR])
        return self.fix_xy(float(p[0]), float(p[1]))
    def draw(self, ctx, t, st, a=1.0, under=True):
        if not under: return Blender.draw(self, ctx, t, st, a, under=False)
        g = (.16, .62, .32)
        # trunk under the bowl
        ctx.rectangle(490, HUB[1] + BOWL_R - 10, 100, 1660 - (HUB[1] + BOWL_R - 10)); ctx.set_source_rgba(.45, .28, .16, a); ctx.fill()
        # tree body: soft green fill + thick outline
        ctx.move_to(*POLY[0])
        for p in POLY[1:]: ctx.line_to(*p)
        ctx.close_path(); ctx.set_source_rgba(*g, .16 * a); ctx.fill_preserve()
        ctx.set_source_rgba(*g, a); ctx.set_line_width(14); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()
        # blade housing in the bowl
        ctx.move_to(HUB[0] - 22, HUB[1]); ctx.line_to(HUB[0] + 22, HUB[1]); ctx.line_to(HUB[0] + 60, HUB[1] + BOWL_R - 4); ctx.line_to(HUB[0] - 60, HUB[1] + BOWL_R - 4)
        ctx.close_path(); ctx.set_source_rgba(.24, .25, .28, a); ctx.fill()
        # star on top
        cx, cy, R1, R2 = 540, AY - 40, 50, 21
        ctx.move_to(cx, cy - R1)
        for k in range(1, 10):
            r = R1 if k % 2 == 0 else R2; an = -math.pi / 2 + k * math.pi / 5
            ctx.line_to(cx + r * math.cos(an), cy + r * math.sin(an))
        ctx.close_path(); ctx.set_source_rgba(1, .8, .2, a); ctx.fill()

if __name__ == "__main__":
    _r = base.run
    base.run = lambda m, seed, record=True: _r(m, seed, record, start=((float(os.environ.get("START_X", "500")), float(os.environ.get("START_Y", "1150"))), (40, 0)))
    main(Tree, "tree")
