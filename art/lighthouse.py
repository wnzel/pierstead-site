"""Pierstead hero: a lighthouse at the head of a pier, rendered with Cycles. python scene.py out.png wide|tall scale samples"""
import bpy, bmesh, math, random, sys
from mathutils import Vector
out, shape, scale, samples = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4])
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
col = sc.collection

# ---- materials
def mat(name, color, rough=.5, metal=0, emit=0, trans=0, coat=0, bump=None, noise=None, ior=1.45):
    m = bpy.data.materials.new(name); m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Transmission Weight'].default_value = trans
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['IOR'].default_value = ior
    if emit:
        b.inputs['Emission Color'].default_value = (*color, 1)
        b.inputs['Emission Strength'].default_value = emit
    if noise or bump:
        tc = n.new('ShaderNodeTexCoord'); t = n.new('ShaderNodeTexNoise')
        mp = n.new('ShaderNodeMapping'); l.new(tc.outputs['Object'], mp.inputs[0]); l.new(mp.outputs[0], t.inputs['Vector'])
        s = (noise or bump)[0]; mp.inputs['Scale'].default_value = s
        t.inputs['Detail'].default_value = 8; t.inputs['Scale'].default_value = 1
        if noise:
            r = n.new('ShaderNodeValToRGB'); d = noise[1]
            r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .3, .7
            r.color_ramp.elements[0].color = (*[c*(1-d) for c in color], 1); r.color_ramp.elements[1].color = (*[min(1, c*(1+d*.4)) for c in color], 1)
            l.new(t.outputs['Fac'], r.inputs[0]); l.new(r.outputs[0], b.inputs['Base Color'])
        if bump:
            bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump[1]; bp.inputs['Distance'].default_value = .02
            l.new(t.outputs['Fac'], bp.inputs['Height']); l.new(bp.outputs[0], b.inputs['Normal'])
    return m
RED = mat('red', (.62, .045, .03), .32, coat=.35, noise=((1.2, 1.2, .5), .22), bump=((9, 9, 9), .12))
WHITE = mat('white', (.86, .85, .82), .38, coat=.25, noise=((1.1, 1.1, .35), .14), bump=((9, 9, 9), .12))
NAVY = mat('navy', (.018, .035, .075), .35, .3, coat=.3)
GLASS = mat('glass', (1, 1, 1), .02, trans=1, ior=1.12)
LENS = mat('lens', (1, .93, .74), .05, trans=1, ior=1.5)
LAMP = mat('lamp', (1, .66, .26), emit=95)
BULB = mat('bulb', (1, .6, .24), emit=60)
PANE = mat('pane', (1, .55, .2), emit=2.2)
CONC = mat('concrete', (.42, .40, .37), .85, noise=((.9, .9, 1.6), .4), bump=((14, 14, 14), .7))
WOOD = mat('wood', (.30, .20, .125), .62, noise=((.7, 9, 9), .5), bump=((2, 30, 30), .5))
WET = mat('wet', (.07, .05, .036), .28, noise=((3, 3, .8), .5), bump=((9, 9, 3), .6))
ROPE = mat('rope', (.55, .43, .28), .9)
ROCK = mat('rock', (.13, .12, .115), .6, noise=((2, 2, 2), .5), bump=((5, 5, 5), 1))

# ---- shapes
def add(name, bm, *ms, smooth=False, bevel=0):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); col.objects.link(o)
    for m in ms: me.materials.append(m)
    if smooth: me.shade_smooth()
    if bevel:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 3; b.limit_method = 'ANGLE'
    return o
def lathe(name, pts, m, at, segs=128, smooth=True):
    bm = bmesh.new(); rings = []
    for r, z in pts: rings.append([bm.verts.new((at[0]+r*math.cos(2*math.pi*i/segs), at[1]+r*math.sin(2*math.pi*i/segs), at[2]+z)) for i in range(segs)])
    for a, b in zip(rings, rings[1:]):
        for i in range(segs): bm.faces.new((a[i], a[(i+1) % segs], b[(i+1) % segs], b[i]))
    bm.faces.new(rings[-1]); bm.faces.new(rings[0][::-1])
    o = add(name, bm, m)
    if smooth:
        o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(35))
    return o
def cyl(a, b, r, m, segs=20):
    a, b = Vector(a), Vector(b); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r, depth=(b-a).length)
    q = (b-a).to_track_quat('Z', 'Y'); bmesh.ops.rotate(bm, verts=bm.verts, matrix=q.to_matrix()); bmesh.ops.translate(bm, verts=bm.verts, vec=(a+b)/2)
    o = add('cyl', bm, m); o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(40)); return o
def box(c, s, m, rot=0, bevel=.015, tilt=(0, 0)):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, verts=bm.verts, vec=s)
    o = add('box', bm, m, bevel=bevel); o.location = c; o.rotation_euler = (tilt[0], tilt[1], rot); return o
def ring(at, R, r, m):
    bpy.ops.mesh.primitive_torus_add(location=at, major_radius=R, minor_radius=r, major_segments=128, minor_segments=14)
    o = bpy.context.object; o.data.materials.append(m); o.data.shade_smooth(); return o

# ---- the lighthouse, on its round pierhead
L = Vector((9.5, 5, 0)); DECK = 2.0
lathe('head', [(5.0, -4), (5.0, 1.35), (5.22, 1.4), (5.28, 1.5), (5.28, 1.92), (5.2, 2.0)], CONC, L)
lathe('plinth', [(3.0, 0), (3.0, .5), (2.9, .6), (2.62, .62), (2.62, .95), (2.5, 1.02)], CONC, L+Vector((0, 0, DECK)))
B, H = DECK+1.0, 10.6
rad = lambda t: 2.32-.86*t+.12*(1-t)**6
N = 5
for k in range(N):
    pts = [(rad((k+j/14)/N), H*(k+j/14)/N) for j in range(15)]
    lathe('band', pts, RED if k % 2 == 0 else WHITE, L+Vector((0, 0, B)))
top = B+H
lathe('cornice', [(1.46, -.3), (1.52, -.28), (1.6, -.12), (1.95, .06), (2.28, .1), (2.3, .14), (2.3, .3), (2.24, .34)], NAVY, L+Vector((0, 0, top)))
G = top+.34
for i in range(18):
    a = 2*math.pi*i/18; p = L+Vector((2.12*math.cos(a), 2.12*math.sin(a), G)); cyl(p, p+Vector((0, 0, 1.0)), .026, NAVY)
for h in (.35, .68, 1.0): ring(L+Vector((0, 0, G+h)), 2.12, .03 if h == 1.0 else .018, NAVY)
lathe('sill', [(1.24, 0), (1.24, .5), (1.3, .52), (1.3, .6), (1.22, .62)], WHITE, L+Vector((0, 0, G)))
W = G+.62
g = lathe('panes', [(1.16, 0), (1.16, 1.75)], GLASS, L+Vector((0, 0, W)), 64); g.visible_shadow = False
for i in range(12):
    a = 2*math.pi*(i+.5)/12; p = L+Vector((1.18*math.cos(a), 1.18*math.sin(a), W)); cyl(p, p+Vector((0, 0, 1.75)), .032, NAVY, 10)
ring(L+Vector((0, 0, W+.88)), 1.18, .02, NAVY)
lathe('lamp', [(.02, 0), (.2, .1), (.27, .4), (.2, .72), (.02, .8)], LAMP, L+Vector((0, 0, W+.5)), 48)
for i in range(7): ring(L+Vector((0, 0, W+.42+i*.16)), .42+.07*math.sin(math.pi*i/6), .045, LENS).visible_shadow = False
lathe('roof', [(1.5, -.04), (1.56, 0), (1.56, .1), (1.42, .2), (1.2, .52), (.86, .86), (.45, 1.1), (.2, 1.2), (.16, 1.34), (.24, 1.42), (.27, 1.55), (.2, 1.68), (.05, 1.76)], RED, L+Vector((0, 0, W+1.75)))
cyl(L+Vector((0, 0, W+3.4)), L+Vector((0, 0, W+4.7)), .022, NAVY)
# the beam: two soft cones of light, out over the pier and away behind the tower
bm_ = bpy.data.materials.new('beam'); bm_.use_nodes = True; n, l = bm_.node_tree.nodes, bm_.node_tree.links; n.clear()
uv = n.new('ShaderNodeAttribute'); uv.attribute_name = 'far'; lw = n.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5
inv = n.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1; l.new(lw.outputs['Facing'], inv.inputs[1])
p2 = n.new('ShaderNodeMath'); p2.operation = 'POWER'; p2.inputs[1].default_value = 3.4; l.new(inv.outputs[0], p2.inputs[0])
f2 = n.new('ShaderNodeMath'); f2.operation = 'POWER'; f2.inputs[1].default_value = 1.7; l.new(uv.outputs['Fac'], f2.inputs[0])
mu = n.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; l.new(p2.outputs[0], mu.inputs[0]); l.new(f2.outputs[0], mu.inputs[1])
mu2 = n.new('ShaderNodeMath'); mu2.operation = 'MULTIPLY'; mu2.inputs[1].default_value = .3; l.new(mu.outputs[0], mu2.inputs[0])
em = n.new('ShaderNodeEmission'); em.inputs[0].default_value = (1, .74, .40, 1); l.new(mu2.outputs[0], em.inputs[1])
tr = n.new('ShaderNodeBsdfTransparent'); ad = n.new('ShaderNodeAddShader'); l.new(em.outputs[0], ad.inputs[0]); l.new(tr.outputs[0], ad.inputs[1]); o_ = n.new('ShaderNodeOutputMaterial'); l.new(ad.outputs[0], o_.inputs[0])
for a, ln in ((math.radians(166), 46), (math.radians(-14), 30)):
    bm = bmesh.new(); far = bm.verts.layers.float.new('far'); d = Vector((math.cos(a), math.sin(a), .085)); sx = Vector((-d.y, d.x, 0)).normalized(); up = d.cross(sx); rings = []
    for j in range(41):
        t = j/40; R = .34+2.9*t; c0 = L+Vector((0, 0, W+.9))+d*(1.25+ln*t); ringv = []
        for i in range(96):
            v = bm.verts.new(c0+(sx*math.cos(2*math.pi*i/96)+up*math.sin(2*math.pi*i/96))*R); v[far] = 1-t; ringv.append(v)
        rings.append(ringv)
    for q0, q1 in zip(rings, rings[1:]):
        for i in range(96): bm.faces.new((q0[i], q0[(i+1) % 96], q1[(i+1) % 96], q1[i]))
    bo = add('beam', bm, bm_, smooth=True); bo.visible_shadow = False; bo.visible_glossy = False; bo.visible_diffuse = False
# door and windows, turned towards the camera
def onwall(ang, z, w, h, m, frame):
    r = rad((z-B)/H); d = Vector((math.cos(ang), math.sin(ang), 0)); p = L+d*(r+.0)+Vector((0, 0, z))
    box(p, (.30, w+.24, h+.24), frame, ang, .04); box(p+d*.12, (.14, w, h), m, ang, .02)
    return p, d
face = math.atan2(-34-L.y, -1-L.x)
p, d = onwall(face+.12, B+1.02, .95, 2.0, NAVY, WHITE)
for z in (B+4.5, B+7.6): 
    onwall(face+.3, z, .5, .95, PANE, NAVY); r = rad((z-B)/H); q = L+Vector((math.cos(face+.3), math.sin(face+.3), 0))*(r+.2)+Vector((0, 0, z))
    box(q, (.04, .05, .95), NAVY, face+.3, .004); box(q, (.04, .5, .05), NAVY, face+.3, .004)
# railing round the pierhead, open where the pier comes in
for i in range(34):
    a = 2*math.pi*i/34
    if abs((a-math.pi*.97+math.pi) % (2*math.pi)-math.pi) < .36: continue
    p = L+Vector((4.85*math.cos(a), 4.85*math.sin(a), DECK)); cyl(p, p+Vector((0, 0, 1.0)), .035, WHITE, 12)
    b = a+2*math.pi/34
    if abs((b-math.pi*.97+math.pi) % (2*math.pi)-math.pi) < .36: continue
    q = L+Vector((4.85*math.cos(b), 4.85*math.sin(b), DECK))
    for h, r in ((.5, .016), (1.0, .026)): cyl(p+Vector((0, 0, h)), q+Vector((0, 0, h)), r, WHITE, 10)
# rocks at its foot
for i in range(64):
    a = random.uniform(0, 2*math.pi); R = random.uniform(5.2, 7.4); s = random.uniform(.5, 1.25)*(1.25-(R-5.2)/3.4)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=s, location=L+Vector((R*math.cos(a), R*math.sin(a), random.uniform(-.55, .05))))
    o = bpy.context.object; o.scale = (random.uniform(.8, 1.4), random.uniform(.7, 1.2), random.uniform(.5, .8)); o.rotation_euler = [random.uniform(0, 3) for _ in range(3)]
    t = bpy.data.textures.new('r', 'VORONOI'); t.noise_scale = .9; dm = o.modifiers.new('d', 'DISPLACE'); dm.texture = t; dm.strength = .5; dm.texture_coords = 'GLOBAL'
    o.data.materials.append(ROCK)

# ---- the pier: from the lighthouse to beyond the left edge
start = L+Vector((-4.6, .55, 0)); ang = math.radians(173.5 if shape == 'wide' else 205); D = Vector((math.cos(ang), math.sin(ang), 0)); X = Vector((-D.y, D.x, 0)); LEN = 62; half = 1.75
def P(s, x, z): return start+D*s+X*x+Vector((0, 0, z))
s = 0
while s < LEN:
    w = .27; box(P(s+w/2, 0, DECK-.05+random.uniform(-.006, .006)), (w-.022, 2*half+random.uniform(-.05, .05), .075), WOOD, ang+random.uniform(-.004, .004), .008); s += w
for x in (-1.35, 0, 1.35): box(P(LEN/2, x, DECK-.24), (LEN, .2, .28), WET, ang)
s = 1.6; k = 0
while s < LEN:
    for x in (-1.5, 1.5):
        cyl(P(s, x, -4), P(s, x, DECK-.36), .19, WET, 24); lathe('capp', [(.24, 0), (.24, .16)], WET, P(s, x, DECK-.52), 24)
    box(P(s, 0, DECK-.45), (.26, 3.5, .22), WET, ang)
    for a, b in ((-1.5, 1.5),): cyl(P(s, a, .25), P(s, b, DECK-.6), .06, WET, 10)
    for x in (-half+.1, half-.1):
        box(P(s, x, DECK+.56), (.13, .13, 1.12), WOOD, ang, .015); box(P(s, x, DECK+1.14), (.18, .18, .05), WOOD, ang, .01)
        if s+3.4 < LEN:
            for h in (.55, .98): box(P(s+1.7, x, DECK+h), (3.4, .05, .11), WOOD, ang, .01)
    if k % 3 == 1:
        q = P(s, half-.1, DECK); cyl(q, q+Vector((0, 0, 3.0)), .045, NAVY, 14); lathe('foot', [(.11, 0), (.09, .3), (.05, .36)], NAVY, q, 20)
        lathe('hood', [(.02, .34), (.1, .3), (.27, .12), (.28, .08)][::-1], NAVY, q+Vector((0, 0, 3.0)), 32); lathe('bulb', [(.02, 0), (.12, .04), (.15, .13), (.02, .2)], BULB, q+Vector((0, 0, 2.93)), 24)
    s += 3.4; k += 1

# ---- the sea
wm = bpy.data.materials.new('sea'); wm.use_nodes = True; n, l = wm.node_tree.nodes, wm.node_tree.links; b = n['Principled BSDF']
b.inputs['Base Color'].default_value = (.006, .032, .058, 1); b.inputs['Roughness'].default_value = .055; b.inputs['IOR'].default_value = 1.333
geo = n.new('ShaderNodeNewGeometry'); prev = None
for sc_, dist, det in (((.16, .34, 1), .22, 3), ((.7, 1.5, 1), .075, 5), ((3.2, 6.5, 1), .012, 4)):
    mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = sc_; mp.inputs['Rotation'].default_value = (0, 0, .25); l.new(geo.outputs['Position'], mp.inputs[0])
    t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 1; t.inputs['Detail'].default_value = det; t.inputs['Distortion'].default_value = .5; l.new(mp.outputs[0], t.inputs['Vector'])
    bp = n.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = dist; bp.inputs['Strength'].default_value = 1; l.new(t.outputs['Fac'], bp.inputs['Height'])
    if prev: l.new(prev.outputs[0], bp.inputs['Normal'])
    prev = bp
l.new(prev.outputs[0], b.inputs['Normal'])
bpy.ops.mesh.primitive_plane_add(size=9000, location=(0, 4300, 0)); bpy.context.object.data.materials.append(wm)

# ---- the sky: low sun behind the camera's left shoulder, thin cloud
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; n, l = w.node_tree.nodes, w.node_tree.links; n.clear()
sky = n.new('ShaderNodeTexSky'); sky.sky_type = 'MULTIPLE_SCATTERING'; sky.sun_elevation = math.radians(2.4); sky.sun_rotation = math.radians(238)
sky.sun_intensity = .55; sky.altitude = 60; sky.air_density = 1.15; sky.aerosol_density = 1.3; sky.ozone_density = 2.6; sky.sun_size = math.radians(1.6)
tc = n.new('ShaderNodeTexCoord'); sep = n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Generated'], sep.inputs[0])
# project the view onto a flat cloud layer, so the streaks get closer together towards the horizon
mx = n.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; mx.inputs[1].default_value = .03; l.new(sep.outputs['Z'], mx.inputs[0])
dv = n.new('ShaderNodeVectorMath'); dv.operation = 'DIVIDE'; cb = n.new('ShaderNodeCombineXYZ')
for i in range(3): l.new(mx.outputs[0], cb.inputs[i])
l.new(tc.outputs['Generated'], dv.inputs[0]); l.new(cb.outputs[0], dv.inputs[1])
mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.16, .5, 0); mp.inputs['Rotation'].default_value = (0, 0, .35); mp.inputs['Location'].default_value = (3.1, 1.7, 0); l.new(dv.outputs[0], mp.inputs[0])
t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 1; t.inputs['Detail'].default_value = 9; t.inputs['Roughness'].default_value = .58; t.inputs['Distortion'].default_value = .7; l.new(mp.outputs[0], t.inputs['Vector'])
r = n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .44; r.color_ramp.elements[1].position = .8; r.color_ramp.elements[1].color = (.5, .5, .5, 1); l.new(t.outputs['Fac'], r.inputs[0])
fade = n.new('ShaderNodeMapRange'); fade.inputs[1].default_value = .02; fade.inputs[2].default_value = .16; l.new(sep.outputs['Z'], fade.inputs[0])
ml = n.new('ShaderNodeMath'); ml.operation = 'MULTIPLY'; l.new(r.outputs[0], ml.inputs[0]); l.new(fade.outputs[0], ml.inputs[1])
cloud = n.new('ShaderNodeRGB'); cloud.outputs[0].default_value = (1.0, .60, .46, 1)
cs = n.new('ShaderNodeVectorMath'); cs.operation = 'SCALE'; cs.inputs[3].default_value = 2.5; l.new(cloud.outputs[0], cs.inputs[0])
mix = n.new('ShaderNodeMix'); mix.data_type = 'RGBA'; l.new(ml.outputs[0], mix.inputs[0]); l.new(sky.outputs[0], mix.inputs[6]); l.new(cs.outputs[0], mix.inputs[7])
bg = n.new('ShaderNodeBackground'); bg.inputs[1].default_value = .24; l.new(mix.outputs[2], bg.inputs[0]); ow = n.new('ShaderNodeOutputWorld'); l.new(bg.outputs[0], ow.inputs[0])

# ---- camera
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); col.objects.link(co); sc.camera = co; cam.clip_end = 20000
if shape == 'wide':
    co.location = (-3, -33, 3.6); cam.lens = 31; W_, H_ = 2880, 1620; target = Vector((-1.2, 5, 7.4))
else:
    co.location = (3.5, -38, 3.4); cam.lens = 61; W_, H_ = 1290, 2200; target = Vector((6.6, 5, 11.6))
co.rotation_euler = (target-co.location).to_track_quat('-Z', 'Y').to_euler()
co.rotation_euler.x = math.pi/2; cam.shift_y = (math.tan(math.atan2(target.z-co.location.z, (target-co.location).xy.length)))*cam.lens/36 * 1
if W_ < H_: cam.sensor_fit = 'HORIZONTAL'; cam.shift_y = .44; co.rotation_euler.z = -math.atan2(8.2-3.5, 43)
else: cam.shift_y = .115

sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = samples; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.use_adaptive_sampling = True; c.adaptive_threshold = .012
c.max_bounces = 10; c.transmission_bounces = 8; c.sample_clamp_indirect = 6; c.caustics_reflective = False; c.caustics_refractive = False
sc.render.resolution_x, sc.render.resolution_y = W_, H_; sc.render.resolution_percentage = int(100*scale)
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = float(sys.argv[5]) if len(sys.argv) > 5 else 0
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_depth = '16'; sc.render.filepath = out
bpy.ops.render.render(write_still=True)
