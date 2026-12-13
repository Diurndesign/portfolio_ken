"""Scene B (v3) — optical fibre, 1 unit = 25 µm.
OM4 multimode duplex LC patch cord (aqua housings, zirconia ferrules Ø1.25 mm,
bare fibre Ø125 µm glued in the bore, 50 µm graded-index core).
Shot: macro on the LC end face -> dive into the core (modal speckle on the face) ->
straight ride along the axis of the core. In a graded-index core every ray follows a
smooth helix/ellipse with the SAME period (that is why OM4 has low modal dispersion),
so the rays form one coherent braid around the camera. Light pulses travel along them.
Faint scattering centres (Rayleigh) give the sense of speed. End: the far end face lights up."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(__file__))
import bpy, bmesh
from mathutils import Vector
from common import reset, new_coll, principled, box

random.seed(11)
s = reset()
s.cycles.samples = 96
s.cycles.max_bounces = 8
s.cycles.glossy_bounces = 4
s.render.use_motion_blur = False
s.render.motion_blur_shutter = 0.5
bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
w = s.world.node_tree.nodes['Background']
w.inputs[0].default_value = (0.0025, 0.003, 0.004, 1); w.inputs[1].default_value = 1.0
coll = new_coll('FIBRE')
F = 84; s.frame_start = 1; s.frame_end = F

AQUA = (0.03, 0.52, 0.56)
CYAN = (0.18, 0.72, 1.0)
R_CORE, R_CLAD, R_BORE, R_FER = 1.0, 2.5, 2.6, 25.0
Y_END = 78.0          # far end face of the core tunnel
P = 30.0              # common period of the graded-index ray paths


def link(o):
    for c in list(o.users_collection): c.objects.unlink(o)
    coll.objects.link(o)
    return o


def lathe(name, prof, seg=128, mat=None, flip=False, cap0=False):
    """revolve (r, y) profile around the Y axis"""
    bm = bmesh.new(); rings = []
    for r, y in prof:
        ring = [bm.verts.new((r * math.cos(2 * math.pi * i / seg), y, r * math.sin(2 * math.pi * i / seg))) for i in range(seg)]
        rings.append(ring)
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            f = bm.faces.new((a[i], a[j], b[j], b[i]))
    if cap0:
        c = bm.verts.new((0, prof[0][1], 0))
        for i in range(seg):
            bm.faces.new((c, rings[0][(i + 1) % seg], rings[0][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if flip:
        for f in bm.faces: f.normal_flip()
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    if mat: me.materials.append(mat)
    return o


def disc(name, r0, r1, y, mat, seg=128, normal_neg_y=True):
    bm = bmesh.new()
    outer = [bm.verts.new((r1 * math.cos(2 * math.pi * i / seg), y, r1 * math.sin(2 * math.pi * i / seg))) for i in range(seg)]
    if r0 > 0:
        inner = [bm.verts.new((r0 * math.cos(2 * math.pi * i / seg), y, r0 * math.sin(2 * math.pi * i / seg))) for i in range(seg)]
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((outer[i], outer[j], inner[j], inner[i]))
    else:
        bm.faces.new(outer)
    for f in bm.faces:
        f.normal_update()
        if (f.normal.y > 0) == normal_neg_y: f.normal_flip()
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll.objects.link(o); me.materials.append(mat)
    return o


def frame_value(nt):
    """Value node equal to the current frame (keyframed linearly, no driver needed)"""
    v = nt.nodes.new('ShaderNodeValue')
    v.outputs[0].default_value = 1.0; v.outputs[0].keyframe_insert('default_value', frame=1)
    v.outputs[0].default_value = 1000.0; v.outputs[0].keyframe_insert('default_value', frame=1000)
    return v


# ---------------- materials ----------------
m_house = principled('lc_aqua', AQUA, rough=0.32, spec=0.5)
bh = m_house.node_tree.nodes['Principled BSDF']
bh.inputs['Subsurface Weight'].default_value = 0.25
bh.inputs['Subsurface Radius'].default_value = (30, 60, 60)
m_house2 = principled('lc_aqua_dark', (0.015, 0.30, 0.33), rough=0.4)
m_ferrule = principled('zirconia', (0.78, 0.76, 0.72), rough=0.22, spec=0.6)
m_tip = principled('zirconia_polished', (0.80, 0.78, 0.74), rough=0.06, spec=0.7)
m_jacket = principled('jacket_aqua', (0.02, 0.42, 0.46), rough=0.55)
m_epoxy = principled('epoxy', (0.12, 0.06, 0.01), rough=0.1, spec=0.6)
m_clad = principled('cladding_face', (0.006, 0.012, 0.016), rough=0.03, spec=0.9, emit=CYAN, emit_strength=0.04)
m_epoxy_dark = principled('bore_dark', (0.005, 0.02, 0.022), rough=0.4)
m_floor = principled('floor', (0.012, 0.013, 0.016), rough=0.28)

# core end face: modal speckle, brighter in the centre (graded-index power profile)
m_face = bpy.data.materials.new('core_face'); m_face.use_nodes = True
nt = m_face.node_tree; nt.nodes.clear()
tc = nt.nodes.new('ShaderNodeTexCoord')
nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 45.0; nz.inputs['Detail'].default_value = 3.0
nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 70.0
nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])
cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = 0.35; cr.color_ramp.elements[1].position = 0.75
mix = nt.nodes.new('ShaderNodeMath'); mix.operation = 'MULTIPLY'
nt.links.new(nz.outputs['Fac'], mix.inputs[0])
inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.2
nt.links.new(vor.outputs['Distance'], inv.inputs[1])
nt.links.new(inv.outputs[0], mix.inputs[1])
nt.links.new(mix.outputs[0], cr.inputs['Fac'])
# radial profile 1 - r^2
sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
x2 = nt.nodes.new('ShaderNodeMath'); x2.operation = 'MULTIPLY'; nt.links.new(sep.outputs[0], x2.inputs[0]); nt.links.new(sep.outputs[0], x2.inputs[1])
z2 = nt.nodes.new('ShaderNodeMath'); z2.operation = 'MULTIPLY'; nt.links.new(sep.outputs[2], z2.inputs[0]); nt.links.new(sep.outputs[2], z2.inputs[1])
r2 = nt.nodes.new('ShaderNodeMath'); r2.operation = 'ADD'; nt.links.new(x2.outputs[0], r2.inputs[0]); nt.links.new(z2.outputs[0], r2.inputs[1])
prof = nt.nodes.new('ShaderNodeMath'); prof.operation = 'SUBTRACT'; prof.inputs[0].default_value = 1.05; prof.use_clamp = True
nt.links.new(r2.outputs[0], prof.inputs[1])
spk = nt.nodes.new('ShaderNodeMath'); spk.operation = 'MULTIPLY'
nt.links.new(cr.outputs['Color'], spk.inputs[0]); nt.links.new(prof.outputs[0], spk.inputs[1])
base = nt.nodes.new('ShaderNodeMath'); base.operation = 'MULTIPLY_ADD'
nt.links.new(prof.outputs[0], base.inputs[0]); base.inputs[1].default_value = 0.06; nt.links.new(spk.outputs[0], base.inputs[2])
gain = nt.nodes.new('ShaderNodeValue'); gain.outputs[0].default_value = 3.6
gm = nt.nodes.new('ShaderNodeMath'); gm.operation = 'MULTIPLY'; nt.links.new(base.outputs[0], gm.inputs[0]); nt.links.new(gain.outputs[0], gm.inputs[1])
em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*CYAN, 1)
nt.links.new(gm.outputs[0], em.inputs['Strength'])
out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], out.inputs[0])
face_gain = gain

# core wall seen from inside: dark glass boundary, faint rim glow far down the tunnel,
# fine longitudinal draw striations, glossy so it reflects the rays
m_wall = bpy.data.materials.new('core_wall'); m_wall.use_nodes = True
nt = m_wall.node_tree; nt.nodes.clear()
tc = nt.nodes.new('ShaderNodeTexCoord')
mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (40, 0.6, 40)
nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 2.0
nt.links.new(mp.outputs[0], nz.inputs['Vector'])
crw = nt.nodes.new('ShaderNodeValToRGB'); crw.color_ramp.elements[0].position = 0.42; crw.color_ramp.elements[1].position = 0.62
nt.links.new(nz.outputs['Fac'], crw.inputs['Fac'])
lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
rim = nt.nodes.new('ShaderNodeMath'); rim.operation = 'MULTIPLY_ADD'
nt.links.new(crw.outputs['Color'], rim.inputs[0]); rim.inputs[1].default_value = 0.10; rim.inputs[2].default_value = 0.04
rim2 = nt.nodes.new('ShaderNodeMath'); rim2.operation = 'MULTIPLY'
nt.links.new(rim.outputs[0], rim2.inputs[0]); nt.links.new(lw.outputs['Facing'], rim2.inputs[1])
rim3 = nt.nodes.new('ShaderNodeMath'); rim3.operation = 'MULTIPLY'; rim3.inputs[1].default_value = 0.7
nt.links.new(rim2.outputs[0], rim3.inputs[0])
emw = nt.nodes.new('ShaderNodeEmission'); emw.inputs['Color'].default_value = (0.10, 0.45, 0.85, 1)
nt.links.new(rim3.outputs[0], emw.inputs['Strength'])
gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.10
gl.inputs['Color'].default_value = (0.35, 0.55, 0.7, 1)
fr = nt.nodes.new('ShaderNodeFresnel'); fr.inputs['IOR'].default_value = 1.6
tr = nt.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (0.0, 0.0, 0.0, 1)
mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(fr.outputs[0], mx.inputs[0])
dk = nt.nodes.new('ShaderNodeBsdfDiffuse'); dk.inputs['Color'].default_value = (0.004, 0.006, 0.009, 1)
nt.links.new(dk.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2])
ad = nt.nodes.new('ShaderNodeAddShader'); nt.links.new(mx.outputs[0], ad.inputs[0]); nt.links.new(emw.outputs[0], ad.inputs[1])
out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(ad.outputs[0], out.inputs[0])

# ray material: dim continuous ray + bright pulses travelling forward (comet shaped)
SPEED, PER = 2.6, 13.0
def ray_mat(name, col, peak):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    fv = frame_value(nt)
    t = nt.nodes.new('ShaderNodeMath'); t.operation = 'MULTIPLY'; t.inputs[1].default_value = SPEED
    nt.links.new(fv.outputs[0], t.inputs[0])
    d = nt.nodes.new('ShaderNodeMath'); d.operation = 'SUBTRACT'
    nt.links.new(sep.outputs[1], d.inputs[0]); nt.links.new(t.outputs[0], d.inputs[1])
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    u = nt.nodes.new('ShaderNodeMath'); u.operation = 'MULTIPLY_ADD'; u.inputs[1].default_value = 1.0 / PER
    nt.links.new(d.outputs[0], u.inputs[0]); nt.links.new(oi.outputs['Random'], u.inputs[2])
    fx = nt.nodes.new('ShaderNodeMath'); fx.operation = 'FRACT'; nt.links.new(u.outputs[0], fx.inputs[0])
    pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 6.0
    nt.links.new(fx.outputs[0], pw.inputs[0])
    st = nt.nodes.new('ShaderNodeMath'); st.operation = 'MULTIPLY_ADD'; st.inputs[1].default_value = peak; st.inputs[2].default_value = 0.35
    nt.links.new(pw.outputs[0], st.inputs[0])
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*col, 1)
    nt.links.new(st.outputs[0], em.inputs['Strength'])
    out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], out.inputs[0])
    return m

ray_cols = [(0.20, 0.75, 1.0), (0.35, 0.85, 1.0), (0.12, 0.55, 1.0), (0.6, 0.92, 1.0)]
ray_mats = [ray_mat(f'ray{i}', c, 45.0 if i != 3 else 30.0) for i, c in enumerate(ray_cols)]

# ---------------- the fibre ----------------
lathe('core_tunnel', [(R_CORE, -0.02), (R_CORE, Y_END + 0.5)], seg=160, mat=m_wall, flip=True)
disc('core_face', 0.0, R_CORE, 0.0, m_face, seg=160)
disc('cladding_face', R_CORE, R_CLAD, 0.0, m_clad)
disc('epoxy_ring', R_CLAD, R_BORE, 0.02, m_epoxy)
lathe('cladding_outer', [(R_CLAD, 0.0), (R_CLAD, 300.0)], seg=96, mat=m_clad)
# far end face, seen from inside: lights up at the end of the ride
m_endf = bpy.data.materials.new('end_face'); m_endf.use_nodes = True
e_em = m_endf.node_tree.nodes.new('ShaderNodeEmission'); e_em.inputs['Color'].default_value = (0.75, 0.93, 1.0, 1)
m_endf.node_tree.links.new(e_em.outputs[0], m_endf.node_tree.nodes['Material Output'].inputs[0])
for f, v in ((1, 0.4), (70, 1.5), (78, 8.0), (82, 60.0), (84, 400.0)):
    e_em.inputs['Strength'].default_value = v; e_em.inputs['Strength'].keyframe_insert('default_value', frame=f)
disc('far_face', 0.0, R_CORE * 1.01, Y_END, m_endf, normal_neg_y=True)

# graded-index rays: ellipses in cross-section, same period for all (no modal dispersion)
STEP = 0.2
for k in range(24):
    a = random.uniform(0.32, 0.93); b = random.uniform(0.26, 0.93)
    if random.random() < 0.3: b = a          # circular helix (skew ray)
    phi = random.uniform(0, math.pi); th0 = random.uniform(0, 2 * math.pi)
    sgn = 1 if k % 2 else -1
    pts = []
    y = 0.0
    while y <= Y_END:
        th = th0 + sgn * 2 * math.pi * y / P
        ex, ez = a * math.cos(th), b * math.sin(th)
        x = ex * math.cos(phi) - ez * math.sin(phi); z = ex * math.sin(phi) + ez * math.cos(phi)
        pts.append((x, y, z)); y += STEP
    cd = bpy.data.curves.new(f'ray{k}', 'CURVE'); cd.dimensions = '3D'
    cd.bevel_depth = 0.003 if k % 4 else 0.0048; cd.bevel_resolution = 2
    sp = cd.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts): p.co = (*c, 1)
    o = bpy.data.objects.new(f'ray{k}', cd); coll.objects.link(o)
    cd.materials.append(ray_mats[k % 4])

# Rayleigh scattering centres: tiny faint glints inside the core
m_spk = bpy.data.materials.new('scatter'); m_spk.use_nodes = True
sp_em = m_spk.node_tree.nodes.new('ShaderNodeEmission'); sp_em.inputs['Color'].default_value = (0.5, 0.85, 1.0, 1); sp_em.inputs['Strength'].default_value = 6.0
m_spk.node_tree.links.new(sp_em.outputs[0], m_spk.node_tree.nodes['Material Output'].inputs[0])
bm = bmesh.new()
for i in range(900):
    r = math.sqrt(random.uniform(0.02, 0.94)); a = random.uniform(0, 2 * math.pi); y = random.uniform(0.5, Y_END)
    rad = random.uniform(0.0025, 0.0065)
    res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rad)
    bmesh.ops.translate(bm, verts=res['verts'], vec=(r * math.cos(a), y, r * math.sin(a)))
me = bpy.data.meshes.new('scatter'); bm.to_mesh(me); bm.free(); me.materials.append(m_spk)
for p_ in me.polygons: p_.use_smooth = True
coll.objects.link(bpy.data.objects.new('scatter', me))

# ---------------- duplex LC connector (macro product shot) ----------------
def lc(x0, hero):
    parts = []
    # ferrule: domed PC polish, chamfer, long barrel into the housing
    prof = [(R_BORE, 0.0), (10, 0.12), (18, 0.45), (22.5, 1.2), (24.4, 2.6), (R_FER, 4.0), (R_FER, 260.0)]
    fe = lathe('ferrule', prof, seg=128, mat=m_ferrule); fe.location.x = x0
    me = fe.data; me.materials.append(m_tip)
    for p in me.polygons:
        if p.center.y < 3.0: p.material_index = 1
    # housing: square body Ø4.5 mm, front at 2.1 mm behind the tip
    hb = box('lc_body', (180, 470, 180), (x0, 84 + 235, 0), m_house, bevel=14, segs=4, coll=coll)
    nose = disc('lc_bore', R_FER + 0.5, 34, 83.5, m_epoxy_dark, seg=96); nose.location.x = x0
    # latch arm rising to the back, with its thumb trigger
    la = box('lc_latch', (66, 250, 14), (x0, 225, 116), m_house, bevel=5, segs=2, coll=coll)
    la.rotation_euler.x = math.radians(11.5)
    tg = box('lc_trigger', (84, 70, 44), (x0, 372, 150), m_house, bevel=8, segs=3, coll=coll)
    for i in range(4):
        box('lc_grip', (86, 6, 8), (x0, 350 + i * 14, 174), m_house2, bevel=2, coll=coll)
    # boot with strain-relief ribs + aqua jacket (OM3/OM4 colour code)
    rib = []
    y = 554
    for i in range(12):
        r = 82 - i * 2.8
        rib += [(r, y), (r - 6, y + 18), (r - 6, y + 30), (r, y + 40)]
        y += 42
    bt = lathe('lc_boot', [(88, 554)] + rib + [(46, y + 10)], seg=72, mat=m_house2); bt.location.x = x0
    jk = lathe('jacket', [(40, y), (40, 6000)], seg=48, mat=m_jacket); jk.location.x = x0
    return [fe, hb, nose, la, tg, bt, jk]

# The rear patch cord ferrule sits in the zirconia split sleeve of an LC keystone coupler
# (same geometry as the end of scene A: the camera arrives through the coupler aperture).
fe = lathe('ferrule', [(R_BORE, 0.0), (10, 0.12), (18, 0.45), (22.5, 1.2), (24.4, 2.6), (R_FER, 4.0), (R_FER, 520.0)], seg=128, mat=m_ferrule)
fe.data.materials.append(m_tip)
for p_ in fe.data.polygons:
    if p_.center.y < 3.0: p_.material_index = 1
def split_tube(name, rin, rout, y0, y1, mat, gap_deg, seg=160):
    bm = bmesh.new(); g = math.radians(gap_deg) / 2
    a0, a1 = math.pi / 2 + g, math.pi / 2 + 2 * math.pi - g
    def ring(r, y): return [bm.verts.new((r * math.cos(a0 + (a1 - a0) * i / seg), y, r * math.sin(a0 + (a1 - a0) * i / seg))) for i in range(seg + 1)]
    oi, oo, ei, eo = ring(rin, y0), ring(rout, y0), ring(rin, y1), ring(rout, y1)
    for a, b in ((oo, eo), (ei, oi), (oi, oo), (eo, ei)):
        for i in range(seg): bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    for k in (0, -1): bm.faces.new((oi[k], oo[k], eo[k], ei[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat); o = bpy.data.objects.new(name, me); coll.objects.link(o); return o
m_sleeve = principled('zirconia_sleeve', (0.80, 0.78, 0.74), rough=0.2)
m_sleeve.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value = 0.15
split_tube('split_sleeve', 25.04, 30.0, -432.0, 480.0, m_sleeve, 1.0)
lathe('sleeve_holder', [(31.2, -432.0), (31.2, 480.0)], seg=96, mat=principled('holder', (0.012, 0.16, 0.18), rough=0.45))
# coupler aperture glow far behind the camera (lights the sleeve mouth like in scene A)
disc('ap_glow', 64.0, 144.0, -432.0, principled('ap_glow', (0.012, 0.16, 0.18), rough=0.45, emit=(0.1, 0.7, 1.0), emit_strength=0.3), normal_neg_y=False)
pl = bpy.data.lights.new('sleeve_light', 'POINT'); pl.energy = 7000.0; pl.shadow_soft_size = 3.2; pl.color = (0.45, 0.85, 1.0)
plo = bpy.data.objects.new('sleeve_light', pl); coll.objects.link(plo); plo.location = (0, -112.0, 0); plo.visible_camera = False

# ---------------- lights (studio, macro) ----------------
def area(name, loc, target, power, size, color):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = power; ld.size = size; ld.color = color
    lo = bpy.data.objects.new(name, ld); coll.objects.link(lo); lo.location = loc
    lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
# area('key', (-900, -500, 1100), (60, 200, 0), 9.0e6, 900, (1.0, 0.96, 0.92))
# area('rim', (700, 1600, 500), (100, 300, 0), 6.0e6, 700, (0.55, 0.85, 1.0))
# area('fill', (600, -1200, 200), (0, 100, 0), 1.6e6, 1200, (0.8, 0.88, 1.0))
# area('kick', (-300, 2200, -40), (0, 400, 0), 2.5e6, 500, (0.3, 0.75, 1.0))

# ---------------- camera: one straight ride ----------------
cd = bpy.data.cameras.new('CAM'); cam = bpy.data.objects.new('CAM', cd); coll.objects.link(cam); s.camera = cam
cd.clip_start = 0.01; cd.clip_end = 20000; cd.sensor_fit = 'AUTO'
cd.dof.use_dof = True
foc = bpy.data.objects.new('FOCUS', None); coll.objects.link(foc); cd.dof.focus_object = foc

def lerp(a, b, t): return a + (b - a) * t
def ease(t): return t * t * (3 - 2 * t)

for f in range(1, F + 1):
    if f <= 25:                       # inside the split sleeve, straight onto the ferrule face
        t = (f - 1) / 24.0
        d = 160.0 * (0.55 / 160.0) ** t
        pos = Vector((0, -d, 0)); look = Vector((0, 10, 0))
        lens = lerp(30, 26, ease(max(0, (f - 19) / 6))); fst = 60
    elif f <= 76:                     # inside the core, constant speed
        t = (f - 26) / 50.0
        pos = Vector((0, lerp(0.6, 62.0, t), 0)); look = pos + Vector((0, 10, 0))
        lens = lerp(26, 22, min(1, (f - 26) / 6)); fst = 200
    else:                             # last metres: accelerate into the far face
        t = (f - 76) / 8.0
        pos = Vector((0, lerp(62.0, 77.3, t ** 1.6), 0)); look = pos + Vector((0, 10, 0))
        lens = 22; fst = 200
    cam.location = pos
    cam.rotation_euler = (look - pos).to_track_quat('-Z', 'Z').to_euler()
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
    cd.lens = lens; cd.keyframe_insert('lens', frame=f)
    cd.dof.aperture_fstop = fst; cd.dof.keyframe_insert('aperture_fstop', frame=f)
    foc.location = (0, 0, 0) if f <= 25 else (0, pos.y + 8, 0)
    foc.keyframe_insert('location', frame=f)

out = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else os.path.join(os.path.dirname(__file__), 'B_fibre.blend')
bpy.ops.wm.save_as_mainfile(filepath=out)
print('SAVED', out)
