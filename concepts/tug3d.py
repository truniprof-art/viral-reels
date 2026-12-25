# exp_tug — TUG CUP: two 3D carts tied back to back, WHO WINS THE PULL? (Blender render of a plain 1D physics run).
# Physics (fixed before the run, stated on the end card): rope does not stretch, both carts move as one body.
# Each engine's pull ramps from 0 to its max over RAMP s. A cart can only push the ground as hard as its grip:
# static grip = 0.9 x weight; once the asked pull is bigger, the wheels spin and grip drops to 0.6 x weight (kinetic).
# a = (pull_right - pull_left) / (m_left + m_right). The flag on the rope wins when it crosses a line LINE m from centre.
# usage: MODE=sim|render MATCH=1 python3 tug3d.py OUTDIR   (env RX RY SAMPLES F0 F1)
import bpy, math, sys, os, json
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/tug/'
os.makedirs(OUT, exist_ok=True)
MODE = os.environ.get('MODE', 'sim'); MATCH = int(os.environ.get('MATCH', 1))
RX, RY = int(os.environ.get('RX', 540)), int(os.environ.get('RY', 960)); SAMPLES = int(os.environ.get('SAMPLES', 6))
FPS = 24; G = 9.81; MUS, MUK = .9, .6; RAMP = 1.5; LINE = 2.5; T0 = float(os.environ.get('T0', .30))
SLOW = float(os.environ.get('SLOW', 1))   # SLOW=2: keyframes at 48 sim-fps played at 24 = honest 0.5x slow motion
KF = FPS * SLOW
# match cards: name, mass kg, max engine pull N, body colour, body size (len, wid, hgt), wheel radius
MATCHES = {1: [('BRICK', 2400, 7000, (.62, .16, .08), (2.6, 1.5, 1.1), .42), ('ROCKET', 700, 25000, (.06, .30, .95), (2.2, 1.3, .55), .34)],
           2: [('OX', 3200, 12000, (.08, .50, .14), (2.8, 1.6, 1.2), .46), ('DOZER', 1850, 16000, (.95, .62, .04), (2.4, 1.4, .6), .38)],
           3: [('BRICK', 2400, 7000, (.62, .16, .08), (2.6, 1.5, 1.1), .42), ('DOZER', 1850, 16000, (.95, .62, .04), (2.4, 1.4, .6), .38)]}
LCOL = {1: [(.95, .10, .06), (.08, .40, 1.0)], 2: [(.10, .75, .15), (1.0, .65, .02)], 3: [(.95, .10, .06), (1.0, .65, .02)]}
CARTS = MATCHES[MATCH]

def physics():
    (nL, mL, FL, *_), (nR, mR, FR, *_) = CARTS
    dt = 1 / 480; x = v = t = 0.0; sL = sR = False; rows = []; win = None; tslip = [None, None]
    while t < 14:
        dL, dR = FL * min(1, t / RAMP), FR * min(1, t / RAMP)
        if not sL and dL > MUS * mL * G: sL = True; tslip[0] = t
        if not sR and dR > MUS * mR * G: sR = True; tslip[1] = t
        fL = MUK * mL * G if sL else dL; fR = MUK * mR * G if sR else dR
        a = (fR - fL) / (mL + mR); v += a * dt; x += v * dt; t += dt
        rows.append((t, x, v, fL, fR, sL, sR))
        if abs(x) >= LINE: win = 1 if x > 0 else 0; break
    return rows, win, tslip
ROWS, WIN, TSLIP = physics()
TEND = ROWS[-1][0]; NLIVE = int((TEND - T0) * KF) + 1; NF = NLIVE + 18   # hold 18 frames after the win
def state(t):
    t = min(max(t, 0), TEND); i = min(int(t * 480), len(ROWS) - 1); return ROWS[i]
print('WIN', CARTS[WIN][0] if WIN is not None else None, 'T', round(TEND, 3), 'slip', TSLIP, 'maxx', round(max(r[1] for r in ROWS), 3))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.cycles.use_adaptive_sampling = True; sc.cycles.max_bounces = 5
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception: pass
sc.view_settings.exposure = -.3
sc.render.resolution_x, sc.render.resolution_y = RX, RY; sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, NF
sc.render.image_settings.file_format = 'PNG'; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .4

def mat(name, col, rough=.5, metal=0.0, coat=0.0, alpha=1.0, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    try: b.inputs['Coat Weight'].default_value = coat
    except Exception: pass
    if alpha < 1: b.inputs['Alpha'].default_value = alpha
    if emit: b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    return m
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (.55, .42, .36, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .55
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(50), math.radians(20), math.radians(-30)))
bpy.context.object.data.energy = 3.2; bpy.context.object.data.angle = math.radians(6); bpy.context.object.data.color = (1, .9, .78)
bpy.ops.object.light_add(type='AREA', location=(-4, -7, 6)); a = bpy.context.object; a.data.energy = 1500; a.data.size = 6; a.data.color = (.75, .85, 1)
a.rotation_euler = (math.radians(45), 0, math.radians(-30))

# arena: sandy ground with noise, white centre mark, coloured win lines
sand = mat('sand', (.55, .40, .24), .9); nt = sand.node_tree
nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 14; nz.inputs['Detail'].default_value = 8
cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (.30, .20, .11, 1); cr.color_ramp.elements[1].color = (.62, .46, .28, 1)
nt.links.new(nz.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color'])
bpy.ops.mesh.primitive_plane_add(size=80); bpy.context.object.data.materials.append(sand)
def slab(x, y, z, sx, sy, sz, m, parent=None):
    bpy.ops.mesh.primitive_cube_add(location=(x, y, z)); o = bpy.context.object; o.scale = (sx / 2, sy / 2, sz / 2); o.data.materials.append(m)
    if parent: o.parent = parent
    return o
LC = LCOL[MATCH]
slab(0, 0, .005, .12, 5, .01, mat('white', (.95, .95, .95), .5))
for k, sx in ((0, -LINE), (1, LINE)): slab(sx, 0, .006, .22, 6, .012, mat('line%d' % k, LC[k], .4, emit=.6))

# the moving system: both carts + rope + flag ride on one empty (rope is rigid)
SYS = bpy.data.objects.new('SYS', None); sc.collection.objects.link(SYS)
HITCH = 1.6; tyre = mat('tyre', (.03, .03, .03), .7); hub = mat('hub', (.8, .8, .82), .25, metal=1)
glass = mat('glass', (.04, .06, .08), .05, metal=.3); wheels = [[], []]; bodies = []
for k, (nm, m_, F_, col, (bl, bw, bh), wr) in enumerate(CARTS):
    s = -1 if k == 0 else 1   # left cart faces -x, right cart faces +x
    root = bpy.data.objects.new('cart%d' % k, None); sc.collection.objects.link(root); root.parent = SYS; bodies.append(root)
    cx = s * (HITCH + bl / 2); bm = mat('body%d' % k, col, .25, coat=1)
    b = slab(cx, 0, wr + bh / 2 + .05, bl, bw, bh, bm, root)
    bpy.context.view_layer.objects.active = b; bpy.ops.object.modifier_add(type='BEVEL'); b.modifiers[-1].width = .08; b.modifiers[-1].segments = 3
    if k == 0:   # BRICK: tall cab block on top, front bumper
        slab(cx + s * .2, 0, wr + bh + .45, bl * .5, bw * .9, .8, bm, root); slab(cx + s * .37, 0, wr + bh + .5, bl * .3, bw * .92, .45, glass, root)
        slab(cx + s * (bl / 2 + .05), 0, wr + .3, .15, bw * 1.05, .3, hub, root)
    else:        # ROCKET: low wedge, spoiler, exhaust
        slab(cx - s * .1, 0, wr + bh + .18, bl * .4, bw * .8, .3, glass, root)
        slab(cx - s * (bl / 2 - .15), 0, wr + bh + .45, .12, bw * 1.02, .06, bm, root)
        for yy in (-.4, .4): slab(cx - s * (bl / 2 - .15), yy, wr + bh + .25, .06, .06, .35, hub, root)
    for wx in (cx - bl * .32, cx + bl * .32):
        for yy in (-bw / 2 - .05, bw / 2 + .05):
            bpy.ops.mesh.primitive_cylinder_add(radius=wr, depth=.28, vertices=40, location=(wx, yy, wr), rotation=(math.pi / 2, 0, 0))
            wo = bpy.context.object; wo.data.materials.append(tyre); bpy.ops.object.shade_smooth(); wo.parent = root
            bpy.ops.mesh.primitive_cylinder_add(radius=wr * .55, depth=.30, vertices=6, location=(wx, yy, wr), rotation=(math.pi / 2, 0, 0))
            hb = bpy.context.object; hb.data.materials.append(hub); hb.parent = wo; hb.matrix_parent_inverse = wo.matrix_world.inverted()
            wheels[k].append((wo, wr))
    slab(s * (HITCH + .05), 0, .55, .2, .2, .2, hub, root)
rope = mat('rope', (.75, .62, .38), .8)
bpy.ops.mesh.primitive_cylinder_add(radius=.045, depth=2 * HITCH, vertices=16, location=(0, 0, .55), rotation=(0, math.pi / 2, 0))
bpy.context.object.data.materials.append(rope); bpy.context.object.parent = SYS
flagm = mat('flag', (1, .85, .05), .4, emit=.8)
slab(0, 0, 1.0, .06, .06, .9, hub, SYS); slab(.3, 0, 1.25, .58, .03, .38, flagm, SYS)

# dust puffs behind the spinning wheels (visual only, spawned while a cart's wheels slip)
dust = mat('dust', (.62, .50, .36), .9, alpha=.45); puffs = []
for i in range(40):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1, location=(0, 0, -5)); p = bpy.context.object
    p.data.materials.append(dust); bpy.ops.object.shade_smooth(); p.scale = (0, 0, 0); puffs.append(p)

cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = float(os.environ.get('LENS', 20)); tgt = bpy.data.objects.new('tgt', None); sc.collection.objects.link(tgt)
c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
cam.data.dof.use_dof = True; cam.data.dof.focus_object = tgt; cam.data.dof.aperture_fstop = 5.6

# keyframes from the physics rows
ang = [0.0, 0.0]; pi_ = 0; prev_x = state(T0)[1]; CX = float(os.environ.get('CAMX', 0)); sm = None
for fr in range(1, NF + 1):
    t = T0 + (fr - 1) / KF; tt, x, v, fL, fR, sL, sR = state(t); live = t <= TEND
    SYS.location = (x, 0, 0); SYS.keyframe_insert('location', frame=fr)
    for k in range(2):
        slip = (sL if k == 0 else sR) and live; s = -1 if k == 0 else 1
        wr = wheels[k][0][1]
        spin = (s * 14.0) if slip else 0.0          # spinning wheels turn fast towards the cart's own pull
        ang[k] += (-(v + spin) / wr) / KF
        for wo, _ in wheels[k]:
            wo.rotation_euler = (math.pi / 2, ang[k], 0); wo.keyframe_insert('rotation_euler', frame=fr)
        bodies[k].location = (0, 0, (.012 * math.sin(fr * 2.7 + k)) if slip else 0); bodies[k].keyframe_insert('location', frame=fr)
        if slip and fr % 2 == 0:
            p = puffs[pi_ % len(puffs)]; pi_ += 1
            bl = CARTS[k][4][0]; wx = x + s * (HITCH + bl / 2 - bl * .32); yy = (.85 if pi_ % 2 else -.85)
            p.scale = (0, 0, 0); p.keyframe_insert('scale', frame=fr - 1)
            for j in range(14):
                f2 = fr + j; q = j / 13
                p.location = (wx - s * (.3 + 1.3 * q), yy * (1 + .5 * q), .15 + .4 * q); p.keyframe_insert('location', frame=f2)
                r = .14 + .38 * q; p.scale = (r, r, r * .8); p.keyframe_insert('scale', frame=f2)
            p.scale = (0, 0, 0); p.keyframe_insert('scale', frame=fr + 14)
    sm = x if sm is None else sm + .3 * (x - sm)
    push = min(1, (fr - 1) / 60)
    OX, OY, OZ = float(os.environ.get('CAMOX', 4.5)), float(os.environ.get('CAMOY', -6.5)), float(os.environ.get('CAMOZ', 3.6))
    cam.location = (sm * .6 + OX * (1 - .12 * push), OY * (1 - .12 * push), OZ); cam.keyframe_insert('location', frame=fr)
    tgt.location = (sm * .6 + CX, 0, .6); tgt.keyframe_insert('location', frame=fr)

if MODE == 'sim':
    from bpy_extras.object_utils import world_to_camera_view
    scr = []
    for fr in range(1, NF + 1):
        sc.frame_set(fr); row = []
        for o in (bodies[0], bodies[1]):
            k = bodies.index(o); bl = CARTS[k][4][0]; s = -1 if k == 0 else 1
            p = SYS.matrix_world.translation.copy(); p.x += s * (HITCH + bl / 2); p.z = 2.4
            q = world_to_camera_view(sc, cam, p); row.append([round(q.x, 4), round(1 - q.y, 4)])
        for lx in (-LINE, LINE, SYS.matrix_world.translation.x):
            from mathutils import Vector
            q = world_to_camera_view(sc, cam, Vector((lx, 0, 0 if lx != SYS.matrix_world.translation.x else 1.4))); row.append([round(q.x, 4), round(1 - q.y, 4)])
        scr.append(row)
    fr_rows = [state(T0 + (fr - 1) / KF) for fr in range(1, NF + 1)]
    json.dump(dict(scr=scr, x=[r[1] for r in fr_rows], fL=[r[3] for r in fr_rows], fR=[r[4] for r in fr_rows],
                   sL=[r[5] for r in fr_rows], sR=[r[6] for r in fr_rows], win=WIN, tend=TEND, t0=T0, nlive=NLIVE, nf=NF, fps=FPS,
                   tslip=TSLIP, carts=[c_[:3] for c_ in CARTS], line=LINE, maxx=max(r[1] for r in ROWS), minx=min(r[1] for r in ROWS)),
              open(OUT + 'sim.json', 'w'))
    print('NF', NF, 'NLIVE', NLIVE)
else:
    F0 = int(os.environ.get('F0', 1)); F1 = int(os.environ.get('F1', NF)); STEP = int(os.environ.get('STEP', 1))
    for f in range(F0, F1 + 1, STEP):
        sc.frame_set(f); sc.render.filepath = OUT + 'f%04d.png' % f; bpy.ops.render.render(write_still=True)
    print('RENDERDONE')
