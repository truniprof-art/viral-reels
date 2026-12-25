# exp_giant renderer: plays domino_sim.py transforms in Blender Cycles (house look, D80): sky, hard sun, real materials, low moving camera.
# usage: python3 domino_render.py SIM.json OUTDIR  (env RX RY SAMPLES F0 F1 STEP)
import bpy, bmesh, math, sys, os, json, random
from mathutils import Vector, Quaternion, noise
SIM, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True); E = os.environ.get
S = json.load(open(SIM)); FR = S['frames']; SL = S['slabs']; N = len(SL); NF = len(FR); rnd = random.Random(7)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; col0 = sc.collection
sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = int(E('SAMPLES', 8)); c.use_denoising = True
c.use_adaptive_sampling = True; c.adaptive_threshold = .06; c.max_bounces = 4; c.diffuse_bounces = 2; c.glossy_bounces = 2
sc.render.use_persistent_data = True; sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Punchy'
except Exception: pass
sc.view_settings.exposure = float(E('EXPO', 0.))
sc.render.resolution_x, sc.render.resolution_y = int(E('RX', 432)), int(E('RY', 768)); sc.render.fps = 24
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 95
def mat(name, col, rough=.5, metal=0., coat=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .04; return m
def noisy(name, c1, c2, scale=3., rough=.85, bump=.3):
    m = mat(name, c1, rough); nt = m.node_tree; Nn = nt.nodes; L = nt.links; b = Nn['Principled BSDF']
    tc = Nn.new('ShaderNodeTexCoord'); nz = Nn.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 8
    cr = Nn.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .35; cr.color_ramp.elements[1].position = .7
    cr.color_ramp.elements[0].color = (*c1, 1); cr.color_ramp.elements[1].color = (*c2, 1); bp = Nn.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
    L.new(tc.outputs['Object'], nz.inputs['Vector']); L.new(nz.outputs[0], cr.inputs[0]); L.new(cr.outputs[0], b.inputs['Base Color']); L.new(nz.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal']); return m
lac = mat('lacquer', (.012, .012, .014), .18, 0, 1.); pipm = mat('pip', (.92, .90, .84), .35); brass = mat('brass', (.85, .62, .25), .25, 1.)
ground = noisy('concrete', (.42, .40, .37), (.56, .53, .49), 1.6, .9, .25); salt = noisy('flat', (.62, .52, .40), (.74, .64, .50), .08, .95, .1)
cone = mat('cone', (.95, .28, .02), .5); wht = mat('w', (.9, .9, .88), .5)
def link(me, name, m, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, me); col0.objects.link(o); o.location = loc; o.rotation_euler = rot
    if m: me.materials.append(m)
    if parent: o.parent = parent
    return o
def box(half, m, parent=None, loc=(0, 0, 0), b=0.):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2); bmesh.ops.scale(bm, vec=half, verts=bm.verts)
    if b: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=b, segments=3, affect='EDGES', profile=.6, clamp_overlap=True)
    me = bpy.data.meshes.new('b'); bm.to_mesh(me); bm.free(); o = link(me, 'b', m, parent, loc)
    for p in me.polygons: p.use_smooth = True
    return o
def cyl(r, h, m, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), v=20, r2=None):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=v, radius1=r, radius2=r if r2 is None else r2, depth=h)
    me = bpy.data.meshes.new('c'); bm.to_mesh(me); bm.free(); o = link(me, 'c', m, parent, loc, rot)
    for p in me.polygons: p.use_smooth = abs(p.normal.z) < .7
    return o
def fcurves(o):
    act = o.animation_data.action
    try: return act.fcurves
    except Exception: return act.layers[0].strips[0].channelbags[0].fcurves
PIPS = {0: [], 1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)], 4: [(-1, -1), (1, -1), (-1, 1), (1, 1)], 5: [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)], 6: [(-1, -1), (-1, 0), (-1, 1), (1, -1), (1, 0), (1, 1)]}
for i, s in enumerate(SL):
    o = bpy.data.objects.new('d%d' % i, None); col0.objects.link(o); o.rotation_mode = 'QUATERNION'
    t, w, h = s['t'] / 2, s['w'] / 2, s['h'] / 2
    box((t, w, h), lac, o, b=min(t, w) * .18)
    for face in (-1, 1):   # both broad faces: centre bar + pips (top half / bottom half)
        box((.004 * h, w * .78, h * .022), brass, o, (face * t, 0, 0)); cyl(w * .07, .01 * h, brass, o, (face * (t + .002 * h), 0, 0), (0, math.pi / 2, 0), 16)
        for half, n in ((1, rnd.randint(1, 6)), (-1, rnd.randint(1, 6))):
            for px, pz in PIPS[n]:
                cyl(w * .11, .014 * h, pipm, o, (face * (t - .003 * h), px * w * .48, half * h * .5 + pz * h * .24), (0, math.pi / 2, 0), 16)
    prev = None
    for f in range(NF):
        v = FR[f][i]; q = Quaternion(v[3:])
        if prev is not None and prev.dot(q) < 0: q.negate()
        prev = q; o.location = v[:3]; o.rotation_quaternion = q; o.keyframe_insert('location', frame=f + 1); o.keyframe_insert('rotation_quaternion', frame=f + 1)
    for fc in fcurves(o):
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
XL = SL[-1]['x']; HL = SL[-1]['h']
box((30, 6, .2), ground, None, (XL / 2, 0, -.2)); box((900, 900, .2), salt, None, (0, 0, -.42))
for k in range(-40, 80):   # expansion joints in the slab
    box((.006, 6, .004), mat('j%d' % (k % 2), (.25, .24, .22), .9), None, (k * 1.5, 0, 0))
for x, y in ((XL + 3.2, -2.2), (XL + 4.4, -2.6), (XL + 3.8, 2.4)):   # traffic cones (0.7 m) for scale
    cyl(.18, .7, cone, None, (x, y, .35), r2=.03, v=24); cyl(.16, .1, wht, None, (x, y, .38), r2=.13, v=24); box((.22, .22, .02), cone, None, (x, y, .02))
for i in range(60):   # distant rocks on the flat
    a = rnd.uniform(0, 2 * math.pi); R = rnd.uniform(160, 300); r = rnd.uniform(8, 30)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
    for v in bm.verts: v.co *= 1 + .4 * noise.noise(v.co / r * 1.3 + Vector((i, 0, 0))); v.co.z *= .5
    me = bpy.data.meshes.new('r'); bm.to_mesh(me); bm.free(); link(me, 'r', noisy('rk%d' % i, (.40, .22, .12), (.58, .36, .2), .3), None, (R * math.cos(a), R * math.sin(a), -2))
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; nt = w.node_tree; sky = nt.nodes.new('ShaderNodeTexSky')
SE, SR = math.radians(30), math.radians(float(E('SUNR', 210)))
for ty in ('MULTIPLE_SCATTERING', 'NISHITA'):
    try: sky.sky_type = ty; break
    except Exception: pass
try: sky.sun_elevation = SE; sky.sun_rotation = SR; sky.sun_disc = False
except Exception as e: print('sky', e)
nt.links.new(sky.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = float(E('SKY', .25))
sd = Vector((math.sin(SR) * math.cos(SE), math.cos(SR) * math.cos(SE), math.sin(SE)))
sl = bpy.data.lights.new('sun', 'SUN'); sl.energy = float(E('SUN', 5.)); sl.angle = math.radians(1.5); sl.color = (1, .88, .72)
so = bpy.data.objects.new('sun', sl); col0.objects.link(so); so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = sd.to_track_quat('Z', 'Y')
cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); col0.objects.link(cam); sc.camera = cam; cam.rotation_mode = 'QUATERNION'; cd.clip_end = 2000; cd.lens = 24
cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.8
fall = S['fall']
def front(f):   # index (float) of the slab the wave is on at frame f
    t = f / 24; k = 0
    for i in range(N):
        if fall[i] is not None and fall[i] <= t: k = i
    if k + 1 < N and fall[k + 1] is not None: return k + (t - fall[k]) / (fall[k + 1] - fall[k])
    return k + min(1., (t - fall[k]) / 1.2)
def lerp(a, b, u): return a + (b - a) * u
def camat(f):
    u = min(N - 1.001, front(f)); k = int(u); fr = u - k; k1 = min(N - 1, k + 1)
    h = math.exp(lerp(math.log(SL[k]['h']), math.log(SL[k1]['h']), fr)); x = lerp(SL[k]['x'], SL[k1]['x'], fr)
    tgt = Vector((x + 2.6 * h, 0, .75 * h)); pos = Vector((x - 2.0 * h, -2.4 * h, .7 * h))
    return pos, tgt, h
mem = []
for f in range(NF + 30):
    ff = min(f, NF - 1); p, t, h = camat(ff); mem.append((p, t, h))
def smooth(f, n=6):
    idx = [max(0, min(len(mem) - 1, f + k)) for k in range(-n, n + 1)]
    return (sum((mem[i][0] for i in idx), Vector()) / len(idx), sum((mem[i][1] for i in idx), Vector()) / len(idx), sum(mem[i][2] for i in idx) / len(idx))
F0, F1, STEP = int(E('F0', 0)), int(E('F1', NF - 1)), int(E('STEP', 1))
for f in range(F0, F1 + 1, STEP):
    sc.frame_set(f + 1); p, t, h = smooth(f)
    p = p + Vector((0, 0, .02))
    cam.location = p; cam.rotation_quaternion = (t - p).to_track_quat('-Z', 'Y'); cd.dof.focus_distance = (t - p).length * .8
    sc.render.filepath = '%s/f%04d.jpg' % (OUT, f); bpy.ops.render.render(write_still=True)
