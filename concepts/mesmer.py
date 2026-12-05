"""Shared helpers for the D46 'mesmerising' formats (2026-12-05): cairo frames -> ffmpeg, a small own synth
(bell / pluck / pad with a simple reverb), the honest end card and the final audio master.
Everything here is our own graphics and our own synthesized sound -- no samples, no recordings."""
import math, os, subprocess, wave
import numpy as np
import cairo

W, H, FPS, SR = 1080, 1920, 30, 44100
BG = (.055, .06, .085)


# ---------------------------------------------------------------- drawing
def text(ctx, s, x, y, size, rgba, bold=False, track=0):
    ctx.select_font_face("Fira Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    if track:
        ws = [ctx.text_extents(c).x_advance for c in s]; tw = sum(ws) + track * (len(s) - 1)
        cx = x - tw / 2
        ctx.set_source_rgba(*rgba)
        for c, w in zip(s, ws):
            ctx.move_to(cx, y); ctx.show_text(c); cx += w + track
        return
    e = ctx.text_extents(s); ctx.move_to(x - e.x_advance / 2, y); ctx.set_source_rgba(*rgba); ctx.show_text(s)


def hsv(h, s, v, a=1.0):
    h = (h % 1.0) * 6; i = int(h); f = h - i; p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    r, g, b = [(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)][i % 6]
    return (r, g, b, a)


def banner(ctx, l1, l2, a):
    if a <= 0: return
    text(ctx, l1, 540, 250, 64, (1, 1, 1, a), True, 2)
    text(ctx, l2, 540, 325, 44, (1, .76, .2, a), True, 2)


def follow_cue(ctx, a):          # mid-video honest follow cue (same promise as the satisfying hits)
    if a <= 0: return
    ctx.set_source_rgba(.93, .68, .2, .95 * a); ctx.rectangle(140, 1700, 800, 110); ctx.fill()
    text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1752, 40, (.08, .08, .1, a), True, 2)
    text(ctx, "new simulation every few hours", 540, 1792, 26, (.08, .08, .1, .85 * a))


def end_card(ctx, a, ep, title, line):
    ctx.set_source_rgba(BG[0], BG[1], BG[2], .97 * a); ctx.paint()
    if ep: text(ctx, f"EPISODE {ep}", 540, 700, 34, (1, 1, 1, .6 * a), False, 8)
    text(ctx, title, 540, 860, 86, (1, 1, 1, a), True, 2)
    text(ctx, line, 540, 950, 40, (1, 1, 1, .8 * a))
    text(ctx, "NEW SIMULATION EVERY FEW HOURS", 540, 1120, 40, (1, .76, .2, a), True, 3)
    text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1180, 40, (1, .76, .2, a), True, 3)


class Video:
    def __init__(self, path):
        self.surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        self.p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}",
                                   "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                                   "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)

    def ctx(self):
        c = cairo.Context(self.surf); c.set_source_rgb(*BG); c.paint(); return c

    def push(self):
        self.surf.flush(); self.p.stdin.write(bytes(self.surf.get_data()))

    def close(self):
        self.p.stdin.close(); assert self.p.wait() == 0


# ---------------------------------------------------------------- synth
def mtof(m): return 440.0 * 2 ** ((m - 69) / 12)


class Synth:
    def __init__(self, dur):
        self.L = np.zeros(int(dur * SR) + SR); self.R = np.zeros_like(self.L)

    def _add(self, t, x, pan):
        i = int(t * SR); x = x[: len(self.L) - i]
        gl, gr = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)
        self.L[i:i + len(x)] += x * gl; self.R[i:i + len(x)] += x * gr

    def bell(self, t, midi, vel=0.5, pan=0.0, dec=1.6):
        f = mtof(midi); n = int(dec * 2.2 * SR); tt = np.arange(n) / SR
        x = sum(a * np.sin(2 * np.pi * f * r * tt) * np.exp(-tt * d / dec) for r, a, d in
                [(1, 1, 3), (2.0, .45, 5), (3.01, .22, 8), (4.2, .12, 12), (5.43, .06, 16)])
        x *= np.minimum(1, tt / .003); self._add(t, vel * x, pan)

    def mallet(self, t, midi, vel=0.5, pan=0.0, dec=0.7):     # marimba-like
        f = mtof(midi); n = int(dec * 2.5 * SR); tt = np.arange(n) / SR
        x = sum(a * np.sin(2 * np.pi * f * r * tt) * np.exp(-tt * d / dec) for r, a, d in [(1, 1, 4), (3.93, .35, 14), (9.2, .12, 30)])
        x *= np.minimum(1, tt / .002); self._add(t, vel * x, pan)

    def pluck(self, t, midi, vel=0.5, pan=0.0, dec=0.9):        # Karplus-Strong string
        f = mtof(midi); n = int(dec * 2 * SR); p = max(2, int(SR / f))
        rng = np.random.default_rng(int(midi * 1000 + t * 10))
        buf = rng.uniform(-1, 1, p); out = np.empty(n); k = 0.996 ** (1 / max(.2, dec))
        for i in range(n):
            out[i] = buf[i % p]; buf[i % p] = k * .5 * (buf[i % p] + buf[(i + 1) % p])
        self._add(t, vel * out, pan)

    def pad(self, t, midis, dur, vel=0.12):
        n = int(dur * SR); tt = np.arange(n) / SR
        env = np.minimum(1, tt / 1.2) * np.minimum(1, (dur - tt) / 1.5).clip(0)
        for m in midis:
            f = mtof(m)
            x = sum(np.sin(2 * np.pi * f * d * tt + ph) for d, ph in [(1, 0), (1.003, 1), (.997, 2)]) / 3
            self._add(t, vel * env * x, 0.0)

    def kick(self, t, vel=0.6):
        n = int(.35 * SR); tt = np.arange(n) / SR
        f = 45 + 90 * np.exp(-tt * 30); x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 9)
        self._add(t, vel * x, 0.0)

    def write(self, path, reverb=0.25):
        L, R = self.L.copy(), self.R.copy()
        for d, g in [(.0297, .5), (.0371, .45), (.0411, .42), (.0437, .4), (.071, .3), (.113, .22)]:   # cheap stereo reverb
            k = int(d * SR)
            L[k:] += reverb * g * self.R[:-k]; R[k:] += reverb * g * self.L[:-k]
            k2 = int(d * 1.7 * SR); L[k2:] += reverb * g * .6 * self.L[:-k2]; R[k2:] += reverb * g * .6 * self.R[:-k2]
        m = max(1e-9, np.abs(L).max(), np.abs(R).max()); st = np.stack([L, R], 1) / m * .9
        with wave.open(path, "wb") as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype("<i2").tobytes())


def mux(video, wav, out, dur):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", video, "-i", wav, "-filter_complex",
                    "[1:a]atrim=0:%.2f,loudnorm=I=-14:TP=-2:LRA=9,aresample=44100[a]" % dur, "-map", "0:v", "-map", "[a]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-shortest", "-movflags", "+faststart", out], check=True)
