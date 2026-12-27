# exp_bell renderer: plays bell_sim.py transforms in Blender Cycles (house look from pull_render.py): sky, hard sun, concrete yard,
# steel balls, lacquered dominoes, wooden deck/ramps, mallet on a timber gallows, brass bell; camera tracks the active stage.
# usage: python3 bell_render.py SIM.json OUTDIR  (env RX RY SAMPLES F0 F1 LENS)
import bpy, bmesh, math, sys, os, json
from mathutils import Vector, Quaternion
SIM, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True); E = os.environ.get
S = json.load(open(SIM)); FR = S['frames']; NM = S['names']; NF = len(FR); G = S['geo']
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; col0 = sc.collection
sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = int(E('SAMPLES', 6)); c.use_denoising = True
c.use_adaptive_sampling = True; c.adaptive_threshold = .06; c.max_bounces = 4; c.diffuse_bounces = 2; c.glossy_bounces = 2
sc.render.use_persistent_data = True; sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Punchy'
except Exception: pass
sc.render.resolution_x, sc.render.resolution_y = int(E('RX', 360)), int(E('RY', 640)); sc.render.fps = 24
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 95
def mat(name, col, rough=.5, metal=0., coat=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; return m
def noisy(name, c1, c2, scale=3., rough=.85, bump=.3):
    m = mat(name, c1, rough); nt = m.node_tree; Nn = nt.nodes; L = nt.links; b = Nn['Principled BSDF']
    tc = Nn.new('ShaderNodeTexCoord'); nz = Nn.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 8
    cr = Nn.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .35; cr.color_ramp.elements[1].position = .7
    cr.color_ramp.elements[0].color = (*c1, 1); cr.color_ramp.elements[1].color = (*c2, 1); bp = Nn.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
    L.new(tc.outputs['Object'], nz.inputs['Vector']); L.new(nz.outputs[0], cr.inputs[0]); L.new(cr.outputs[0], b.inputs['Base Color']); L.new(nz.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal']); return m
wood = noisy('wood', (.45, .27, .11), (.72, .50, .25), 6, .6, .25); dark = noisy('dwood', (.20, .12, .06), (.32, .20, .10), 6, .6, .25)
steel = mat('steel', (.80, .82, .85), .12, 1.); brass = mat('brass', (1., .70, .25), .18, 1.)
reds = [mat('dom%d' % k, col, .25, 0, .6) for k, col in enumerate(((.85, .06, .05), (.95, .95, .92)))]
red = mat('red', (.85, .06, .05), .35); ground = noisy('concrete', (.40, .38, .35), (.55, .52, .48), 1.4, .9, .25)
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
def sphere(r, m, parent=None, loc=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=r); me = bpy.data.meshes.new('s'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return link(me, 's', m, parent, loc)
def cyl(r, depth, m, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=r, radius2=r, depth=depth); me = bpy.data.meshes.new('c'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return link(me, 'c', m, parent, loc, rot)
def fcurves(o):
    act = o.animation_data.action
    try: return act.fcurves
    except Exception: return act.layers[0].strips[0].channelbags[0].fcurves
def anim(o, i):
    prev = None
    for f in range(NF):
        v = FR[f][i]; q = Quaternion(v[3:])
        if prev is not None and prev.dot(q) < 0: q.negate()
        prev = q; o.location = v[:3]; o.rotation_quaternion = q; o.keyframe_insert('location', frame=f + 1); o.keyframe_insert('rotation_quaternion', frame=f + 1)
    for fc in fcurves(o):
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
for i, n in enumerate(NM):
    o = bpy.data.objects.new(n, None); col0.objects.link(o); o.rotation_mode = 'QUATERNION'
    if n == 'ball': sphere(G['BR'], steel, o)
    elif n == 'log': sphere(G['LOGR'], steel, o)
    elif n == 'b3': sphere(G['LOGR'], mat('plastic', (.05, .35, .95), .25, 0, .8), o)
    elif n == 'b4': sphere(G['LOGR'], mat('orange', (1., .42, .04), .3, 0, .7), o)
    elif n == 'b5': sphere(G['LOGR'], mat('lime', (.35, .9, .1), .3, 0, .7), o)
    elif n.startswith('d'):
        dd = G['dom'][int(n[1:])]; box((dd['t'] / 2, dd['w'] / 2, dd['h'] / 2), reds[0], o, b=.004)
        box((dd['t'] / 2 + .001, dd['w'] / 2 * .8, .006), reds[1], o, (0, 0, dd['h'] * .3)); box((dd['t'] / 2 + .001, dd['w'] / 2 * .8, .006), reds[1], o, (0, 0, -dd['h'] * .3))
    elif n == 'mallet':
        cyl(.022, G['HL'], dark, o, (0, 0, -G['HL'] / 2)); hh = G['HEADH']
        box(hh, red, o, (0, 0, -G['HL']), b=.012); box((hh[0] + .003, hh[1] + .003, .012), steel, o, (0, 0, -G['HL'] + hh[2] * .6))
    elif n == 'bell':   # lathe a bell profile around z, mouth down, centred like the sim cylinder (r .13, half .12)
        prof = [(0.0, .13), (.05, .125), (.085, .10), (.11, .02), (.135, -.08), (.15, -.12), (.14, -.125)]
        bm = bmesh.new(); seg = 48; rings = []
        for r, z in prof: rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), z)) for k in range(seg)])
        for a, b in zip(rings, rings[1:]):
            for k in range(seg): bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
        bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=.012); me = bpy.data.meshes.new('bell'); bm.to_mesh(me); bm.free()
        for p in me.polygons: p.use_smooth = True
        link(me, 'bellm', brass, o, (0, 0, G['BCZ'] - G['BHZ'])); cyl(.012, .26, steel, o, (0, 0, (G['BCZ'] - G['BHZ']) / 2 + .02))
    anim(o, i)
for s in S['statics']:
    m = {'ramp': wood, 'deck': wood, 'tee': steel}.get(s['kind'], wood)
    box(s['half'], m, None, s['pos'], .006, (0, math.radians(s['ey']), 0))
# gallows for the mallet and the bell (visual only, outside the rolling lane)
HX, HZ = G['HX'], G['HZ']
box((.04, .04, HZ / 2 + .05), dark, None, (HX, .45, HZ / 2 + .05), .01); box((.04, .26, .04), dark, None, (HX, .22, HZ + .04), .01)   # one post on the far side, arm over the lane
BX = G['BCX']; BZ = G['BHZ']; box((.04, .04, BZ / 2 + .06), dark, None, (BX, .4, BZ / 2 + .06), .01); box((.03, .22, .03), dark, None, (BX, .2, BZ + .05), .01)
box((40, 40, .2), ground, None, (0, 0, -.2))
for k in range(-25, 26): box((.006, 40, .004), mat('j%d' % (k % 2), (.25, .24, .22), .9), None, (k * 1.6, 0, .001))
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; nt = w.node_tree; sky = nt.nodes.new('ShaderNodeTexSky')
SE, SR = math.radians(34), math.radians(float(E('SUNR', 200)))
for ty in ('MULTIPLE_SCATTERING', 'NISHITA'):
    try: sky.sky_type = ty; break
    except Exception: pass
try: sky.sun_elevation = SE; sky.sun_rotation = SR; sky.sun_disc = False
except Exception as e: print('sky', e)
nt.links.new(sky.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = .25
sd = Vector((math.sin(SR) * math.cos(SE), math.cos(SR) * math.cos(SE), math.sin(SE)))
sl = bpy.data.lights.new('sun', 'SUN'); sl.energy = 5.; sl.angle = math.radians(1.5); sl.color = (1, .88, .72)
so = bpy.data.objects.new('sun', sl); col0.objects.link(so); so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = sd.to_track_quat('Z', 'Y')
cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); col0.objects.link(cam); sc.camera = cam; cam.rotation_mode = 'QUATERNION'; cd.clip_end = 500; cd.lens = float(E('LENS', 26))
cd.dof.use_dof = True; cd.dof.aperture_fstop = 5.6
# lead point = the stage that is moving now; smoothed so the camera glides
ib = NM.index('ball'); il = NM.index('log'); idoms = [i for i, n in enumerate(NM) if n.startswith('d') and n[1:].isdigit()]
def tilt(q):
    return math.degrees(2 * math.acos(min(1, abs(q[0]))))
lead = []; cur = FR[0][ib][0]
for f in range(NF):
    x = FR[f][ib][0]
    for i in idoms:
        if tilt(FR[f][i][3:]) > 8: x = max(x, FR[f][i][0])
    if abs(FR[f][il][0] - FR[0][il][0]) > .02: x = max(x, FR[f][il][0])
    for bn in ('b3', 'b4', 'b5'):
        if bn in NM:
            i3 = NM.index(bn)
            if abs(FR[f][i3][0] - FR[0][i3][0]) > .02: x = max(x, FR[f][i3][0])
    x = min(x, HX + .2); cur += (x - cur) * .08; lead.append(cur)
F0, F1 = int(E('F0', 0)), int(E('F1', NF - 1)); XO = float(E('XO', -1.1)); YO = float(E('YO', -1.45)); ZC = float(E('ZC', .95)); XT = float(E('XT', .75))
for f in range(F0, F1 + 1):
    sc.frame_set(f + 1); xt = lead[f]
    k = 1 - .3 * max(0, min(1, (xt - (HX - 2.5)) / 2.5))   # move in as the action reaches the mallet and the bell
    p = Vector((xt + XO * k, YO * k, .35 + (ZC - .35) * k)); t = Vector((xt + XT * k, 0, .4))
    cam.location = p; cam.rotation_quaternion = (t - p).to_track_quat('-Z', 'Y'); cd.dof.focus_distance = (Vector((xt + .3, 0, .45)) - p).length
    sc.render.filepath = '%s/f%04d.jpg' % (OUT, f); bpy.ops.render.render(write_still=True)
