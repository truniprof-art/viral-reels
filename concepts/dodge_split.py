# exp_dodge split-screen render (exec'd from dodge.py with SPLIT=1): the WHOLE population of GEN 1 (top) and of the last
# generation (bottom) on the SAME fresh test rain (TEST seed, never used in training), simultaneously. Plain sim, shown as is.
GL = int(os.environ.get("GDONE", G0 + GENS))  # generations of evolution behind the bottom population
TT = float(os.environ.get("TT", "12.0"))
tdA, trA = sim(WFIRST, TEST, TT + .1, record=True)
tdB, trB = sim(Wt_last, TEST, TT + .1, record=True)
END = TT + 3.4
print("alive@end first", int((tdA >= TT).sum()), "last", int((tdB >= TT).sum()), "first extinct at", round(float(tdA.max()), 2), flush=True)
SC = .6
PAN = [(340, (1, .35, .3), f"GEN {G0 + 1}", trA, tdA), (1080, (.4, 1, .5), f"GEN {GL}", trB, tdB)]
syn = Synth(END + 1); syn.pad(0, [45, 52, 57, 64], END, .07)
for k, (_, _, _, tr, td) in enumerate(PAN):
    prev = POP
    for fr in tr:
        n = int(fr[6].sum())
        if n < prev:
            d = prev - n; syn.kick(fr[0], min(.9, .25 + .05 * d)) if k == 0 else syn.pluck(fr[0], 45, min(.6, .2 + .05 * d), .3)
        prev = n
syn.bell(TT - .1, 81, .6); syn.bell(TT + .4, 76, .45)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .2)
VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
FH = (YB + BR + 20 - (YTOP - 60)) * SC


def panel(ctx, y0, col, label, tr, td, t):
    fi = min(len(tr) - 1, int(t * FPS)); fr = tr[fi]
    Y = lambda y: y0 + (y - (YTOP - 60)) * SC
    ctx.set_source_rgba(1, 1, 1, .05); ctx.rectangle(X0, y0, X1 - X0, FH); ctx.fill()
    ctx.save(); ctx.rectangle(X0, y0, X1 - X0, FH); ctx.clip()
    for (bx, by, hw, hh) in fr[3]:
        ctx.set_source_rgba(.85, .88, .95, .95); ctx.rectangle(bx - hw, Y(by + hh) - 2 * hh * 1.3, 2 * hw, 2 * hh * 1.3); ctx.fill()
        ctx.set_source_rgba(.5, .55, .7, 1); ctx.rectangle(bx - hw, Y(by + hh) - 6, 2 * hw, 6); ctx.fill()
    ax, al = fr[5], fr[6]; yb = Y(YB)
    for j in range(POP):                     # squashed ones: flat, fading
        if al[j]: continue
        dd = fr[0] - td[j]
        if dd > 1.0: continue
        ctx.save(); ctx.translate(ax[j], yb + BR * .55); ctx.scale(1.9, .25)
        ctx.set_source_rgba(*col, .8 * (1 - dd)); ctx.arc(0, 0, BR, 0, 6.3); ctx.fill(); ctx.restore()
        if dd < .45:                          # splat burst
            for q in range(8):
                an = -math.pi * (q + .5) / 8; rr = 20 + 260 * dd * (1 - dd)
                ctx.set_source_rgba(*col, 1 - dd / .45)
                ctx.arc(ax[j] + math.cos(an) * rr, yb + math.sin(an) * rr * .8 + 400 * dd * dd, 9, 0, 6.3); ctx.fill()
    for j in range(POP):
        if not al[j]: continue
        ctx.set_source_rgba(*col, .85); ctx.arc(ax[j], yb - 6, BR * .8, 0, 6.3); ctx.fill_preserve()
        ctx.set_source_rgba(.03, .03, .05, .9); ctx.set_line_width(5); ctx.stroke()
    ctx.restore()
    ctx.set_source_rgba(1, 1, 1, .3); ctx.set_line_width(4); ctx.move_to(X0, Y(YB + BR + 2)); ctx.line_to(X1, Y(YB + BR + 2)); ctx.stroke()
    n = int(al.sum())
    if n:
        text(ctx, f"−{POP - n}", 540, y0 + FH * .55, 230, (*col, .32), True, 4)
        text(ctx, "SQUASHED", 540, y0 + FH * .55 + 70, 46, (*col, .45), True, 8)
    ctx.set_source_rgba(*col, 1); ctx.rectangle(70, y0 - 70, 300, 62); ctx.fill()
    text(ctx, label, 220, y0 - 24, 44, (.05, .05, .08, 1), True, 3)
    text(ctx, f"{n} / {POP} ALIVE", 760, y0 - 22, 50, (1, 1, 1, 1) if n else (1, .35, .3, 1), True, 2)
    if n == 0:
        dd = fr[0] - float(td.max()); s = 1 + .3 * max(0, 1 - dd / .15)
        text(ctx, "ALL SQUASHED", 540, y0 + FH / 2 + 30, int(110 * s), (1, .35, .3, min(1, dd / .08)), True, 4)


for f in range(int(END * FPS)):
    t = f / FPS; ctx = vid.ctx(); tt = min(t, TT)
    for (y0, col, label, tr, td) in PAN: panel(ctx, y0, col, label, tr, td, tt)
    text(ctx, "AI LEARNS TO DODGE", 540, 130, 76, (1, 1, 1, 1), True, 3)
    text(ctx, "same rain · before vs after training", 540, 195, 38, (1, .76, .2, .9))
    text(ctx, f"{tt:4.1f} s", 540, 1830, 44, (1, 1, 1, .7), True, 2)
    if t >= TT + .3:
        a = min(1, (t - TT - .3) / .4)
        ctx.set_source_rgba(BG[0], BG[1], BG[2], .97 * a); ctx.paint()
        if EP: text(ctx, f"EPISODE {EP}", 540, 600, 34, (1, 1, 1, .6 * a), False, 8)
        text(ctx, f"AFTER {TT:.0f} SECONDS", 540, 700, 44, (1, 1, 1, .8 * a), True, 3)
        text(ctx, f"GEN {G0 + 1}: {int((tdA >= TT).sum())} of {POP} alive", 540, 790, 62, (1, .35, .3, a), True, 2)
        text(ctx, f"GEN {GL}: {int((tdB >= TT).sum())} of {POP} alive", 540, 870, 62, (.4, 1, .5, a), True, 2)
        text(ctx, f"tiny neural nets · {GL} generations of evolution", 540, 940, 34, (1, 1, 1, .75 * a))
        text(ctx, NEXT, 540, 1060, 50, (1, .76, .2, a), True, 2)
        text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1150, 52, (1, .76, .2, a), True, 3)
        text(ctx, "to watch it keep learning", 540, 1210, 34, (1, 1, 1, .75 * a))
    vid.push()
vid.close()
mux(VID, WAV, OUT, END)
os.remove(VID); os.remove(WAV)
print("ok", OUT, "dur", round(END, 2))
