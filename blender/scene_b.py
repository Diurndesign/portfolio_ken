"""Scene B — inside a Cat6 cable: four twisted pairs, data pulses, exit into light."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(__file__))
import bpy, bmesh
from mathutils import Vector, Matrix
from common import *

random.seed(3)
s = reset()
s.cycles.samples = 20
s.render.use_motion_blur = False
s.render.motion_blur_shutter = 0.22
s.world.node_tree.nodes['Background'].inputs[0].default_value = (0.0, 0.0, 0.0, 1)

L = 14.0          # tunnel length (scene units, scaled-up cable)
R_JACKET = 0.80
RP = 0.60         # pair centre radius
RW = 0.060        # wire offset inside a pair
WR = 0.057        # wire radius
PC = 22.0         # cable lay (pairs twisting around axis)
NP = 12
LAYS = [0.55, 0.62, 0.7, 0.78, 0.66, 0.59]
FLARE0 = L - 3.0

coll = new_coll('CABLE')

def smooth(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

def wire_path(k, j, y):
    fl = smooth((y - FLARE0) / 3.2)
    tp = 2 * math.pi * y / PC + k * 2 * math.pi / NP
    rp = RP + fl * 0.9 + fl * fl * 1.2
    c = Vector((rp * math.cos(tp), y, rp * math.sin(tp)))
    lay = LAYS[k % len(LAYS)] * (1 + fl * 1.5)
    ph = 2 * math.pi * y / lay + j * math.pi
    rw = RW * (1 + fl * 0.3)
    return c + Vector((rw * math.cos(ph), 0, rw * math.sin(ph)))

def tube_mesh(name, fn, y0, y1, steps, radius, segs=14):
    bm = bmesh.new()
    pts = [fn(y0 + (y1 - y0) * i / (steps - 1)) for i in range(steps)]
    rings = []
    prev_n = None
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, steps - 1)] - pts[max(i - 1, 0)]).normalized()
        if prev_n is None:
            n = t.cross(Vector((0, 0, 1)))
            if n.length < 1e-4: n = t.cross(Vector((1, 0, 0)))
            n.normalize()
        else:
            n = (prev_n - t * prev_n.dot(t)).normalized()
        b = t.cross(n)
        prev_n = n
        ring = []
        for sgi in range(segs):
            a = 2 * math.pi * sgi / segs
            ring.append(bm.verts.new(p + (n * math.cos(a) + b * math.sin(a)) * radius))
        rings.append(ring)
    for i in range(steps - 1):
        for sgi in range(segs):
            a, b2 = rings[i][sgi], rings[i][(sgi + 1) % segs]
            c, d = rings[i + 1][(sgi + 1) % segs], rings[i + 1][sgi]
            bm.faces.new((a, b2, c, d))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    return o

# ---------- wire material: glossy PVC + stripe bands + travelling data pulses ----------
def wire_mat(name, col, stripe=None, pulse_col=(0.2, 0.8, 1.0), pulse_on=True):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; Lk = nt.links
    b = N['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.24
    b.inputs['Specular IOR Level'].default_value = 0.6
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); Lk.new(tc.outputs['Object'], sep.inputs[0])
    if stripe:
        wv = N.new('ShaderNodeMath'); wv.operation = 'PINGPONG'; wv.inputs[1].default_value = 0.11
        Lk.new(sep.outputs['Y'], wv.inputs[0])
        gt = N.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.065
        Lk.new(wv.outputs[0], gt.inputs[0])
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; Lk.new(gt.outputs[0], mx.inputs['Factor'])
        mx.inputs['A'].default_value = (*col, 1); mx.inputs['B'].default_value = (*stripe, 1)
        Lk.new(mx.outputs['Result'], b.inputs['Base Color'])
    else:
        b.inputs['Base Color'].default_value = (*col, 1)
    # fine extrusion texture (bump) for realism
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 180; nz.inputs['Detail'].default_value = 4
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.08
    Lk.new(nz.outputs['Fac'], bp.inputs['Height']); Lk.new(bp.outputs[0], b.inputs['Normal'])
    if pulse_on:
        fr = N.new('ShaderNodeValue'); frame_driver(fr)
        oi = N.new('ShaderNodeObjectInfo')
        # u = Y*0.22 - frame*0.035 + rand
        a = N.new('ShaderNodeMath'); a.operation = 'MULTIPLY'; a.inputs[1].default_value = 0.16; Lk.new(sep.outputs['Y'], a.inputs[0])
        bf = N.new('ShaderNodeMath'); bf.operation = 'MULTIPLY'; bf.inputs[1].default_value = -0.045; Lk.new(fr.outputs[0], bf.inputs[0])
        ad = N.new('ShaderNodeMath'); ad.operation = 'ADD'; Lk.new(a.outputs[0], ad.inputs[0]); Lk.new(bf.outputs[0], ad.inputs[1])
        ad2 = N.new('ShaderNodeMath'); ad2.operation = 'ADD'; Lk.new(ad.outputs[0], ad2.inputs[0]); Lk.new(oi.outputs['Random'], ad2.inputs[1])
        fx = N.new('ShaderNodeMath'); fx.operation = 'FRACT'; Lk.new(ad2.outputs[0], fx.inputs[0])
        # soft packet: bright head, trailing tail
        mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.0; mr.inputs['From Max'].default_value = 0.035
        mr.inputs['To Min'].default_value = 1.0; mr.inputs['To Max'].default_value = 0.0; mr.clamp = True
        Lk.new(fx.outputs[0], mr.inputs['Value'])
        pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 3.0; Lk.new(mr.outputs['Result'], pw.inputs[0])
        st = N.new('ShaderNodeMath'); st.operation = 'MULTIPLY'; st.inputs[1].default_value = 7.0; Lk.new(pw.outputs[0], st.inputs[0])
        b.inputs['Emission Color'].default_value = (*pulse_col, 1)
        Lk.new(st.outputs[0], b.inputs['Emission Strength'])
    return m

ORANGE = (0.85, 0.22, 0.015); GREEN = (0.03, 0.42, 0.08); BLUE = (0.015, 0.1, 0.62); BROWN = (0.22, 0.085, 0.03); WHITE = (0.78, 0.78, 0.74)
SLATE = (0.28, 0.3, 0.32); RED = (0.6, 0.03, 0.03); BLACK = (0.02, 0.02, 0.022); YELLOW = (0.8, 0.6, 0.02); VIOLET = (0.25, 0.05, 0.4)
PRIM = [WHITE, RED, BLACK, YELLOW, WHITE, RED, BLACK, YELLOW, WHITE, RED, BLACK, VIOLET]
SECO = [BLUE, ORANGE, GREEN, BROWN, SLATE, BLUE, ORANGE, GREEN, BROWN, SLATE, BLUE, ORANGE]
PCOL = [(0.15, 0.7, 1.0), (1.0, 0.55, 0.15), (0.3, 1.0, 0.45), (1.0, 0.6, 0.25), (0.6, 0.85, 1.0)]
for k in range(NP):
    for j in range(2):
        col = SECO[k] if j == 0 else PRIM[k]
        m = wire_mat(f'w{k}{j}', col, stripe=None if j == 0 else (SECO[k] if PRIM[k] in (WHITE, YELLOW) else None), pulse_col=(0.08, 0.7, 1.0) if k % 2 else (0.35, 0.95, 1.0), pulse_on=(j == 0 and k % 3 != 1))
        o = tube_mesh(f'wire{k}{j}', lambda y, k=k, j=j: wire_path(k, j, y), -0.5, L + 4.0, 700, WR * (1.0 if j == 0 else 0.985))
        o.data.materials.append(m)

# jacket (seen from inside): translucent blue PVC, light leaking through
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=R_JACKET, depth=FLARE0 + 1.2 + 0.5, location=(0, (FLARE0 + 1.2 - 0.5) / 2, 0), rotation=(math.pi / 2, 0, 0))
jk = bpy.context.object; jk.name = 'jacket'; move_to(jk, coll)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.delete(type='ONLY_FACE') if False else None
bpy.ops.object.mode_set(mode='OBJECT')
# remove caps
bm = bmesh.new(); bm.from_mesh(jk.data)
caps = [f for f in bm.faces if len(f.verts) > 4]
bmesh.ops.delete(bm, geom=caps, context='FACES')
bm.to_mesh(jk.data); bm.free()
for p in jk.data.polygons: p.use_smooth = True
mj = bpy.data.materials.new('jacket'); mj.use_nodes = True
nt = mj.node_tree; N = nt.nodes; Lk = nt.links; b = N['Principled BSDF']
b.inputs['Base Color'].default_value = (0.008, 0.03, 0.11, 1); b.inputs['Roughness'].default_value = 0.35
tc = N.new('ShaderNodeTexCoord')
nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.5; nz.inputs['Detail'].default_value = 6
mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.5, 0.25, 1.5)
Lk.new(tc.outputs['Object'], mp.inputs[0]); Lk.new(mp.outputs[0], nz.inputs['Vector'])
mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.35; mr.inputs['From Max'].default_value = 0.7
mr.inputs['To Min'].default_value = 0.0; mr.inputs['To Max'].default_value = 0.035
Lk.new(nz.outputs['Fac'], mr.inputs['Value'])
b.inputs['Emission Color'].default_value = (0.05, 0.3, 1.0, 1)
Lk.new(mr.outputs['Result'], b.inputs['Emission Strength'])
# lengthwise extrusion ridges
wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'RINGS'; wv.inputs['Scale'].default_value = 60
bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.05
Lk.new(wv.outputs['Fac'], bp.inputs['Height']); Lk.new(bp.outputs[0], b.inputs['Normal'])
jk.data.materials.append(mj)

# ripcord / aramid threads along the jacket wall
M_thread = principled('thread', (0.85, 0.82, 0.7), rough=0.6)
for t in range(3):
    a0 = random.random() * 6.28
    pts = []
    for i in range(80):
        y = -0.5 + (FLARE0 + 0.5) * i / 79
        a = a0 + 2 * math.pi * y / PC + math.sin(y * 3 + t) * 0.05
        r = R_JACKET - 0.02 - 0.006 * math.sin(y * 7 + t)
        pts.append(Vector((r * math.cos(a), y, r * math.sin(a))))
    curve_tube(f'thread{t}', pts, 0.009, M_thread, coll=coll, res=4)

# dust motes (bokeh) around the camera path
M_dust = principled('dust', (0.9, 0.95, 1.0), rough=0.3, emit=(0.4, 0.8, 1.0), emit_strength=3.0)
for i in range(160):
    y = random.uniform(0, L + 1)
    a = random.uniform(0, 6.28); r = random.uniform(0.05, 0.45)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=random.uniform(0.002, 0.006), location=(r * math.cos(a), y, r * math.sin(a)))
    d = bpy.context.object; d.data.materials.append(M_dust); move_to(d, coll)

# exit light: bright soft panel beyond the cable end (inside the workstation)
end = box('exit_light', (60, 0.05, 60), (0, L + 9.0, 0), emission('exit', (0.75, 0.9, 1.0), 3.0)); move_to(end, coll)

# ---------- camera ----------
cam_d = bpy.data.cameras.new('CAM'); cam = bpy.data.objects.new('CAM', cam_d); coll.objects.link(cam)
s.camera = cam
cam_d.lens = 19; cam_d.clip_start = 0.002; cam_d.clip_end = 40
cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 2.8; cam_d.dof.focus_distance = 1.4
F = 84
s.frame_start = 1; s.frame_end = F
for f in range(1, F + 1, 5):
    t = (f - 1) / (F - 1)
    y = 0.2 + (FLARE0 + 0.4) * (t ** 1.05)
    wob = Vector((0.012 * math.sin(t * 9), 0, 0.01 * math.cos(t * 7)))
    cam.location = Vector((0, y, 0)) + wob
    # look down the tunnel (camera -Z -> +Y), slow roll
    cam.rotation_euler = (math.radians(90), math.radians(t * 50), 0)
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
cam.location = (0, 0.2 + FLARE0 + 0.4, 0); cam.rotation_euler = (math.radians(90), math.radians(50), 0)
cam.keyframe_insert('location', frame=F); cam.keyframe_insert('rotation_euler', frame=F)

# a soft light travelling just ahead of the camera to model the insulation
pl = bpy.data.lights.new('lead', 'POINT'); pl.energy = 1.8; pl.color = (0.85, 0.92, 1.0); pl.shadow_soft_size = 0.05
plo = bpy.data.objects.new('lead', pl); coll.objects.link(plo)
plo.parent = cam; plo.location = (0.0, 0.1, -0.9)

bpy.ops.wm.save_as_mainfile(filepath='/home/claude/blend/B_cable.blend')
print('SAVED B')
