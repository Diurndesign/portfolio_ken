"""Scene C — night workstation: cable plugged in the monitor, pull back to a frontal monitor shot."""
import sys, os, math, random, json
sys.path.insert(0, os.path.dirname(__file__))
import bpy, bmesh
from mathutils import Vector
from common import *

random.seed(11)
s = reset()
s.cycles.samples = 16
coll = new_coll('DESK')

# ---------------- materials ----------------
mw = bpy.data.materials.new('walnut'); mw.use_nodes = True
nt = mw.node_tree; N = nt.nodes; Lk = nt.links; b = N['Principled BSDF']
tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 14.0, 1.0)
Lk.new(tc.outputs['Object'], mp.inputs[0])
nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 12; nz.inputs['Distortion'].default_value = 3.5
Lk.new(mp.outputs[0], nz.inputs['Vector'])
wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'; wv.inputs['Scale'].default_value = 6; wv.inputs['Distortion'].default_value = 9; wv.inputs['Detail'].default_value = 6
Lk.new(mp.outputs[0], wv.inputs['Vector'])
mx = N.new('ShaderNodeMix'); mx.data_type = 'FLOAT'; mx.inputs['Factor'].default_value = 0.5
Lk.new(nz.outputs['Fac'], mx.inputs['A']); Lk.new(wv.outputs['Fac'], mx.inputs['B'])
cr = N.new('ShaderNodeValToRGB')
cr.color_ramp.elements[0].color = (0.035, 0.016, 0.008, 1); cr.color_ramp.elements[1].color = (0.16, 0.075, 0.035, 1)
Lk.new(mx.outputs['Result'], cr.inputs['Fac']); Lk.new(cr.outputs['Color'], b.inputs['Base Color'])
b.inputs['Roughness'].default_value = 0.32
b.inputs['Coat Weight'].default_value = 0.25; b.inputs['Coat Roughness'].default_value = 0.2
bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.04
Lk.new(mx.outputs['Result'], bp.inputs['Height']); Lk.new(bp.outputs[0], b.inputs['Normal'])
M_wood = mw

M_alu_dark = grime(principled('alu_dark', (0.08, 0.082, 0.088), 0.3, 1.0), 0.1, 40)
M_alu = grime(principled('alu', (0.62, 0.63, 0.65), 0.25, 1.0), 0.08, 60)
M_black_plastic = principled('blk_plastic', (0.012, 0.012, 0.014), 0.45)
M_bezel = principled('bezel', (0.006, 0.006, 0.007), 0.25, spec=0.6)
M_wall = principled('wall', (0.11, 0.11, 0.12), 0.85)
M_keycap = grime(principled('keycap', (0.035, 0.036, 0.04), 0.5), 0.12, 90)
M_keycap_acc = principled('keycap_acc', (0.02, 0.32, 0.55), 0.45)
M_mat = principled('deskmat', (0.018, 0.019, 0.022), 0.85)
M_pcb = principled('pcb', (0.02, 0.2, 0.08), 0.35, spec=0.6)
M_chip = principled('chip', (0.015, 0.015, 0.017), 0.4)
M_ceramic = principled('ceramic', (0.85, 0.84, 0.8), 0.15, coat=0.6)
M_coffee = principled('coffee', (0.03, 0.012, 0.004), 0.05)
M_leaf = principled('leaf', (0.03, 0.14, 0.03), 0.45)
M_pot = principled('pot', (0.25, 0.23, 0.21), 0.7)
M_cable_blue = principled('cable_blue', (0.02, 0.16, 0.65), 0.38)
M_boot = principled('boot2', (0.55, 0.6, 0.65), 0.12, transmission=0.6)
LED_G = blink_led('led_g', (0.15, 1.0, 0.25), 25, speed=1.1, duty=0.5)
LED_O = blink_led('led_o', (1.0, 0.5, 0.05), 25, speed=0.3, duty=0.8)
LED_R = blink_led('led_r', (1.0, 0.05, 0.03), 10, steady=True)

# screen: dark UI-ish glow (overlaid by the site's HTML at the end)
msc = bpy.data.materials.new('screen'); msc.use_nodes = True
nt = msc.node_tree; N = nt.nodes; Lk = nt.links; b = N['Principled BSDF']
b.inputs['Base Color'].default_value = (0.0, 0.0, 0.0, 1); b.inputs['Roughness'].default_value = 0.06
tc = N.new('ShaderNodeTexCoord'); g = N.new('ShaderNodeTexGradient'); g.gradient_type = 'SPHERICAL'
mp = N.new('ShaderNodeMapping'); mp.inputs['Location'].default_value = (0.0, 0.0, 0.0); mp.inputs['Scale'].default_value = (1.4, 1.4, 1.4)
Lk.new(tc.outputs['Object'], mp.inputs[0]); Lk.new(mp.outputs[0], g.inputs['Vector'])
rmp = N.new('ShaderNodeValToRGB')
rmp.color_ramp.elements[0].color = (0.012, 0.02, 0.04, 1); rmp.color_ramp.elements[1].color = (0.04, 0.1, 0.2, 1)
Lk.new(g.outputs['Fac'], rmp.inputs['Fac']); Lk.new(rmp.outputs['Color'], b.inputs['Emission Color'])
b.inputs['Emission Strength'].default_value = 2.2
M_screen = msc

# ---------------- room ----------------
fl = box('floor', (8, 8, 0.02), (0, 0, -0.01), principled('floor', (0.05, 0.045, 0.04), 0.6)); move_to(fl, coll)
wall = box('wall', (8, 0.05, 4), (0, 1.2, 2), M_wall); move_to(wall, coll)
grime(M_wall, 0.08, 4)
# window with night city (bokeh) on the right part of the wall
win_frame = box('win_frame', (1.5, 0.08, 1.2), (1.35, 1.17, 1.55), M_black_plastic, 0.01); move_to(win_frame, coll)
win_hole_cut = box('cut', (1.38, 0.3, 1.08), (1.35, 1.17, 1.55))
for o in (wall, win_frame):
    bo = o.modifiers.new('cut', 'BOOLEAN'); bo.object = win_hole_cut; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
    bpy.context.view_layer.objects.active = o
    for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
bpy.data.objects.remove(win_hole_cut)
glass = box('glass', (1.38, 0.005, 1.08), (1.35, 1.17, 1.55), principled('glass', (0.8, 0.85, 0.9), 0.02, transmission=1.0, ior=1.5)); move_to(glass, coll)
mull = box('mullion', (0.03, 0.06, 1.08), (1.35, 1.17, 1.55), M_black_plastic); move_to(mull, coll)
city = new_coll('CITY', coll)
city_cols = [(1.0, 0.62, 0.25), (1.0, 0.8, 0.5), (0.5, 0.7, 1.0), (1.0, 0.35, 0.15), (0.9, 0.9, 1.0)]
for i in range(140):
    x = random.uniform(-1.0, 4.5); z = random.uniform(-0.2, 2.6) if i % 3 else random.uniform(0.2, 1.2)
    y = random.uniform(14, 40)
    m = emission(f'city{i%5}', city_cols[i % 5], random.choice([8, 14, 25]))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=random.uniform(0.05, 0.18), location=(x * (y / 6), y, z * (y / 8) - 1))
    o = bpy.context.object; o.data.materials.append(m); move_to(o, city)
# moonlit sky gradient plane
sky = box('sky', (120, 0.1, 60), (0, 60, 10), emission('sky', (0.02, 0.035, 0.07), 1.0)); move_to(sky, city)

# LED strip glow behind the desk (cyan wash on the wall)
strip = box('ledstrip', (1.5, 0.01, 0.012), (-0.05, 1.16, 0.78), emission('strip', (0.05, 0.6, 1.0), 40)); move_to(strip, coll)

# ---------------- desk ----------------
DZ = 0.75
top = box('desktop', (1.8, 0.8, 0.035), (0, 0.72, DZ - 0.0175), M_wood, 0.004, 3); move_to(top, coll)
for sx in (-0.85, 0.85):
    for sy in (0.4, 1.05):
        o = box('leg', (0.05, 0.05, DZ - 0.035), (sx, sy, (DZ - 0.035) / 2), M_alu_dark, 0.005); move_to(o, coll)
mat = box('deskmat', (0.9, 0.38, 0.003), (-0.05, 0.55, DZ + 0.0015), M_mat, 0.002); move_to(mat, coll)

# ---------------- monitor (27", 16:9) ----------------
SW, SH = 0.598, 0.336          # active screen area
MX, MY, MZ = -0.05, 0.92, DZ + 0.13   # bottom-centre of the panel
panel = box('panel', (SW + 0.016, 0.035, SH + 0.03), (MX, MY + 0.01, MZ + (SH + 0.03) / 2), M_bezel, 0.004, 3); move_to(panel, coll)
back = box('panel_back', (SW - 0.04, 0.05, SH - 0.06), (MX, MY + 0.045, MZ + SH / 2), M_alu_dark, 0.02, 4); move_to(back, coll)
chin = box('chin', (SW + 0.016, 0.034, 0.012), (MX, MY + 0.01, MZ + 0.006), M_alu, 0.003); move_to(chin, coll)
bpy.ops.mesh.primitive_plane_add(size=1, location=(MX, MY - 0.0076, MZ + 0.022 + SH / 2), rotation=(math.pi / 2, 0, 0))
scr = bpy.context.object; scr.name = 'SCREEN'; scr.scale = (SW, SH, 1); bpy.ops.object.transform_apply(scale=True)
scr.data.materials.append(M_screen); move_to(scr, coll)
# stand
neck = box('neck', (0.06, 0.03, 0.2), (MX, MY + 0.085, DZ + 0.1), M_alu, 0.008, 3); move_to(neck, coll)
neck.rotation_euler.x = math.radians(-8)
base = box('base', (0.26, 0.2, 0.012), (MX, MY + 0.03, DZ + 0.006), M_alu, 0.02, 4); move_to(base, coll)
pled = box('power_led', (0.004, 0.002, 0.0015), (MX + SW / 2 - 0.02, MY - 0.008, MZ + 0.004), blink_led('pwr', (0.95, 0.95, 1.0), 6, steady=True)); move_to(pled, coll)

# RJ45 port + plugged blue cable at the side of the monitor's I/O (camera starts here)
PORT = Vector((MX + SW / 2 - 0.09, MY + 0.072, MZ + 0.07))
io = box('io', (0.12, 0.012, 0.05), (PORT.x - 0.03, PORT.y - 0.004, PORT.z), M_black_plastic, 0.002); move_to(io, coll)
plug = box('plug', (0.0118, 0.024, 0.0098), (PORT.x, PORT.y + 0.01, PORT.z), M_boot, 0.0015); move_to(plug, coll)
for dx, m in ((-0.004, LED_G), (0.004, LED_O)):
    o = box('portled', (0.003, 0.002, 0.002), (PORT.x + dx, PORT.y + 0.0025, PORT.z + 0.0075), m); move_to(o, coll)
cable_pts = [PORT + Vector((0, 0.02, 0)), PORT + Vector((0.0, 0.06, -0.01)), PORT + Vector((0.03, 0.08, -0.1)),
             Vector((PORT.x + 0.05, MY + 0.17, DZ + 0.006)), Vector((MX + 0.75, MY + 0.2, DZ + 0.006)), Vector((0.95, MY + 0.22, DZ - 0.2))]
curve_tube('cable', cable_pts, 0.003, M_cable_blue, coll=coll, res=16)

# ---------------- keyboard ----------------
KX, KY = -0.08, 0.5
kb = box('kb_case', (0.36, 0.125, 0.022), (KX, KY, DZ + 0.011), M_alu_dark, 0.004, 3); move_to(kb, coll)
kb.rotation_euler.x = math.radians(-3)
keys = []
k = 0.0185
rows = [15, 15, 14, 13, 12]
for r, n in enumerate(rows):
    x0 = KX - 0.165 + (0.0185 * 0.3 * r)
    for i in range(n):
        w = k * 0.86
        if r == 4 and i == 4: w = k * 5.5
        keys.append(box('key', (w, k * 0.86, 0.009), (x0 + i * k + (k * 2.25 if (r == 4 and i > 4) else 0), KY - 0.045 + r * k, DZ + 0.026 + r * 0.0012), M_keycap, 0.0018))
for kk in keys: move_to(kk, coll)
kj = join(keys, 'keycaps')
esc = box('esc', (k * 0.86, k * 0.86, 0.009), (KX - 0.165, KY - 0.045, DZ + 0.027), M_keycap_acc, 0.0018); move_to(esc, coll)

# mouse
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.05, location=(0.25, 0.47, DZ + 0.012))
ms = bpy.context.object; ms.scale = (0.62, 1.0, 0.36); ms.data.materials.append(M_black_plastic); move_to(ms, coll)
bpy.ops.object.shade_smooth()

# mug
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.042, depth=0.095, location=(0.42, 0.62, DZ + 0.0475))
mug = bpy.context.object; mug.data.materials.append(M_ceramic); move_to(mug, coll)
sol = mug.modifiers.new('bev', 'BEVEL'); sol.width = 0.004; sol.segments = 3
bpy.ops.object.shade_smooth()
cf = box('coffee', (0.07, 0.07, 0.001), (0.42, 0.62, DZ + 0.085), M_coffee); move_to(cf, coll)
bpy.ops.mesh.primitive_torus_add(major_radius=0.026, minor_radius=0.007, location=(0.468, 0.62, DZ + 0.05), rotation=(math.pi / 2, 0, 0))
hd = bpy.context.object; hd.data.materials.append(M_ceramic); move_to(hd, coll); bpy.ops.object.shade_smooth()

# Raspberry Pi + small switch (left)
rp = box('rpi_pcb', (0.085, 0.056, 0.0016), (-0.62, 0.62, DZ + 0.006), M_pcb, 0.0006); move_to(rp, coll)
for (dx, dy, sx, sy, sz, m) in ((-0.01, 0.0, 0.015, 0.015, 0.0012, M_chip), (0.03, 0.012, 0.017, 0.013, 0.014, M_alu), (0.03, -0.012, 0.017, 0.013, 0.014, M_alu), (0.032, -0.0, 0.021, 0.016, 0.013, M_alu)):
    o = box('comp', (sx, sy, sz), (-0.62 + dx, 0.62 + dy, DZ + 0.007 + sz / 2), m, 0.0005); move_to(o, coll)
for i, m in enumerate((LED_R, LED_G)):
    o = box('rled', (0.002, 0.0015, 0.001), (-0.655, 0.6 + i * 0.004, DZ + 0.0075), m); move_to(o, coll)
rf = box('rpi_feet', (0.08, 0.05, 0.004), (-0.62, 0.62, DZ + 0.002), M_black_plastic); move_to(rf, coll)
swc = box('mini_switch', (0.16, 0.1, 0.028), (-0.66, 0.86, DZ + 0.014), M_alu_dark, 0.004, 3); move_to(swc, coll)
for i in range(5):
    o = box('swport', (0.0118, 0.004, 0.0098), (-0.71 + i * 0.022, 0.809, DZ + 0.013), principled('port_black', (0.003, 0.003, 0.003), 0.7)); move_to(o, coll)
    o = box('swled', (0.003, 0.002, 0.002), (-0.71 + i * 0.022, 0.807, DZ + 0.022), LED_G if i < 4 else LED_O); move_to(o, coll)
# plant
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.055, depth=0.1, location=(0.72, 0.95, DZ + 0.05))
pot = bpy.context.object; pot.data.materials.append(M_pot); move_to(pot, coll)
for i in range(14):
    a = i * 2.4; h = random.uniform(0.12, 0.26)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0.72 + math.cos(a) * 0.02, 0.95 + math.sin(a) * 0.02, DZ + 0.1 + h / 2))
    lf = bpy.context.object; lf.scale = (0.035, 1, h); lf.rotation_euler = (math.radians(90 + random.uniform(-25, 25)), 0, a)
    lf.data.materials.append(M_leaf); move_to(lf, coll)
    sd = lf.modifiers.new('sd', 'SIMPLE_DEFORM'); sd.deform_method = 'BEND'; sd.angle = math.radians(random.uniform(20, 50))
# books stack (left back)
for i, col in enumerate(((0.35, 0.05, 0.04), (0.05, 0.08, 0.15), (0.6, 0.55, 0.45))):
    o = box('book', (0.22, 0.16, 0.03), (-0.55, 1.0, DZ + 0.015 + i * 0.031), principled(f'book{i}', col, 0.6), 0.003); move_to(o, coll)
    o.rotation_euler.z = math.radians(random.uniform(-6, 6))

# ---------------- lights ----------------
lamp = bpy.data.lights.new('warm_lamp', 'AREA'); lamp.energy = 14; lamp.size = 0.25; lamp.color = (1.0, 0.72, 0.42)
lo = bpy.data.objects.new('warm_lamp', lamp); coll.objects.link(lo); lo.location = (-0.9, 0.55, 1.35); lo.rotation_euler = (math.radians(35), math.radians(-40), 0)
rim = bpy.data.lights.new('rim', 'AREA'); rim.energy = 20; rim.size = 1.5; rim.color = (0.35, 0.6, 1.0)
ro = bpy.data.objects.new('rim', rim); coll.objects.link(ro); ro.location = (1.4, 0.9, 2.3); ro.rotation_euler = (math.radians(50), math.radians(30), 0)
fillc = bpy.data.lights.new('fill_cam', 'AREA'); fillc.energy = 3; fillc.size = 1.0; fillc.color = (0.6, 0.75, 1.0)
fo = bpy.data.objects.new('fill_cam', fillc); coll.objects.link(fo); fo.location = (-0.05, -1.2, 1.4); fo.rotation_euler = (math.radians(75), 0, 0)

# ---------------- cameras ----------------
SCREEN_C = Vector((MX, MY - 0.0076, MZ + 0.022 + SH / 2))
def make_cam(name, final_dist, lens, shift):
    cd = bpy.data.cameras.new(name); c = bpy.data.objects.new(name, cd); coll.objects.link(c)
    cd.lens = lens; cd.clip_start = 0.002; cd.clip_end = 120
    cd.dof.use_dof = True
    tgt = bpy.data.objects.new(name + '_T', None); coll.objects.link(tgt)
    tr = c.constraints.new('TRACK_TO'); tr.target = tgt; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
    foc = bpy.data.objects.new(name + '_F', None); coll.objects.link(foc); cd.dof.focus_object = foc
    final = SCREEN_C + Vector((0, -final_dist, 0))
    keys = [
        (1, PORT + Vector((0.025, 0.075, 0.012)), PORT + Vector((0, 0.01, 0)), PORT + Vector((0, 0.012, 0)), 1.6, 38, 0),
        (14, PORT + Vector((0.32, 0.12, 0.05)), PORT + Vector((-0.12, -0.02, -0.03)), PORT, 2.2, 32, 0),
        (30, Vector((MX + 0.8, MY - 0.45, MZ + 0.22)), SCREEN_C + Vector((0.08, 0, -0.08)), SCREEN_C, 3.2, 30, 0),
        (46, final + Vector((0.12, 0.12, 0.03)), SCREEN_C, SCREEN_C, 4.0, lens, shift * 0.7),
        (60, final, SCREEN_C, SCREEN_C, 5.6, lens, shift),
    ]
    for f, cl, tl, fo_, fs, ln, sh in keys:
        cd.shift_y = sh; cd.keyframe_insert('shift_y', frame=f)
        c.location = cl; c.keyframe_insert('location', frame=f)
        tgt.location = tl; tgt.keyframe_insert('location', frame=f)
        foc.location = fo_; foc.keyframe_insert('location', frame=f)
        cd.dof.aperture_fstop = fs; cd.dof.keyframe_insert('aperture_fstop', frame=f)
        cd.lens = ln; cd.keyframe_insert('lens', frame=f)
    return c

CAM_D = make_cam('CAM_D', 1.22, 35, -0.1)   # 16:9 -> monitor ~ 50% of width
CAM_M = make_cam('CAM_M', 1.40, 35, -0.11)  # 9:16 -> monitor ~ 92% of width
s.camera = CAM_D
s.frame_start = 1; s.frame_end = 60

meta = {'screen_corners_world': [list(SCREEN_C + Vector((sx * SW / 2, 0, sz * SH / 2))) for sx, sz in ((-1, 1), (1, 1), (1, -1), (-1, -1))]}
json.dump(meta, open('/home/claude/blend/scene_c_meta.json', 'w'))
bpy.ops.wm.save_as_mainfile(filepath='/home/claude/blend/C_desk.blend')
print('SAVED C')
