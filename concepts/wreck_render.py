# exp_wreck renderer: plays wreck_sim.py's transforms in Blender (Cycles). Desert proving ground, detailed pickup, multi-camera edit.
# usage: python3 wreck_render.py SIM.json OUTDIR   (env RX RY SAMPLES F0 F1 STEP FRAMES)
import bpy, bmesh, math, sys, os, json, random
from mathutils import Vector, Quaternion, Matrix, noise
SIM, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
S = json.load(open(SIM)); FR = S['frames']; NAMES = S['names']; IX = {n: i for i, n in enumerate(NAMES)}
E = os.environ.get; NF = min(len(FR), int(E('NF', 330))); rnd = random.Random(4)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = int(E('SAMPLES', 12)); c.use_denoising = True
c.use_adaptive_sampling = True; c.adaptive_threshold = .05; c.max_bounces = 4; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.transparent_max_bounces = 10; c.caustics_reflective = c.caustics_refractive = False
sc.render.use_persistent_data = True
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Punchy'
except Exception: pass
sc.view_settings.exposure = float(E('EXPO', .1))
sc.render.resolution_x, sc.render.resolution_y = int(E('RX', 540)), int(E('RY', 960)); sc.render.fps = 24
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 96
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .38; sc.render.motion_blur_position = 'START'
col0 = sc.collection
def mat(name, col, rough=.5, metal=0., coat=0., emit=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .05
    if emit: b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    return m
def noisy(name, c1, c2, scale=3., rough=.85, bump=.3, detail=6., stretch=(1, 1, 1), obj=True):
    m = mat(name, c1, rough); nt = m.node_tree; N = nt.nodes; L = nt.links; b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = detail
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .35; cr.color_ramp.elements[1].position = .68
    cr.color_ramp.elements[0].color = (*c1, 1); cr.color_ramp.elements[1].color = (*c2, 1)
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
    L.new(tc.outputs['Object' if obj else 'Generated'], mp.inputs[0]); L.new(mp.outputs[0], nz.inputs['Vector']); L.new(nz.outputs[0], cr.inputs[0])
    L.new(cr.outputs[0], b.inputs['Base Color']); L.new(nz.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal']); return m
def stripes(name, c1, c2, scale, axis='DIAGONAL', rough=.55):
    m = mat(name, c1, rough); nt = m.node_tree; N = nt.nodes; L = nt.links
    tc = N.new('ShaderNodeTexCoord'); wv = N.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = scale; wv.bands_direction = axis
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.interpolation = 'CONSTANT'; cr.color_ramp.elements[1].position = .5
    cr.color_ramp.elements[0].color = (*c1, 1); cr.color_ramp.elements[1].color = (*c2, 1)
    L.new(tc.outputs['Object'], wv.inputs['Vector']); L.new(wv.outputs[0], cr.inputs[0]); L.new(cr.outputs[0], N['Principled BSDF'].inputs['Base Color']); return m
paint = mat('paint', (.78, .10, .015), .28, .15, 1.); white = mat('white', (.85, .85, .82), .4, 0, .6); black = mat('black', (.012, .012, .014), .45); dark = mat('dark', (.03, .03, .035), .7)
glassm = mat('win', (.01, .014, .02), .04, 0, 1.); steel = mat('steel', (.55, .56, .58), .28, 1.); chrome = mat('chrome', (.9, .9, .92), .08, 1.); rubber = mat('rubber', (.018, .018, .019), .85)
lamp = mat('lamp', (1., .93, .75), .3, emit=14); tail = mat('tail', (.9, .02, .01), .3, emit=4); engine = mat('engine', (.22, .22, .24), .4, .8); amber = mat('amber', (1., .45, .05), .3, emit=5)
wood = [noisy('wood%d' % i, a, b, 5, .75, .35, stretch=(1, .25, 4)) for i, (a, b) in enumerate([((.42, .23, .09), (.62, .38, .17)), ((.34, .18, .07), (.52, .30, .13)), ((.55, .36, .18), (.70, .48, .26))])]
bark = noisy('bark', (.10, .055, .03), (.30, .18, .10), 5, .9, .8, stretch=(3, .5, 3)); cut = mat('cut', (.62, .42, .22), .8)
drum = [mat('dr%d' % i, c_, .35, .3, .4) for i, c_ in enumerate([(.70, .03, .02), (.03, .16, .55), (.85, .48, .02)])]
haz = stripes('haz', (.92, .60, .02), (.02, .02, .02), .55); kerbm = stripes('kerb', (.85, .85, .82), (.70, .03, .02), .5, 'Y'); plate = noisy('plate', (.28, .29, .31), (.42, .42, .43), 6, .45, .1)
sand = noisy('sand', (.50, .27, .13), (.66, .40, .22), .35, .95, .5, 10); track = noisy('track', (.32, .185, .105), (.45, .28, .165), .9, .95, .6, 10, (.25, 2.2, 1)); rockm = noisy('rock', (.36, .15, .07), (.58, .30, .16), .5, .95, 1., 8, (.35, .35, 2.6))
bush = noisy('bush', (.10, .13, .035), (.24, .25, .09), 6, .95, .8)
gt = bpy.data.materials.new('gt'); gt.use_nodes = True; n_ = gt.node_tree.nodes; l_ = gt.node_tree.links; mx = n_.new('ShaderNodeMixShader'); tr = n_.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (.80, .95, .93, 1)
pb = n_['Principled BSDF']; pb.inputs['Base Color'].default_value = (.35, .75, .72, 1); pb.inputs['Roughness'].default_value = .05; mx.inputs[0].default_value = .42
l_.new(tr.outputs[0], mx.inputs[1]); l_.new(pb.outputs[0], mx.inputs[2]); l_.new(mx.outputs[0], n_['Material Output'].inputs[0])

def link(me, name, m, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), smooth=False):
    o = bpy.data.objects.new(name, me); col0.objects.link(o); o.location = loc; o.rotation_euler = rot
    if m: me.materials.clear(); me.materials.append(m)
    if parent: o.parent = parent
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return o
def bev(bm, w, seg=2):
    if w: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=w, segments=seg, affect='EDGES', profile=.6, clamp_overlap=True)
def box(half, m, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), b=.02, name='b'):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2); bmesh.ops.scale(bm, vec=half, verts=bm.verts); bev(bm, min(b, min(half) * .9))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return link(me, name, m, parent, loc, rot, True if b > .03 else False)
def cyl(r, h, m, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), v=28, r2=None, b=0., name='c'):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=v, radius1=r, radius2=r if r2 is None else r2, depth=h); 
    if b: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-5], offset=b, segments=3, affect='EDGES')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = link(me, name, m, parent, loc, rot)
    for p in me.polygons: p.use_smooth = abs(p.normal.z) < .7
    return o
def prof(pts, hw, m, parent=None, loc=(0, 0, 0), b=.03, taper=None, name='p'):   # side profile (x,z) extruded over y in [-hw, hw]
    bm = bmesh.new(); A = [bm.verts.new((x, -hw + (taper(z) if taper else 0), z)) for x, z in pts]; B = [bm.verts.new((x, hw - (taper(z) if taper else 0), z)) for x, z in pts]
    bm.faces.new(A); bm.faces.new(B[::-1]); n = len(pts)
    for i in range(n): bm.faces.new((A[i], B[i], B[(i + 1) % n], A[(i + 1) % n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bev(bm, b); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return link(me, name, m, parent, loc, smooth=False)
FONT = bpy.data.fonts.load('/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf')
def text(s, size, m, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = s; cu.size = size; cu.font = FONT; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = .004
    o = bpy.data.objects.new('t', cu); col0.objects.link(o); o.data.materials.append(m); o.location = loc; o.rotation_euler = rot; o.parent = parent; return o
def empty(n): o = bpy.data.objects.new(n, None); col0.objects.link(o); o.rotation_mode = 'QUATERNION'; return o
def fcurves(o):
    act = o.animation_data.action
    try: return act.fcurves
    except Exception: return act.layers[0].strips[0].channelbags[0].fcurves
def animate(o, name):
    i = IX[name]; o.rotation_mode = 'QUATERNION'; last = None; prev = None
    for f in range(NF):
        v = FR[f][i]; 
        if last is not None and f < NF - 1 and v == last and FR[f + 1][i] == v: continue
        q = Quaternion(v[3:]); 
        if prev is not None and prev.dot(q) < 0: q.negate()
        prev = q; o.location = v[:3]; o.rotation_quaternion = q
        o.keyframe_insert('location', frame=f + 1); o.keyframe_insert('rotation_quaternion', frame=f + 1); last = v
    for fc in fcurves(o):
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
R90 = math.pi / 2
# ---------------- truck ----------------
T = empty('chassis')
box((2.15, .52, .10), dark, T, (0, 0, -.22)); 
prof([(-2.28, -.16), (-2.30, .10), (-2.30, .20), (-.60, .20), (-.60, .42), (.88, .42), (.88, .20), (2.18, .20), (2.26, .10), (2.24, -.16), (2.0, -.20), (-2.05, -.20)], .86, paint, T, b=.03)
for y in (-.80, .80):
    prof([(-2.30, .18), (-2.30, .50), (-.62, .50), (-.62, .18)], .055, paint, T, (0, y, 0)); prof([(.86, .18), (.86, .44), (2.10, .38), (2.24, .30), (2.24, .18)], .05, paint, T, (0, y, 0))
box((.82, .74, .02), dark, T, (-1.46, 0, .215))
box((.40, .30, .13), engine, T, (1.50, 0, .30), b=.04); [cyl(.045, .5, chrome, T, (1.5, y, .43), (0, R90, 0), 12) for y in (-.17, .17)]; box((.16, .16, .05), black, T, (1.5, 0, .46)); box((.16, .5, .14), dark, T, (2.02, 0, .28))
tp = lambda z: max(0, z - .5) * .17
prof([(-.62, .40), (-.56, 1.14), (-.46, 1.22), (.28, 1.22), (.40, 1.15), (.86, .52), (.88, .40)], .82, paint, T, b=.035, taper=tp)
prof([(.425, 1.09), (.475, 1.09), (.86, .565), (.81, .565)], .70, glassm, T, (.012, 0, 0), b=.004, taper=tp)
prof([(-.612, .62), (-.575, 1.08), (-.56, 1.08), (-.59, .62)], .66, glassm, T, (-.012, 0, 0), b=.003, taper=tp)
for s in (-1, 1):
    bm = bmesh.new(); vs = [bm.verts.new((x, s * (.826 - tp(z)), z)) for x, z in [(-.46, .60), (-.42, 1.10), (.30, 1.10), (.68, .60)]]; bm.faces.new(vs); me = bpy.data.meshes.new('sw'); bm.to_mesh(me); bm.free(); link(me, 'sw', glassm, T)
    box((.46, .012, .30), dark, T, (.10, s * .862, .16), b=0)      # dark opening behind the door
    box((.03, .10, .07), black, T, (.62, s * .92, .66), b=.02)     # mirror
    box((.035, .17, .085), lamp, T, (2.245, s * .56, .17), b=.02); box((.02, .22, .11), black, T, (2.225, s * .56, .17), b=.02); box((.02, .08, .11), tail, T, (-2.31, s * .74, .30), b=.01)
    cyl(.045, 1.45, black, T, (-.70, s * .66, .88 - .03), v=12)
box((.03, .32, .13), black, T, (2.24, 0, .14)); [box((.012, .30, .012), chrome, T, (2.275, 0, .06 + i * .055), b=0) for i in range(4)]
cyl(.045, 1.36, black, T, (-.70, 0, 1.56 - .02), (R90, 0, 0), 12)
animate(T, 'chassis')
P = S['parts']
def part(n): o = empty(n); animate(o, n); return o
o = part('bumper_f'); box((.09, .98, .11), steel, o, (.02, 0, -.04), b=.04); [cyl(.035, .46, steel, o, (.07, y, .20), v=12) for y in (-.38, .38)]; cyl(.035, .84, steel, o, (.07, 0, .42), (R90, 0, 0), 12); [cyl(.075, .05, amber, o, (.12, y, -.04), (0, R90, 0), 16) for y in (-.7, .7)]
o = part('bumper_r'); box((.09, .95, .10), steel, o, b=.04); box((.02, .20, .07), white, o, (-.09, 0, 0), b=0)
o = part('hood'); prof([(-.68, -.05), (-.68, .05), (.40, .035), (.66, -.02), (.68, -.09), (.62, -.10)], .80, paint, o, b=.02); [box((.62, .10, .004), black, o, (-.05, y, .046), (0, .012, 0), b=0) for y in (-.2, .2)]; prof([(-.25, .03), (.22, .14), (.27, .12), (.27, .02)], .20, black, o, b=.01)
for n, s in (('door_l', 1), ('door_r', -1)):
    o = part(n); box((.50, .035, .30), paint, o, (0, -s * .03, -.05), b=.025); cyl(.20, .008, white, o, (0, s * .012, -.04), (R90, 0, 0), 32); text('07', .24, black, o, (0, s * .018, -.04), (R90, 0, math.pi if s > 0 else 0)); box((.06, .012, .015), black, o, (-.38, s * .012, .14), b=0)
o = part('lightbar'); box((.07, .72, .035), black, o, (-.03, 0, -.05)); [(cyl(.085, .10, black, o, (0, y, .02), (0, R90, 0), 18), cyl(.07, .02, lamp, o, (.055, y, .02), (0, R90, 0), 18)) for y in (-.56, -.28, 0, .28, .56)]
o = part('tailgate'); box((.04, .76, .19), paint, o, b=.02); text('WRECK 07', .17, white, o, (-.045, 0, 0), (R90, 0, -R90))
for n in ('fender_fl', 'fender_fr', 'fender_rl', 'fender_rr'):
    o = part(n); bm = bmesh.new(); K = 14; rows = []
    for i in range(K + 1):
        a = math.radians(14 + 152 * i / K); rows.append([bm.verts.new((r * math.cos(a), y, r * math.sin(a) - .72)) for r, y in ((.80, -.17), (.84, -.17), (.84, .17), (.80, .17))])
    for i in range(K):
        for j in range(4): bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][(j + 1) % 4], rows[i][(j + 1) % 4]))
    bm.faces.new(rows[0]); bm.faces.new(rows[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('fd'); bm.to_mesh(me); bm.free(); link(me, 'fd', black, o)
def wheel(o, r, w, rimr, axis='y'):
    rot = (R90, 0, 0) if axis == 'y' else (0, 0, 0); g = empty('wg'); g.parent = o; g.rotation_mode = 'XYZ'; g.rotation_euler = rot
    cyl(r * .95, w * 2, rubber, g, v=40, b=.06)
    bm = bmesh.new()
    for i in range(22):
        for s in (-1, 1):
            a = 2 * math.pi * (i + (.5 if s > 0 else 0)) / 22; M = Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((r * .955, 0, s * w * .52)) @ Matrix.Rotation(s * .35, 4, 'X')
            res = bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(.075, .085, w * .92), verts=res['verts']); bmesh.ops.transform(bm, matrix=M, verts=res['verts'])
    me = bpy.data.meshes.new('lug'); bm.to_mesh(me); bm.free(); link(me, 'lug', rubber, g)
    for s in (-1, 1):
        cyl(rimr, .02, dark, g, (0, 0, s * (w - .01)), v=28); cyl(rimr * .30, .05, chrome, g, (0, 0, s * (w + .01)), v=18)
        for i in range(6): a = i * math.pi / 3; box((rimr * .42, .045, .02), steel, g, (math.cos(a) * rimr * .55, math.sin(a) * rimr * .55, s * (w + .005)), (0, 0, a), b=.012)
        bm = bmesh.new(); M_ = 32; ring = [[bm.verts.new((rr * math.cos(2 * math.pi * i / M_), rr * math.sin(2 * math.pi * i / M_), s * (w + z))) for i in range(M_)] for rr, z in ((rimr * .90, .012), (rimr * 1.0, .03), (rimr * 1.08, .0))]
        for k in range(2):
            for i in range(M_): bm.faces.new((ring[k][i], ring[k][(i + 1) % M_], ring[k + 1][(i + 1) % M_], ring[k + 1][i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('rg'); bm.to_mesh(me); bm.free(); link(me, 'rg', steel, g)
o = part('spare'); wheel(o, .42, .13, .22, 'z')
for n in ('stack_l', 'stack_r'): o = part(n); cyl(.065, 1.15, chrome, o, (0, 0, -.05), v=18); cyl(.075, .5, steel, o, (0, 0, -.25), v=18); cyl(.06, .18, chrome, o, (-.045, 0, .57), (0, -.6, 0), 18)
for n in ('fl', 'fr', 'rl', 'rr'): o = empty('wh_' + n); animate(o, 'wh_' + n); wheel(o, S['wr'], .23, .33)
# ---------------- props ----------------
cars = [(.70, .62, .45), (.05, .22, .45), (.10, .32, .16)]
for i, p in enumerate(S['props']):
    k = p['kind']; h = p['half']; o = empty(p['name']); animate(o, p['name'])
    if k == 'plank': box((h[0], h[1], h[2]), wood[i % 3], o, b=.008)
    elif k == 'glass': box(h, gt, o, b=0)
    elif k == 'drum': m = drum[i % 3]; cyl(h[0] - .012, h[2] * 2, m, o, v=26); [cyl(h[0], .035, m, o, (0, 0, z), v=26) for z in (-.43, -.15, .15, .43)]; cyl(h[0] * .85, .01, steel, o, (0, 0, .446), v=26)
    elif k == 'car':
        m = mat('car%d' % i, cars[i % 3], .4, .1, .7); prof([(-2.05, -.20), (-2.05, .22), (-1.25, .34), (1.05, .34), (2.0, .16), (2.05, -.20), (1.9, -.30), (-1.95, -.30)], .86, m, o, b=.05)
        tq = lambda z: max(0, z - .34) * .32; prof([(-1.30, .30), (-.95, .84), (.35, .84), (1.05, .30)], .78, m, o, b=.03, taper=tq); prof([(-1.12, .40), (-.86, .77), (.28, .77), (.78, .40)], .79, glassm, o, b=.005, taper=tq)
        for x in (-1.3, 1.3): cyl(.33, 1.70, rubber, o, (x, 0, -.30), (R90, 0, 0), 28, b=.04); cyl(.19, 1.74, steel, o, (x, 0, -.30), (R90, 0, 0), 20)
        for y in (-.6, .6): box((.02, .16, .06), lamp if 0 else white, o, (2.03, y, .06), b=.01); box((.02, .16, .05), tail, o, (-2.06, y, .08), b=.01)
    elif k == 'ram':
        cyl(.42, 2.6, bark, o, (0, 0, -5.6), (R90, 0, 0), 26); [cyl(.40, .02, cut, o, (0, s * 1.31, -5.6), (R90, 0, 0), 26) for s in (-1, 1)]; [cyl(.445, .14, steel, o, (0, y, -5.6), (R90, 0, 0), 26) for y in (-.95, 0, .95)]
        for y in (-.95, .95): cyl(.035, math.hypot(5.2, y), steel, o, (0, y / 2, -2.6), (math.atan2(y, 5.2), 0, 0), 8)
for s in S['statics']:
    k = s['kind']; h = s['half']; rot = [math.radians(a) for a in s['euler']]
    if k == 'ramp':
        g = box((h[0], h[1], .05), plate, None, s['pos'], rot, b=.01); [box((h[0], .06, .10), haz, None, (s['pos'][0], y, s['pos'][2]), rot, b=.01) for y in (-h[1], h[1])]
        x0 = s['pos'][0]; top = s['pos'][2]
        for fx in (.35, .75, .97):
            xx = x0 + h[0] * math.cos(rot[1]) * (2 * fx - 1); zz = top - math.sin(rot[1]) * h[0] * (2 * fx - 1) - .08
            for y in (-h[1] + .1, h[1] - .1): box((.06, .06, zz / 2), steel, None, (xx, y, zz / 2), b=0)
    elif k == 'kerb': box(h, kerbm, None, s['pos'], rot, b=.05)
    elif k == 'gantry': box(h, steel if h[2] > 1 else haz, None, s['pos'], rot, b=.02)
    elif k == 'beam': box(h, haz, None, s['pos'], rot, b=.02)
    elif k == 'log': cyl(h[0], h[2] * 2, bark, None, s['pos'], rot, 24)
# ---------------- world ----------------
G0, G1 = S['gap']
def ground(x0, x1):
    box(((x1 - x0) / 2, 90, 6), sand, None, ((x0 + x1) / 2, 0, -6.02), b=0); box(((x1 - x0) / 2 - .06, 4.6, 6), track, None, ((x0 + x1) / 2, 0, -6.0), b=0)
ground(-160, G0); ground(G1, 420); box((40, 90, .5), sand, None, ((G0 + G1) / 2, 0, -7.52), b=0)
def rock(x, y, z, r, sq=1., m=rockm, seed=0, det=2):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=det, radius=r)
    for v in bm.verts: d = noise.noise(v.co / r * 1.3 + Vector((seed * 7.3, seed, 0))); v.co *= 1 + .42 * d; v.co.z *= sq
    me = bpy.data.meshes.new('rk'); bm.to_mesh(me); bm.free(); return link(me, 'rk', m, None, (x, y, z), (0, 0, seed))
for x, s in ((G0, -1), (G1, 1)):   # jagged canyon rims
    for i in range(46):
        y = -46 + i * 2.05
        if abs(y) > 3.3: rock(x + s * rnd.uniform(.2, .9), y, rnd.uniform(-1.1, -.5), rnd.uniform(1.1, 1.8), 1., rockm, i + (50 if s > 0 else 0))
        rock(x + s * .9, y, -4.2, 2.1, 1.7, rockm, i + 9)
for i in range(64):   # mesas and hills on the horizon
    a = 2 * math.pi * i / 64; R_ = rnd.uniform(230, 330); r = rnd.uniform(22, 46); rock(110 + R_ * math.cos(a), R_ * math.sin(a), -6, r, rnd.uniform(.5, 1.1), rockm, i, 3)
for i in range(260):  # stones and bushes beside the track (parallax)
    x = rnd.uniform(-30, 240); y = rnd.choice((-1, 1)) * (5.4 + rnd.random() ** 2 * 40)
    if G0 - 2 < x < G1 + 2 or (y < 0 and y > -14 and (38 < x < 68 or 134 < x < 166)): continue
    if rnd.random() < .5: rock(x, y, 0, rnd.uniform(.12, .55), .7, rockm, i, 1)
    else: [rock(x + rnd.uniform(-.4, .4), y + rnd.uniform(-.4, .4), .15, rnd.uniform(.25, .55), .8, bush, i + q, 2) for q in range(3)]
for i in range(-3, 27):   # marker posts + tyre stacks
    x = i * 8.0
    if G0 - 3 < x < G1 + 3: continue
    for y in (-4.9, 4.9):
        if y < 0 and (38 < x < 68 or 134 < x < 166): continue
        cyl(.05, 1.5, white, None, (x, y, .75), v=10); box((.02, .22, .14), drum[0] if i % 2 else drum[2], None, (x, y, 1.38), b=0)
        if i % 3 == 0 and y > 0: [cyl(.40, .24, rubber, None, (x + 2.5, 5.6, .12 + q * .25), v=22, b=.07) for q in range(4)]
for y in (-2.25, 2.25): box((.07, .07, .85), steel, None, (10.12, y, .85), b=.01)      # barricade frame
box((.07, 2.3, .07), haz, None, (10.12, 0, .06), b=.01)
for y in (-2.35, 2.35): box((.08, .08, 1.75), steel, None, (94, y, 1.75), b=.01)
box((.08, 2.4, .08), haz, None, (94, 0, 3.5), b=.01)
FX = S['finx']
for y in (-4.4, 4.4): box((.2, .2, 2.9), steel, None, (FX, y, 2.9))
box((.12, 4.6, .55), white, None, (FX, 0, 5.4)); text('FINISH', .9, black, None, (FX - .14, 0, 5.4), (R90, 0, -R90)); [box((.02, .275, .14), black, None, (FX - .13, -4.3 + q * 1.1 + (.55 if z else 0), 4.97 if z else 5.83), b=0) for q in range(8) for z in (0, 1)]
# dust: soft camera-facing cards, lit and occluded like real objects
dm = bpy.data.materials.new('dust'); dm.use_nodes = True; N = dm.node_tree.nodes; L = dm.node_tree.links; N.clear()
out = N.new('ShaderNodeOutputMaterial'); mix = N.new('ShaderNodeMixShader'); tb = N.new('ShaderNodeBsdfTransparent'); em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = .75
tc = N.new('ShaderNodeTexCoord'); gr = N.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'; oi = N.new('ShaderNodeObjectInfo'); nz = N.new('ShaderNodeTexNoise'); nz.noise_dimensions = '4D'; nz.inputs['Scale'].default_value = 2.6; nz.inputs['Detail'].default_value = 3
m1 = N.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; m2 = N.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; m3 = N.new('ShaderNodeMath'); m3.operation = 'MULTIPLY'; m3.inputs[1].default_value = 2.4; m3.use_clamp = True; wm = N.new('ShaderNodeMath'); wm.operation = 'MULTIPLY'; wm.inputs[1].default_value = 40
L.new(tc.outputs['Object'], gr.inputs[0]); L.new(tc.outputs['Object'], nz.inputs['Vector']); L.new(oi.outputs['Random'], wm.inputs[0]); L.new(wm.outputs[0], nz.inputs['W']); L.new(gr.outputs[0], m1.inputs[0]); L.new(nz.outputs[0], m1.inputs[1]); L.new(m1.outputs[0], m3.inputs[0]); L.new(m3.outputs[0], m2.inputs[0]); L.new(oi.outputs['Alpha'], m2.inputs[1]); L.new(oi.outputs['Color'], em.inputs[0])
L.new(m2.outputs[0], mix.inputs[0]); L.new(tb.outputs[0], mix.inputs[1]); L.new(em.outputs[0], mix.inputs[2]); L.new(mix.outputs[0], out.inputs[0])
puffs = []   # (birth, x,y,z, vx,vy,vz, size, alpha)
def W(f, n): return FR[max(0, min(f, NF - 1))][IX[n]]
for f in range(-14, NF):
    for n in ('rl', 'rr') if f % 2 else ('fl', 'fr'):
        q = W(f, 'wh_' + n); q1 = W(f + 1, 'wh_' + n); vx = (q1[0] - q[0]) * 24
        x = q[0] + (f * 17 / 24 if f < 0 else 0)
        if q[2] < S['wr'] + .12 and (G0 > q[0] or q[0] > G1) and vx > 3: puffs.append((f, x - .5, q[1], .30, vx * .22, rnd.uniform(-.5, .5), rnd.uniform(.4, 1.0), rnd.uniform(.6, 1.05), .42))
hl = next((l[0] for l in S['lost'] if l[1] == 'hood'), 99)
for f in range(int(hl * 24) + 1, NF):   # engine smoke once the hood is gone
    q = W(f, 'chassis'); q1 = W(f + 1, 'chassis'); Rm = Quaternion(q[3:]) @ Vector((1.5, 0, .45)); vx = (q1[0] - q[0]) * 24
    puffs.append((f, q[0] + Rm.x, q[1] + Rm.y, q[2] + Rm.z, vx * .45, rnd.uniform(-.3, .3), rnd.uniform(1.0, 2.0), rnd.uniform(.32, .5), -.55))
for t0, x, z, k in ((.44, 10, 1.2, 7), (5.98, 94, 1.0, 3), (7.05, 109, 1.3, 5), (7.52, 117, 1.3, 6)):
    for q in range(k): puffs.append((int(t0 * 24), x, rnd.uniform(-1.5, 1.5), rnd.uniform(.4, z + .8), rnd.uniform(1, 7), rnd.uniform(-1.5, 1.5), rnd.uniform(.3, 1.5), rnd.uniform(.8, 1.4), .34))
prevz = None
for f in range(1, NF):   # landing bursts
    a, b = W(f - 1, 'wh_rl'), W(f, 'wh_rl')
    if a[2] > S['wr'] + .35 and b[2] <= S['wr'] + .35 and b[0] < G0:
        for q in range(9): puffs.append((f, b[0] + rnd.uniform(0, 3), rnd.uniform(-2, 2), .4, rnd.uniform(2, 9), rnd.uniform(-2.5, 2.5), rnd.uniform(.5, 1.8), rnd.uniform(.9, 1.5), .42))
# ---------------- light + cameras ----------------
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; nt = w.node_tree; sky = nt.nodes.new('ShaderNodeTexSky')
SE, SR = math.radians(33), math.radians(float(E('SUNR', 160)))
for ty in ('MULTIPLE_SCATTERING', 'NISHITA', 'SINGLE_SCATTERING'):
    try: sky.sky_type = ty; break
    except Exception: pass
try: sky.sun_elevation = SE; sky.sun_rotation = SR; sky.sun_disc = False
except Exception as e: print('sky', e)
nt.links.new(sky.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = float(E('SKY', .22))
sd = Vector((math.sin(SR) * math.cos(SE), math.cos(SR) * math.cos(SE), math.sin(SE)))
sl = bpy.data.lights.new('sun', 'SUN'); sl.energy = float(E('SUN', 5.5)); sl.angle = math.radians(1.2); sl.color = (1, .86, .68); so = bpy.data.objects.new('sun', sl); col0.objects.link(so); so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = sd.to_track_quat('Z', 'Y')
cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); col0.objects.link(cam); sc.camera = cam; cam.rotation_mode = 'QUATERNION'; cd.clip_end = 1500
def sm(f, n=5):
    fs = [max(0, min(NF - 1, f + k)) for k in range(-n, n + 1)]; return Vector([sum(FR[k][0][a] for k in fs) / len(fs) for a in range(3)])
CUTS = [float(v) for v in E('CUTS', '0,0.875,2.55,4.5,5.55,6.65,8.2,9.15,11.2,12.71').split(',')]
def shot(f):
    t = f / 24; k = sum(t >= c_ - 1e-6 for c_ in CUTS) - 1; p = sm(f); u = Vector(FR[f][0][:3]); dt_ = t - CUTS[k]
    if k == 0: return Vector((14.9, -2.35, 1.45)), Vector((min(u.x + 1.5, 11.5), .05, 1.25)), 26, k          # truck bursts through the boards at the lens
    if k == 1: return p + Vector((-6.2 + dt_ * .8, -3.0, 2.4)), p + Vector((4.2, .2, .1)), 22, k               # chase: kerbs, ramp ahead
    if k == 2: return Vector((p.x + 2.2 - dt_ * 1.2, -9.6, .75)), Vector((p.x + .6, 0, .75 * p.z + .75)), 26, k   # low side: the jump
    if k == 3: return Vector((84.6, 3.3, 1.5)), Vector((min(u.x + 1.5, 79), .1, 1.25)), 22, k               # drums at the lens
    if k == 4: return Vector((102.5, -2.7, 1.05)), Vector((min(u.x + 2, 98), 0, 1.35)), 23, k              # glass wall at the lens
    if k == 5: return p + Vector((-7.8 + dt_ * .6, 1.5, 3.5)), p + Vector((4.2, 0, .5)), 20, k                  # chase between the battering logs
    if k == 6: return p + Vector((8.6 - dt_ * 1.5, -4.3, 1.5)), p + Vector((-.2, 0, .5)), 24, k            # front quarter: the beam
    if k == 7: return Vector((p.x + 2.4, -8.0, 1.1)), Vector((p.x + .3, 0, .9)), 25, k                      # low side: buried logs
    if k == 8: return Vector((184.2, 1.3, 1.5)), Vector((min(u.x + 1, 181), u.y * .8, max(u.z, 0) * .8 + .5)), 24, k   # far rim: the truck flies at the lens
    return Vector((172.0, -4.5, 3.6)), Vector((p.x, p.y, p.z + .2)), 27, k                                    # it slides off the rim and drops
hits = S['hits']; amp = 0.; meta = []
from bpy_extras.object_utils import world_to_camera_view
pool = []; NP = 130
for i in range(NP):
    me = bpy.data.meshes.new('pf'); me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)]); o = link(me, 'pf', dm); o.rotation_mode = 'QUATERNION'; o.visible_shadow = False; o.visible_glossy = o.visible_diffuse = False; pool.append(o)
def setcam(f):
    global amp
    a, b, lens, k = shot(f); h = min(1., hits[f] / 60000); r = random.Random(f)
    j = .008 + .07 * h + (.02 if k in (1, 5) else 0)
    a = a + Vector((r.uniform(-j, j), r.uniform(-j, j), r.uniform(-j, j))); b = b + Vector((r.uniform(-j, j), r.uniform(-j, j), r.uniform(-j, j))) * 1.5
    return a, (a - b).to_track_quat('Z', 'Y'), lens, k
for f in range(NF):   # camera keys; a hold key right before each cut keeps motion blur clean
    a, q, lens, k = setcam(f); cam.location = a; cam.rotation_quaternion = q; cd.lens = lens
    cam.keyframe_insert('location', frame=f + 1); cam.keyframe_insert('rotation_quaternion', frame=f + 1); cd.keyframe_insert('lens', frame=f + 1)
for ob in (cam, cd):
    for fc in fcurves(ob):
        for i, kp in enumerate(fc.keyframe_points): kp.interpolation = 'CONSTANT' if (i + 1 < NF and shot(i)[3] != shot(i + 1)[3]) else 'LINEAR'
def dust(f):
    t = f / 24; q = setcam(f)[1]; live = [p for p in puffs if 0 <= f - p[0] < 30][-NP:]
    for i, o in enumerate(pool):
        if i >= len(live): o.hide_render = True; continue
        b, x, y, z, vx, vy, vz, s, al = live[i]; a = (f - b) / 24; dr = (1 - math.exp(-2.2 * a)) / 2.2; o.hide_render = False
        o.location = (x + vx * dr, y + vy * dr, z + vz * dr); o.rotation_quaternion = q; g = s * (.55 + 1.5 * a); o.scale = (g, g, g); sg = al < 0; al = abs(al); o.color = (*((.045, .045, .05) if sg else (.80, .56, .36)), al * min(1, a * 10 + .2) * (1 - a / 1.25) ** 1.4)
fr = [int(x) for x in E('FRAMES').split(',')] if E('FRAMES') else range(int(E('F0', 0)), min(NF, int(E('F1', NF))), int(E('STEP', 1)))
for f in range(NF):
    sc.frame_set(f + 1); row = {}
    for n in list(P) + ['chassis']:
        v = world_to_camera_view(sc, cam, Vector(W(f, n)[:3])); row[n] = [round(v.x, 4), round(1 - v.y, 4), round(v.z, 2)]
    meta.append(row)
json.dump(dict(meta=meta, cuts=CUTS), open(OUT + '/meta.json', 'w'))
for f in fr:
    fp = OUT + '/f%04d.jpg' % f
    if os.path.exists(fp): continue
    sc.frame_set(f + 1); dust(f); sc.render.filepath = fp; bpy.ops.render.render(write_still=True)
print('RENDERDONE')
