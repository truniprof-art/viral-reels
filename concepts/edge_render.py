# exp_edge renderer: plays edge_sim.py transforms in Blender Cycles (house look: sky, hard sun). The sim's track frame (flat track,
# tilted gravity) is tilted back by SLOPE so the track really runs downhill. Rusty ore cart with an ore load, steel rails on sleepers,
# hay bales / blue water barrels / wooden crates, dirt plateau ending at a quarry edge (red-white posts), quarry floor far below.
# usage: python3 edge_render.py SIM.json OUTDIR  (env RX RY SAMPLES F0 F1 CAMB CAMS CAMH LOOK LENS)
import bpy, bmesh, math, sys, os, json, random
from mathutils import Vector, Quaternion, Matrix
SIM, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True); E = os.environ.get
S = json.load(open(SIM)); P = S['params']; FR = S['frames']; IT = S['items']; CA = S['cart']; NF = len(FR); rnd = random.Random(5)
TH = math.radians(P['SLOPE']); RT = Matrix.Rotation(TH, 4, 'Y'); QT = RT.to_quaternion(); XE = P['XE']
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; col0 = sc.collection
sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = int(E('SAMPLES', 6)); c.use_denoising = True
c.use_adaptive_sampling = True; c.adaptive_threshold = .06; c.max_bounces = 4; c.diffuse_bounces = 2; c.glossy_bounces = 2
sc.render.use_persistent_data = True; sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Punchy'
except Exception: pass
sc.render.resolution_x, sc.render.resolution_y = int(E('RX', 360)), int(E('RY', 640)); sc.render.fps = 24
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 95
def mat(name, col, rough=.5, metal=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; return m
def noisy(name, c1, c2, scale=3., rough=.85, bump=.3, metal=0.):
    m = mat(name, c1, rough, metal); nt = m.node_tree; Nn = nt.nodes; L = nt.links; b = Nn['Principled BSDF']
    tc = Nn.new('ShaderNodeTexCoord'); nz = Nn.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 8
    cr = Nn.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .35; cr.color_ramp.elements[1].position = .7
    cr.color_ramp.elements[0].color = (*c1, 1); cr.color_ramp.elements[1].color = (*c2, 1); bp = Nn.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
    L.new(tc.outputs['Object'], nz.inputs['Vector']); L.new(nz.outputs[0], cr.inputs[0]); L.new(cr.outputs[0], b.inputs['Base Color']); L.new(nz.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal']); return m
hay = noisy('hay', (.62, .48, .16), (.86, .72, .36), 40, .95, .6); barrel = mat('barrel', (.05, .25, .75), .35)
wood = noisy('wood', (.45, .28, .12), (.68, .47, .24), 7, .7, .3); rust = noisy('rust', (.28, .10, .04), (.52, .24, .08), 9, .7, .4, .4)
ore = noisy('ore', (.12, .12, .13), (.35, .33, .30), 12, .9, .8); steel = mat('steel', (.55, .56, .58), .3, .95); blk = mat('blk', (.03, .03, .03), .6)
dirt = noisy('dirt', (.50, .33, .19), (.66, .48, .30), 3., .95, .3); cliff = noisy('cliff', (.35, .30, .26), (.55, .50, .44), .7, .95, 1.)
sleeper = noisy('sleeper', (.18, .12, .07), (.30, .21, .13), 9, .9, .3); red = mat('red', (.85, .05, .03), .5); wht = mat('wht', (.9, .9, .9), .5)
def link(me, name, m, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, me); col0.objects.link(o); o.location = loc; o.rotation_euler = rot
    if m: me.materials.append(m)
    if parent: o.parent = parent
    return o
def box(half, m, parent=None, loc=(0, 0, 0), b=0., rot=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2); bmesh.ops.scale(bm, vec=half, verts=bm.verts)
    if b: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=b, segments=2, affect='EDGES', profile=.6, clamp_overlap=True)
    me = bpy.data.meshes.new('b'); bm.to_mesh(me); bm.free(); o = link(me, 'b', m, parent, loc, rot)
    for p in me.polygons: p.use_smooth = True
    return o
def cyl(r, hh, m, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), seg=32):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=2 * hh)
    me = bpy.data.meshes.new('c'); bm.to_mesh(me); bm.free(); o = link(me, 'c', m, parent, loc, rot)
    for p in me.polygons: p.use_smooth = True
    return o
tilt = bpy.data.objects.new('tilt', None); col0.objects.link(tilt); tilt.rotation_euler = (0, TH, 0)
def fcurves(o):
    act = o.animation_data.action
    try: return act.fcurves
    except Exception: return act.layers[0].strips[0].channelbags[0].fcurves
def lin(o):
    for fc in fcurves(o):
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
def anim(o, rows):
    o.rotation_mode = 'QUATERNION'; prev = None
    for f, v in enumerate(rows):
        q = Quaternion(v[3:7])
        if prev is not None and prev.dot(q) < 0: q.negate()
        prev = q; o.location = v[:3]; o.rotation_quaternion = q; o.keyframe_insert('location', frame=f + 1); o.keyframe_insert('rotation_quaternion', frame=f + 1)
    lin(o)
for i, it in enumerate(IT):
    o = bpy.data.objects.new('i%d' % i, None); col0.objects.link(o); o.parent = tilt; s = it['size']
    if it['kind'] == 'hay':
        box(s, hay, o, b=.06)
        for zz in (-.15, .15): box((s[0] + .005, .012, .012), mat('twine', (.6, .1, .05), .6), o, (0, 0, zz) if False else (0, zz * 1.2, s[2] + .004))
    elif it['kind'] == 'barrel':
        cyl(s[0], s[1], barrel, o)
        for zz in (-.6, 0, .6): cyl(s[0] + .008, .02, barrel, o, (0, 0, zz * s[1]))
    elif it['kind'] == 'concrete':
        box(s, mat('concrete', (.52, .51, .48), .9), o, b=.02)
        for zz in (.12, .26): box((s[0] + .004, s[1] + .004, .035), mat('ystripe', (.85, .62, .05), .6), o, (0, 0, zz))
    else:
        box(s, wood, o, b=.015)
        for ax in range(2):
            h = list(s); h[ax] = s[ax] + .006; h[1 - ax] = .03; box(h, mat('slat', (.32, .19, .08), .8), o)
    anim(o, [FR[f][i] for f in range(NF)])
cart = bpy.data.objects.new('cart', None); col0.objects.link(cart); cart.parent = tilt
CL, CW, CH, WR = P['CL'], P['CW'], P['CH'], P['WR']
box((CL, CW, .08), rust, cart, (0, 0, -CH + .08), b=.02)
for sx in (-1, 1): box((.05, CW, CH), rust, cart, (sx * (CL - .05), 0, 0), b=.02)
for sy in (-1, 1): box((CL, .05, CH), rust, cart, (0, sy * (CW - .05), 0), b=.02)
for k in range(5): box((.03, CW + .03, .04), mat('band', (.18, .07, .03), .6, .5), cart, (-CL + .2 + k * (2 * CL - .4) / 4, 0, CH - .15))
for k in range(26):   # ore load heaped above the rim
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rnd.uniform(.16, .28)); me = bpy.data.meshes.new('o'); bm.to_mesh(me); bm.free()
    x = rnd.uniform(-CL + .3, CL - .3); y = rnd.uniform(-CW + .25, CW - .25); hz = CH - .05 + .22 * (1 - (x / CL) ** 2) * (1 - (y / CW) ** 2)
    link(me, 'ore', ore, cart, (x, y, hz), (rnd.random() * 3, rnd.random() * 3, rnd.random() * 3))
wheels = []
for sx in (-1, 1):
    for sy in (-1, 1):
        w = bpy.data.objects.new('w', None); col0.objects.link(w); w.parent = cart; w.location = (sx * .75, sy * .45, -CH - WR + .02); wheels.append(w)
        cyl(WR, .05, steel, w, rot=(math.pi / 2, 0, 0)); cyl(WR + .03, .012, steel, w, (0, -sy * .05, 0), (math.pi / 2, 0, 0)); box((WR * .7, .056, .02), blk, w)
anim(cart, CA)
for f in range(NF):
    for w in wheels: w.rotation_euler = (0, CA[f][0] / WR, 0); w.keyframe_insert('rotation_euler', frame=f + 1)
for w in wheels: lin(w)
# track bed, rails, sleepers, edge, quarry
box(((XE + 60) / 2, 60, 2), dirt, tilt, ((XE - 60) / 2, 0, -2))
XR = P['RAMP0'] if P.get('RAMP0') is not None else XE
for y in (-.45, .45): box(((XR + 30) / 2, .035, .03), steel, tilt, ((XR - 30) / 2, y, .03 - .03))
for k in range(int((XE + 30) / .7)):
    x = -30 + k * .7 + .2
    if x < (P['RAMP0'] if P.get('RAMP0') is not None else XE) - .2: box((.1, .7, .03), sleeper, tilt, (x, 0, -.025))
box((.15, 60, 9), cliff, tilt, (XE + .15, 0, -9))
if P.get('SAND0') is not None:   # BARRIER V1: sand arrester bed, rails half-buried, low sand berms on both sides
    sa, sb = P['SAND0'], P['SAND1']; sand = noisy('sand', (.66, .42, .17), (.82, .60, .30), 6, .97, .5)
    box(((sb - sa) / 2, 3.2, .03), sand, tilt, ((sa + sb) / 2, 0, .0)); 
    for y in (-1.3, 1.3):
        po = bpy.data.objects.new('spost', None); col0.objects.link(po); po.parent = tilt; po.location = (sa - .2, y, 0)
        for k in range(4): cyl(.05, .1, red if k % 2 == 0 else wht, po, (0, 0, .1 + k * .2))
RP = P.get('RAMP0'); RH = 0.
if RP is not None:   # BARRIER V2: uphill gravel escape ramp (wedge) from RAMP0 up to the lip, red-white posts at its start
    RA = math.radians(P['RAMPA']); RH = (XE - RP) * math.tan(RA); grav = noisy('gravel', (.28, .26, .24), (.48, .45, .41), 25, .95, 1.2)
    bm = bmesh.new(); vs = [bm.verts.new(v) for v in ((RP, -3.2, -.001), (XE, -3.2, -.001), (XE, -3.2, RH), (RP, 3.2, -.001), (XE, 3.2, -.001), (XE, 3.2, RH))]
    for fc in ((0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (0, 2, 5, 3)): bm.faces.new([vs[i] for i in fc])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new('ramp'); bm.to_mesh(me); bm.free(); link(me, 'ramp', grav, tilt)
    for y in (-1.3, 1.3):
        po = bpy.data.objects.new('rpost', None); col0.objects.link(po); po.parent = tilt; po.location = (RP - .3, y, 0)
        for k in range(4): cyl(.05, .1, red if k % 2 == 0 else wht, po, (0, 0, .1 + k * .2))
box((400, 400, .5), noisy('qfloor', (.40, .36, .31), (.58, .53, .46), .4, .95, .5), tilt, (XE + 400.3, 0, -14.5))
box((3, 400, 7), cliff, tilt, (XE + 90, 0, -9))   # far quarry wall, top 2 m below the plateau
for y in (-1.3, 1.3, -2.4, 2.4):
    po = bpy.data.objects.new('post', None); col0.objects.link(po); po.parent = tilt; po.location = (XE - .3, y, RH - .3 * math.tan(math.radians(P['RAMPA'])) if RH else 0)
    for k in range(6): cyl(.06, .1, red if k % 2 == 0 else wht, po, (0, 0, .1 + k * .2))
for k in range(8):   # rocks for scale beside the track
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rnd.uniform(.3, .8)); me = bpy.data.meshes.new('r'); bm.to_mesh(me); bm.free()
    link(me, 'rock', cliff, tilt, (rnd.uniform(-10, XE - 3), rnd.choice((-1, 1)) * rnd.uniform(3.5, 9), 0), (rnd.random(), rnd.random(), rnd.random()))
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; nt = w.node_tree; sky = nt.nodes.new('ShaderNodeTexSky')
SE, SR = math.radians(30), math.radians(float(E('SUNR', 220)))
for ty in ('MULTIPLE_SCATTERING', 'NISHITA'):
    try: sky.sky_type = ty; break
    except Exception: pass
try: sky.sun_elevation = SE; sky.sun_rotation = SR; sky.sun_disc = False
except Exception as e: print('sky', e)
nt.links.new(sky.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = .25
sd = Vector((math.sin(SR) * math.cos(SE), math.cos(SR) * math.cos(SE), math.sin(SE)))
sl = bpy.data.lights.new('sun', 'SUN'); sl.energy = 5.; sl.angle = math.radians(1.5); sl.color = (1, .88, .72)
so = bpy.data.objects.new('sun', sl); col0.objects.link(so); so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = sd.to_track_quat('Z', 'Y')
cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); col0.objects.link(cam); sc.camera = cam; cam.rotation_mode = 'QUATERNION'; cd.clip_end = 500; cd.lens = float(E('LENS', 22))
F0, F1 = int(E('F0', 0)), int(E('F1', NF - 1)); sm = None
for f in range(F0, F1 + 1):
    sc.frame_set(f + 1); cx = CA[f][0]
    sm = cx if sm is None else sm + .35 * (cx - sm)
    pl = Vector((sm - float(E('CAMB', 4.)), -float(E('CAMS', 2.3)), float(E('CAMH', 1.7)))); tl = Vector((sm + float(E('LOOK', 6.)), .3, .2))
    if E('FOLLZ'):   # D94: camera follows the cart over the edge — stops at the lip, tilts down and tracks the falling cart
        cz = CA[f][2] - CA[0][2]; sz = cz if f == F0 or 'sz' not in dir() else sz + .5 * (cz - sz)
        pl = Vector((min(sm - float(E('CAMB', 4.)), XE - float(E('LIPB', 2.5))), -float(E('CAMS', 2.3)), float(E('CAMH', 1.7)) - .3 * min(0, sz)))
        tl = Vector((min(sm + float(E('LOOK', 6.)), CA[f][0] + (.5 if sz < -.3 else float(E('LOOK', 6.)))), .3, .2 + sz))
    if E('ESF') and f >= int(E('ESF')):   # BARRIER V1: swing to a side view of the lip for the ending
        b = min(1., (f - int(E('ESF'))) / 30.); b = b * b * (3 - 2 * b)
        pl = pl.lerp(Vector((XE - float(E('ESX', 1.2)), -float(E('ESY', 4.)), float(E('ESZ', 1.3)))), b); tl = tl.lerp(Vector((XE - float(E('ESTX', .4)), 0, .1 + float(E('ESTZ', 0)))), b)
    p = RT @ pl; t = RT @ tl
    cam.location = p; cam.rotation_quaternion = (t - p).to_track_quat('-Z', 'Y')
    sc.render.filepath = '%s/f%04d.jpg' % (OUT, f); bpy.ops.render.render(write_still=True)
