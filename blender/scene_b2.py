"""Scene B (v2) — realistic Cat6 U/UTP cable interior, 1 unit = 1 mm.
4 twisted pairs (T568 colours, unique pair lays), cross separator twisting with the core lay,
rip cord, translucent blue PVC jacket lit from outside. Camera rides in the orange pair's
compartment, straight, rotating only with the core lay. At the end the jacket stops, pairs
untwist into T568B order and enter a clear RJ45 plug with gold contacts."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(__file__))
import bpy, bmesh
from mathutils import Vector
from common import reset, new_coll, principled

random.seed(5)
s = reset()
s.cycles.samples = 64
s.cycles.transmission_bounces = 8
s.cycles.max_bounces = 10
w = s.world.node_tree.nodes['Background']
w.inputs[0].default_value = (0.012, 0.014, 0.02, 1); w.inputs[1].default_value = 1.0
coll = new_coll('CAT6')

# ---------------- dimensions (mm) ----------------
R_IN = 2.50          # jacket inner radius (OD 6.0, wall 0.5)
R_OUT = 3.00
INS_R = 0.49         # insulation radius (Ø 0.98)
PAIR_R = 1.40        # pair axis distance from cable axis
CORE_LAY = 110.0     # core (cable) lay length
LJ = 60.0            # jacket ends here
Y_U0, Y_U1 = LJ - 3.0, LJ + 10.0     # untwist zone
PIN_PITCH = 1.02
PAIRS = [  # name, solid colour, pair lay (mm), quadrant
    ('blue',   (0.02, 0.12, 0.62), 10.4, 0),
    ('orange', (0.85, 0.24, 0.02), 12.2, 3),
    ('green',  (0.04, 0.40, 0.10), 14.6, 2),
    ('brown',  (0.24, 0.10, 0.04), 17.0, 1),
]
WHITE = (0.80, 0.80, 0.77)
# T568B: pin -> (pair, which) ; which 0 = white/stripe, 1 = solid
T568B = {1: ('orange', 0), 2: ('orange', 1), 3: ('green', 0), 4: ('blue', 1), 5: ('blue', 0), 6: ('green', 1), 7: ('brown', 0), 8: ('brown', 1)}
PIN_OF = {v: k for k, v in T568B.items()}

def sm(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

def core_angle(y):
    return 2 * math.pi * y / CORE_LAY

def twisted(pname, lay, quad, which, y):
    a = math.radians(45 + 90 * quad) + core_angle(y)
    c = Vector((PAIR_R * math.cos(a), y, PAIR_R * math.sin(a)))
    ph = 2 * math.pi * y / lay + which * math.pi
    return c + Vector((INS_R * math.cos(ph), 0, INS_R * math.sin(ph)))

def conductor(pname, lay, quad, which, y):
    p = twisted(pname, lay, quad, which, min(y, Y_U0) if y > Y_U0 else y)
    if y <= Y_U0:
        return p
    # untwist: keep following the (slowing) helix, blend toward the flat T568B row
    tw = twisted(pname, lay * (1 + 6 * sm((y - Y_U0) / (Y_U1 - Y_U0))), quad, which, y)
    pin = PIN_OF[(pname, which)]
    flat = Vector(((pin - 4.5) * PIN_PITCH, y, 0.0))
    return tw.lerp(flat, sm((y - Y_U0) / (Y_U1 - Y_U0)))

def tube(name, fn, y0, y1, steps, radius, segs=20, inner=0.0):
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
    pts = [fn(y0 + (y1 - y0) * i / (steps - 1)) for i in range(steps)]
    rings, prev_n = [], None
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, steps - 1)] - pts[max(i - 1, 0)]).normalized()
        n = t.cross(Vector((0, 0, 1))) if prev_n is None else (prev_n - t * prev_n.dot(t))
        n.normalize(); b = t.cross(n); prev_n = n
        rings.append([bm.verts.new(p + (n * math.cos(2 * math.pi * k / segs) + b * math.sin(2 * math.pi * k / segs)) * radius) for k in range(segs)])
    for i in range(steps - 1):
        for k in range(segs):
            f = bm.faces.new((rings[i][k], rings[i][(k + 1) % segs], rings[i + 1][(k + 1) % segs], rings[i + 1][k]))
            for loop, (ii, kk) in zip(f.loops, ((i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k))):
                loop[uv].uv = (kk / segs, ii / (steps - 1))
    for ring, flip in ((rings[0], True), (rings[-1], False)):
        if inner > 0:
            cen = sum((v.co for v in ring), Vector()) / len(ring)
            inn = [bm.verts.new(cen + (v.co - cen) * (inner / radius)) for v in ring]
            for k in range(segs):
                q = (ring[k], ring[(k + 1) % segs], inn[(k + 1) % segs], inn[k])
                bm.faces.new(q[::-1] if flip else q)
        else:
            bm.faces.new(ring[::-1] if flip else ring)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    return o

def insulation_mat(name, col, stripe=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = N['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.32
    b.inputs['Specular IOR Level'].default_value = 0.55
    b.inputs['Subsurface Weight'].default_value = 0.08
    b.inputs['Subsurface Radius'].default_value = (0.3, 0.2, 0.15)
    b.inputs['Subsurface Scale'].default_value = 0.2
    if stripe:
        tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['UV'], sep.inputs[0])
        # stripe band around the circumference (u), 28% of the perimeter
        st = N.new('ShaderNodeMath'); st.operation = 'LESS_THAN'; st.inputs[1].default_value = 0.28
        L.new(sep.outputs['X'], st.inputs[0])
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(st.outputs[0], mx.inputs['Factor'])
        mx.inputs['A'].default_value = (*col, 1); mx.inputs['B'].default_value = (*stripe, 1)
        L.new(mx.outputs['Result'], b.inputs['Base Color'])
    else:
        b.inputs['Base Color'].default_value = (*col, 1)
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40; nz.inputs['Detail'].default_value = 6
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.03
    L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    return m

# ---------------- conductors ----------------
M_cu = principled('copper', (0.95, 0.55, 0.36), rough=0.22, metal=1.0)
for pname, col, lay, quad in PAIRS:
    for which in (0, 1):
        m = insulation_mat(f'ins_{pname}_{which}', WHITE if which == 0 else col, stripe=col if which == 0 else None)
        o = tube(f'{pname}_{"w" if which == 0 else "s"}', lambda y, a=(pname, lay, quad, which): conductor(*a, y), -2.0, LJ + 26.0, 1400, INS_R * 0.985, inner=0.29)
        o.data.materials.append(m)
        cu = tube(f'cu_{pname}_{which}', lambda y, a=(pname, lay, quad, which): conductor(*a, y), -2.02, LJ + 26.02, 1400, 0.2825, 12)
        cu.data.materials.append(M_cu)

# ---------------- cross separator (natural PE), twisting with the core lay ----------------
M_sep = principled('separator', (0.86, 0.86, 0.82), rough=0.35, transmission=0.3, ior=1.5)
bm = bmesh.new(); steps = 700; T = 0.40
for arm in range(4):
    rows = []
    for i in range(steps):
        y = -2.0 + (LJ - 1.0 + 2.0) * i / (steps - 1)
        a = math.radians(90 * arm) + core_angle(y)
        d = Vector((math.cos(a), 0, math.sin(a))); nrm = Vector((-math.sin(a), 0, math.cos(a)))
        c0 = Vector((0, y, 0)); c1 = c0 + d * (R_IN - 0.06)
        rows.append([bm.verts.new(c0 + nrm * T / 2), bm.verts.new(c1 + nrm * T / 2), bm.verts.new(c1 - nrm * T / 2), bm.verts.new(c0 - nrm * T / 2)])
    for i in range(steps - 1):
        for k in range(4):
            bm.faces.new((rows[i][k], rows[i][(k + 1) % 4], rows[i + 1][(k + 1) % 4], rows[i + 1][k]))
    bm.faces.new(rows[0][::-1])
me = bpy.data.meshes.new('separator'); bm.to_mesh(me); bm.free()
sep = bpy.data.objects.new('separator', me); coll.objects.link(sep); sep.data.materials.append(M_sep)

# ---------------- rip cord (polyester multi-yarn) ----------------
M_rip = principled('ripcord', (0.86, 0.80, 0.62), rough=0.7)
for strand in range(3):
    def rip(y, s_=strand):
        a = math.radians(45 + 90 * 2 + 33) + core_angle(y)
        base = Vector(((R_IN - 0.22) * math.cos(a), y, (R_IN - 0.22) * math.sin(a)))
        ph = 2 * math.pi * y / 3.0 + s_ * 2.1
        return base + Vector((0.07 * math.cos(ph), 0, 0.07 * math.sin(ph)))
    o = tube(f'ripcord{strand}', rip, -2.0, LJ - 0.5, 900, 0.07, 8); o.data.materials.append(M_rip)

# ---------------- jacket: translucent blue PVC, lit from outside ----------------
mj = principled('jacket_pvc', (0.03, 0.14, 0.50), rough=0.38, spec=0.5)
nt = mj.node_tree; N = nt.nodes; L = nt.links; pbj = N['Principled BSDF']
nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3; nz.inputs['Detail'].default_value = 8
bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.05
L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], pbj.inputs['Normal'])
bm = bmesh.new()
WIN0 = 6.0           # cutaway window starts here
def ring_angles(y, n=120):
    if y < WIN0: return [2 * math.pi * k / n for k in range(n + 1)]          # closed ring
    a0, a1 = math.radians(90 + 72), math.radians(90 + 360 - 72)           # open on top (window 144 deg)
    return [a0 + (a1 - a0) * k / n for k in range(n + 1)]
def jacket_part(y0, y1, nrings, closed):
    rows_in, rows_out = [], []
    for i in range(nrings):
        y = y0 + (y1 - y0) * i / (nrings - 1)
        angs = ring_angles(y0 + 1e-3 if closed else y1 - 1e-3)
        rows_in.append([bm.verts.new((R_IN * math.cos(a), y, R_IN * math.sin(a))) for a in angs])
        rows_out.append([bm.verts.new((R_OUT * math.cos(a), y, R_OUT * math.sin(a))) for a in angs])
    n = len(rows_in[0])
    for rows, flip in ((rows_in, True), (rows_out, False)):
        for i in range(nrings - 1):
            for k in range(n - 1):
                q = (rows[i][k], rows[i][k + 1], rows[i + 1][k + 1], rows[i + 1][k])
                bm.faces.new(q[::-1] if flip else q)
    for i in (0, nrings - 1):   # end faces (cut faces of the PVC wall)
        for k in range(n - 1):
            bm.faces.new((rows_in[i][k], rows_in[i][k + 1], rows_out[i][k + 1], rows_out[i][k]))
    if not closed:              # window edges
        for i in range(nrings - 1):
            for k in (0, n - 1):
                bm.faces.new((rows_in[i][k], rows_in[i + 1][k], rows_out[i + 1][k], rows_out[i][k]))
jacket_part(-2.0, WIN0, 40, True)
jacket_part(WIN0, LJ, 300, False)
me = bpy.data.meshes.new('jacket'); bm.to_mesh(me); bm.free()
for p in me.polygons: p.use_smooth = True
jk = bpy.data.objects.new('jacket', me); coll.objects.link(jk); jk.data.materials.append(mj)

# ---------------- clear RJ45 plug + gold contacts ----------------
M_pc = principled('polycarbonate', (0.95, 0.97, 1.0), rough=0.18, transmission=1.0, ior=1.58)
# cutaway plug: floor, two side walls and the nose; open on top and at the cable entry
def slab(name, sx, sy, sz, cx, cy, cz):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = v.co.x * sx + cx; v.co.y = v.co.y * sy + cy; v.co.z = v.co.z * sz + cz
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll.objects.link(o); o.data.materials.append(M_pc)
    bv = o.modifiers.new('bev', 'BEVEL'); bv.width = 0.25; bv.segments = 2
    return o
slab('plug_floor', 11.7, 22.0, 1.0, 0, LJ + 13.0, -1.3)
slab('plug_side_l', 1.0, 22.0, 6.0, -5.35, LJ + 13.0, 1.2)
slab('plug_side_r', 1.0, 22.0, 6.0, 5.35, LJ + 13.0, 1.2)
slab('plug_nose', 11.7, 1.2, 6.0, 0, LJ + 23.4, 1.2)
M_gold = principled('gold_contact', (1.0, 0.74, 0.34), rough=0.16, metal=1.0)
for pin in range(1, 9):
    x = (pin - 4.5) * PIN_PITCH
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = v.co.x * 0.3 + x; v.co.y = v.co.y * 3.2 + LJ + 20.5; v.co.z = v.co.z * 3.0 + 1.6
    me = bpy.data.meshes.new(f'pin{pin}'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(f'pin{pin}', me); coll.objects.link(o); o.data.materials.append(M_gold)

# studio lighting (macro product shot)
def area(name, loc, target, energy, size, col=(1, 1, 1)):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld); coll.objects.link(lo); lo.location = loc
    lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
area('key', (-14, 20, 26), (0, 30, 0), 9000, 30, (1.0, 0.96, 0.9))
area('fill', (18, 0, 10), (0, 20, 0), 2500, 25, (0.8, 0.88, 1.0))
area('rim', (0, 90, 12), (0, 50, 0), 1500, 20, (0.6, 0.8, 1.0))
area('front', (0, -30, 4), (0, 0, 0), 2500, 20, (1.0, 0.97, 0.92))
# dark desk surface far below for a subtle reflection
bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 40, -9))
desk = bpy.context.object; desk.data.materials.append(principled('desk_dark', (0.02, 0.022, 0.026), rough=0.35))
for c_ in list(desk.users_collection): c_.objects.unlink(desk)
coll.objects.link(desk)

# ---------------- camera: one direction, macro dolly ----------------
cd = bpy.data.cameras.new('CAM'); cam = bpy.data.objects.new('CAM', cd); coll.objects.link(cam); s.camera = cam
cd.lens = 50; cd.clip_start = 0.05; cd.clip_end = 2000
cd.dof.use_dof = True; cd.dof.aperture_fstop = 0.8
foc = bpy.data.objects.new('FOCUS', None); coll.objects.link(foc); cd.dof.focus_object = foc
tgt = bpy.data.objects.new('LOOK', None); coll.objects.link(tgt)
tr = cam.constraints.new('TRACK_TO'); tr.target = tgt; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
F = 84; s.frame_start = 1; s.frame_end = F
KEYS = [  # frame, camera, look-at
    (1,  (0.0, -26.0, 0.9),  (0.0, 0.0, 0.0)),
    (14, (0.0, -12.0, 1.6),  (0.0, 0.0, 0.0)),
    (28, (2.2, -1.0, 11.0),  (0.0, 12.0, 0.0)),
    (66, (2.2, LJ - 24.0, 10.0), (0.0, LJ - 12.0, 0.0)),
    (78, (1.2, LJ - 16.0, 9.0), (0.0, LJ + 2.0, 0.0)),
    (84, (0.4, LJ + 1.0, 9.5),  (0.0, LJ + 16.0, 0.4)),
]
for f, c, l in KEYS:
    cam.location = c; cam.keyframe_insert('location', frame=f)
    tgt.location = l; tgt.keyframe_insert('location', frame=f)
    foc.location = l; foc.keyframe_insert('location', frame=f)
for ob in (cam, tgt, foc):
    try:
        for fc in ob.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'
    except Exception: pass

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(__file__), 'B_cable_cat6.blend'))
print('SAVED B2')
