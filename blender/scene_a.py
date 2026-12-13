"""Scene A — datacenter aisle, hero rack, dive into an RJ45 port."""
import sys, os, math, random, json
sys.path.insert(0, os.path.dirname(__file__))
import bpy
from mathutils import Vector
from common import *

random.seed(7)
s = reset()
U = 0.04445

# ---------------- materials ----------------
M_powder = grime(principled('powder_black', (0.018, 0.019, 0.021), rough=0.42, metal=0.0, spec=0.45), 0.12, 14)
M_chassis = grime(principled('chassis', (0.32, 0.33, 0.35), rough=0.32, metal=1.0), 0.1, 30)
M_bezel_plastic = principled('bezel_plastic', (0.025, 0.026, 0.03), rough=0.38, spec=0.5)
M_perf = perforated('perf_mesh', (0.05, 0.052, 0.058), scale=230, radius=0.34, axes='XZ', rough=0.35, metal=0.85)
M_perf_silver = perforated('perf_silver', (0.55, 0.56, 0.58), scale=260, radius=0.33, axes='XZ', rough=0.28, metal=1.0)
M_caddy = principled('caddy', (0.06, 0.065, 0.07), rough=0.3, metal=0.6)
M_port = principled('port_black', (0.003, 0.003, 0.003), rough=0.7)
M_gold = principled('gold', (1.0, 0.72, 0.32), rough=0.18, metal=1.0)
M_label = principled('label_white', (0.75, 0.75, 0.72), rough=0.6)
M_handle = principled('handle_alu', (0.7, 0.71, 0.73), rough=0.22, metal=1.0)
M_blue_accent = principled('blue_accent', (0.02, 0.18, 0.55), rough=0.35)
LED_G = blink_led('led_green', (0.15, 1.0, 0.25), 18, speed=0.9, duty=0.55)
LED_B = blink_led('led_blue', (0.1, 0.45, 1.0), 22, speed=0.12, duty=0.85)
LED_A = blink_led('led_amber', (1.0, 0.45, 0.05), 16, speed=0.5, duty=0.4)
LED_G_STEADY = blink_led('led_green_steady', (0.15, 1.0, 0.25), 10, steady=True)
LED_CYAN = blink_led('led_cyan', (0.05, 0.85, 1.0), 20, speed=1.4, duty=0.6)

proto = new_coll('PROTOTYPES')
proto.hide_render = False

# ---------------- device builders (origin: front face centre, bottom) ----------------
def server_1u(name):
    c = new_coll(name, proto); parts = []
    h = U * 0.98
    parts.append(box('ch', (0.44, 0.72, h), (0, 0.36, h / 2), M_chassis, 0.002))
    parts.append(box('ears', (0.483, 0.004, h), (0, -0.002, h / 2), M_powder, 0.0015))
    parts.append(box('bez', (0.30, 0.006, h * 0.78), (0.03, -0.005, h / 2), M_perf, 0.001))
    for i in range(4):
        parts.append(box('bay', (0.026, 0.007, h * 0.7), (-0.19 + i * 0.03, -0.005, h / 2), M_caddy, 0.0008))
    for o in parts: move_to(o, c)
    j = join(parts, name + '_body')
    leds = []
    for i in range(4):
        leds.append(box('l', (0.003, 0.002, 0.003), (-0.19 + i * 0.03 + 0.008, -0.0095, h * 0.78), LED_G))
    lj = join(leds, name + '_leds'); move_to(lj, c)
    p = box('pw', (0.004, 0.002, 0.004), (0.205, -0.006, h * 0.5), LED_B); move_to(p, c)
    st = box('st', (0.004, 0.002, 0.004), (0.205, -0.006, h * 0.25), LED_A); move_to(st, c)
    return c

def server_2u(name):
    c = new_coll(name, proto); parts = []
    h = 2 * U * 0.99
    parts.append(box('ch', (0.44, 0.75, h), (0, 0.375, h / 2), M_chassis, 0.002))
    parts.append(box('ears', (0.483, 0.004, h), (0, -0.002, h / 2), M_powder, 0.0015))
    # 12 x 2.5" caddies, two rows
    for r in range(2):
        for i in range(12):
            x = -0.198 + i * 0.0275
            z = h * 0.27 + r * h * 0.46
            parts.append(box('cad', (0.025, 0.008, h * 0.42), (x, -0.006, z), M_perf_silver if i % 2 else M_caddy, 0.0008))
    parts.append(box('handle_l', (0.012, 0.02, h * 0.7), (-0.232, -0.012, h / 2), M_handle, 0.003))
    parts.append(box('handle_r', (0.012, 0.02, h * 0.7), (0.232, -0.012, h / 2), M_handle, 0.003))
    for o in parts: move_to(o, c)
    join(parts, name + '_body')
    leds = []
    for r in range(2):
        for i in range(12):
            x = -0.198 + i * 0.0275 + 0.008
            z = h * 0.27 + r * h * 0.46 + h * 0.17
            leds.append(box('l', (0.0025, 0.002, 0.0025), (x, -0.0105, z), LED_G if (i + r) % 3 else LED_CYAN))
    lj = join(leds, name + '_leds'); move_to(lj, c)
    p = box('pw', (0.005, 0.002, 0.005), (0.215, -0.006, h * 0.85), LED_B); move_to(p, c)
    return c

def switch_1u(name, ports=48):
    c = new_coll(name, proto); parts = []
    h = U * 0.98
    parts.append(box('ch', (0.44, 0.45, h), (0, 0.225, h / 2), M_powder, 0.002))
    parts.append(box('face', (0.483, 0.004, h), (0, -0.002, h / 2), M_bezel_plastic, 0.0015))
    cols = ports // 2
    for r in range(2):
        for i in range(cols):
            x = -0.17 + i * (0.30 / (cols - 1)) + (i // 6) * 0.004
            z = h * 0.3 + r * h * 0.4
            parts.append(box('p', (0.0105, 0.003, 0.0095), (x, -0.0045, z), M_port))
    parts.append(box('sfp', (0.06, 0.003, h * 0.6), (0.185, -0.0045, h / 2), M_port))
    for o in parts: move_to(o, c)
    join(parts, name + '_body')
    leds = []
    for r in range(2):
        for i in range(cols):
            x = -0.17 + i * (0.30 / (cols - 1)) + (i // 6) * 0.004 + 0.0035
            z = h * 0.3 + r * h * 0.4 + (0.0065 if r else -0.0065)
            leds.append(box('l', (0.0022, 0.002, 0.0015), (x, -0.0045, z), LED_G if random.random() > 0.25 else LED_A))
    lj = join(leds, name + '_leds'); move_to(lj, c)
    return c

def blank_1u(name, n=1):
    c = new_coll(name, proto)
    h = U * n * 0.99
    o = box('b', (0.483, 0.01, h), (0, 0.005, h / 2), M_powder, 0.002); move_to(o, c)
    return c

def storage_4u(name):
    c = new_coll(name, proto); parts = []
    h = 4 * U * 0.99
    parts.append(box('ch', (0.44, 0.8, h), (0, 0.4, h / 2), M_chassis, 0.002))
    parts.append(box('face', (0.483, 0.004, h), (0, -0.002, h / 2), M_powder, 0.002))
    for r in range(4):
        for i in range(3):
            parts.append(box('d', (0.13, 0.01, h * 0.22), (-0.14 + i * 0.14, -0.007, h * 0.13 + r * h * 0.245), M_perf, 0.001))
    for o in parts: move_to(o, c)
    join(parts, name + '_body')
    leds = []
    for r in range(4):
        for i in range(3):
            leds.append(box('l', (0.004, 0.002, 0.004), (-0.14 + i * 0.14 + 0.055, -0.0125, h * 0.13 + r * h * 0.245 + h * 0.08), LED_B if i == 1 else LED_G))
    lj = join(leds, name + '_leds'); move_to(lj, c)
    return c

PROTOS = {
    's1': server_1u('P_s1'), 's2': server_2u('P_s2'), 'sw': switch_1u('P_sw'),
    'b1': blank_1u('P_b1'), 'b2': blank_1u('P_b2', 2), 'st': storage_4u('P_st'),
}
HEIGHT = {'s1': 1, 's2': 2, 'sw': 1, 'b1': 1, 'b2': 2, 'st': 4}

def instance(proto_coll, loc, rot_z, parent_coll, name='inst'):
    e = bpy.data.objects.new(name, None)
    e.instance_type = 'COLLECTION'; e.instance_collection = proto_coll
    e.location = loc; e.rotation_euler = (0, 0, rot_z)
    parent_coll.objects.link(e)
    return e

# ---------------- rack frame ----------------
RW, RD, RH = 0.60, 1.07, 2.0

def rack_frame(name):
    c = new_coll(name, proto); parts = []
    t = 0.035
    for sx in (-1, 1):
        for sy in (0, 1):
            parts.append(box('post', (t, t, RH), (sx * (RW / 2 - t / 2), sy * (RD - t), RH / 2), M_powder, 0.003))
        parts.append(box('side', (0.004, RD - 0.06, RH - 0.1), (sx * (RW / 2 - 0.002), RD / 2, RH / 2), M_powder, 0.002))
        # mounting rails (front)
        parts.append(box('rail', (0.02, 0.025, RH - 0.14), (sx * 0.2415 + sx * 0.008, 0.035, RH / 2), M_powder, 0.001))
    parts.append(box('top', (RW, RD, 0.05), (0, RD / 2, RH - 0.025), M_powder, 0.004))
    parts.append(box('bottom', (RW, RD, 0.08), (0, RD / 2, 0.04), M_powder, 0.004))
    parts.append(box('logo_strip', (0.18, 0.003, 0.012), (0, -0.0015, RH - 0.025), M_blue_accent, 0.001))
    for o in parts: move_to(o, c)
    join(parts, name + '_frame')
    return c

FRAME = rack_frame('P_frame')

def rack_contents(seed, coll):
    rnd = random.Random(seed)
    z = 0.1
    items = []
    while z < RH - 0.08 - U:
        k = rnd.choices(['s1', 's2', 'sw', 'b1', 'st', 'b2'], [5, 6, 2, 2, 1.2, 1])[0]
        if z + HEIGHT[k] * U > RH - 0.07: k = 'b1'
        items.append((k, z)); z += HEIGHT[k] * U
    return items

RACK_VARIANTS = []
for v in range(4):
    c = new_coll(f'P_rack{v}', proto)
    instance(FRAME, (0, 0, 0), 0, c, 'frame')
    for k, z in rack_contents(100 + v, c):
        instance(PROTOS[k], (0, 0.03, z), 0, c, k)
    RACK_VARIANTS.append(c)

scene_coll = new_coll('DATACENTER')

# ---------------- room ----------------
AISLE = 1.25
ROWLEN = 12
YEND = ROWLEN * RW + 0.4

# floor: raised floor tiles 0.6m, perforated in cold aisle
mf = bpy.data.materials.new('floor'); mf.use_nodes = True
nt = mf.node_tree; N = nt.nodes; Lk = nt.links; b = N['Principled BSDF']
tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / 0.6, 1 / 0.6, 1)
Lk.new(tc.outputs['Object'], mp.inputs[0])
fr = N.new('ShaderNodeVectorMath'); fr.operation = 'FRACTION'; Lk.new(mp.outputs[0], fr.inputs[0])
sep = N.new('ShaderNodeSeparateXYZ'); Lk.new(fr.outputs[0], sep.inputs[0])
def edge(socket):
    a = N.new('ShaderNodeMath'); a.operation = 'PINGPONG'; a.inputs[1].default_value = 0.5
    Lk.new(socket, a.inputs[0])
    g = N.new('ShaderNodeMath'); g.operation = 'LESS_THAN'; g.inputs[1].default_value = 0.008
    Lk.new(a.outputs[0], g.inputs[0]); return g
ex, ey = edge(sep.outputs['X']), edge(sep.outputs['Y'])
mx = N.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; Lk.new(ex.outputs[0], mx.inputs[0]); Lk.new(ey.outputs[0], mx.inputs[1])
nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3; nz.inputs['Detail'].default_value = 10
cr = N.new('ShaderNodeMapRange'); cr.inputs['To Min'].default_value = 0.13; cr.inputs['To Max'].default_value = 0.24
Lk.new(nz.outputs['Fac'], cr.inputs['Value'])
mixc = N.new('ShaderNodeMix'); mixc.data_type = 'RGBA'; Lk.new(mx.outputs[0], mixc.inputs['Factor'])
mixc.inputs['A'].default_value = (0.11, 0.115, 0.12, 1); mixc.inputs['B'].default_value = (0.01, 0.01, 0.01, 1)
Lk.new(mixc.outputs['Result'], b.inputs['Base Color'])
Lk.new(cr.outputs['Result'], b.inputs['Roughness'])
bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.5
inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1
Lk.new(mx.outputs[0], inv.inputs[1]); Lk.new(inv.outputs[0], bump.inputs['Height']); Lk.new(bump.outputs[0], b.inputs['Normal'])
fl = box('floor', (8, 22, 0.02), (0, YEND / 2, -0.01), mf); move_to(fl, scene_coll)
fl.location.x += 0.3  # offset grid so a joint isn't dead-centre

# ceiling + walls
ceil = box('ceiling', (8, 22, 0.02), (0, YEND / 2, 3.2), principled('ceil', (0.02, 0.02, 0.022), 0.8)); move_to(ceil, scene_coll)
wall = box('endwall', (8, 0.02, 3.3), (0, YEND + 1.25, 1.6), principled('wall', (0.03, 0.032, 0.035), 0.7)); move_to(wall, scene_coll)

# cable trays above rows (yellow fibre raceway + black ladder tray)
M_yellow = principled('fibre_duct', (0.75, 0.48, 0.02), rough=0.35, spec=0.5)
M_tray = principled('tray', (0.12, 0.12, 0.13), 0.35, 1.0)
for sx in (-1, 1):
    xr = sx * (AISLE / 2 + RD / 2)
    o = box('duct', (0.3, YEND + 1, 0.1), (xr - sx * 0.1, YEND / 2, 2.55), M_yellow, 0.01); move_to(o, scene_coll)
    o = box('tray', (0.45, YEND + 1, 0.05), (xr + sx * 0.25, YEND / 2, 2.75), M_tray, 0.005); move_to(o, scene_coll)
    # drop of cables into racks
    for i in range(0, ROWLEN, 3):
        y = i * RW + 0.3
        o = box('drop', (0.1, 0.1, 0.5), (xr - sx * 0.1, y, 2.25), M_yellow, 0.02); move_to(o, scene_coll)

# ceiling light bars (cool white)
M_light = emission('ceiling_led', (0.85, 0.92, 1.0), 55.0)
M_light_housing = principled('housing', (0.6, 0.6, 0.62), 0.3, 1.0)
for i in range(7):
    y = i * 1.6 + 0.2
    o = box('lamp', (0.06, 1.2, 0.012), (0, y, 3.05), M_light); move_to(o, scene_coll)
    o = box('lamph', (0.09, 1.24, 0.04), (0, y, 3.075), M_light_housing, 0.004); move_to(o, scene_coll)
    for sx in (-1, 1):
        o = box('lamp2', (0.05, 1.2, 0.012), (sx * 1.6, y + 0.8, 3.05), M_light); move_to(o, scene_coll)

# racks rows (front faces to the aisle)
for i in range(ROWLEN):
    y = i * RW + RW / 2
    # left row: front faces +X
    instance(RACK_VARIANTS[(i * 3) % 4], (-(AISLE / 2), y, 0), math.pi / 2, scene_coll, f'L{i}')
    instance(RACK_VARIANTS[(i * 5 + 1) % 4], ((AISLE / 2), y, 0), -math.pi / 2, scene_coll, f'R{i}')

# ---------------- hero rack (unique, at the aisle end, facing -Y) ----------------
hero = new_coll('HERO', scene_coll)
HY = YEND + 0.05  # front face y
instance(FRAME, (0, HY, 0), 0, hero, 'hero_frame')
z = 0.1
hero_stack = ['st', 's2', 's2', 's1', 's1', 'b1', 's2', 's1', 's1', 's2', 'b1', 's1', 's1', 's2', 's2', 's1', 'sw', 's1', 's2']
for k in hero_stack:
    instance(PROTOS[k], (0, HY + 0.03, z), 0, hero, k); z += HEIGHT[k] * U
# cable manager (1U) + patch panel (1U) + cable manager + switch
CM_z = z; z += U
PP_z = z; z += U
CM2_z = z; z += U
SW_z = z; z += U
for zz in (CM_z, CM2_z):
    cm = box('cablemgr', (0.483, 0.06, U * 0.96), (0, HY - 0.02, zz + U / 2), M_powder, 0.003); move_to(cm, hero)
    for i in range(10):
        f = box('finger', (0.012, 0.07, U * 0.8), (-0.21 + i * 0.0466, HY - 0.08, zz + U / 2), M_powder, 0.002); move_to(f, hero)
# patch panel: 24 keystone ports with gold pins
pp_parts = [box('pp', (0.483, 0.012, U * 0.96), (0, HY + 0.035, PP_z + U / 2), principled('pp_alu', (0.08, 0.085, 0.09), 0.35, 0.9), 0.002)]
PORT_W, PORT_H = 0.0118, 0.0102
port_xy = []
for i in range(24):
    x = -0.19 + i * 0.0158 + (i // 6) * 0.006
    zc = PP_z + U * 0.52
    port_xy.append((x, zc))
    # keystone housing (white ring around the opening)
    MK = principled('keystone', (0.82, 0.83, 0.82), 0.45)
    tb = (0.0165 - PORT_H) / 2; lr = (0.0145 - PORT_W) / 2
    pp_parts.append(box('ks', (0.0145, 0.004, tb), (x, HY + 0.027, zc + PORT_H / 2 + tb / 2), MK, 0.0004))
    pp_parts.append(box('ks', (0.0145, 0.004, tb), (x, HY + 0.027, zc - PORT_H / 2 - tb / 2), MK, 0.0004))
    pp_parts.append(box('ks', (lr, 0.004, PORT_H), (x - PORT_W / 2 - lr / 2, HY + 0.027, zc), MK, 0.0003))
    pp_parts.append(box('ks', (lr, 0.004, PORT_H), (x + PORT_W / 2 + lr / 2, HY + 0.027, zc), MK, 0.0003))
cutters = [box('cut', (0.0146, 0.06, 0.0166), (x, HY + 0.035, zc)) for (x, zc) in port_xy]
cutter = join(cutters, 'pp_cutter')
bo = pp_parts[0].modifiers.new('holes', 'BOOLEAN'); bo.object = cutter; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
bpy.context.view_layer.objects.active = pp_parts[0]
for md in list(pp_parts[0].modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
bpy.data.objects.remove(cutter)
for o in pp_parts: move_to(o, hero)
# cavities: hollow port boxes (made of 5 thin walls) so the camera can enter
M_cavity = principled('cavity', (0.006, 0.006, 0.007), 0.55)
for i, (x, zc) in enumerate(port_xy):
    d = 0.03
    y0 = HY + 0.025
    for (sx, sz, w, h) in ((0, 1, PORT_W, 0.0008), (0, -1, PORT_W, 0.0008), (1, 0, 0.0008, PORT_H), (-1, 0, 0.0008, PORT_H)):
        o = box('wall', (w, d, h), (x + sx * PORT_W / 2, y0 + d / 2, zc + sz * PORT_H / 2), M_cavity); move_to(o, hero)
    o = box('back', (PORT_W, 0.001, PORT_H), (x, y0 + d, zc), M_cavity); move_to(o, hero)
    # 8 gold contacts hanging from the top
    for p in range(8):
        px = x - PORT_W * 0.38 + p * PORT_W * 0.76 / 7
        o = box('pin', (0.0007, 0.013, 0.0005), (px, y0 + 0.012, zc + PORT_H / 2 - 0.0028), M_gold); move_to(o, hero)
        o.rotation_euler.x = math.radians(-22)
    lab = box('lab', (0.009, 0.001, 0.003), (x, HY + 0.0245, zc + 0.0112), M_label); move_to(lab, hero)
hx0, hz0 = port_xy[11]
glow = box('port_glow', (PORT_W * 0.95, 0.0005, PORT_H * 0.95), (hx0, HY + 0.025 + 0.0285, hz0), emission('port_glow', (0.05, 0.5, 1.0), 2.2)); move_to(glow, hero)
pg = bpy.data.lights.new('port_light', 'POINT'); pg.energy = 0.012; pg.color = (0.3, 0.85, 1.0); pg.shadow_soft_size = 0.002
po = bpy.data.objects.new('port_light', pg); hero.objects.link(po); po.location = (hx0, HY + 0.025 + 0.02, hz0)
pl = box('pp_leds_dummy', (0.001, 0.001, 0.001), (0, HY + 0.04, PP_z), M_powder); move_to(pl, hero)

# switch ports positions (same layout as switch prototype)
sw_ports = []
for r in range(2):
    for i in range(24):
        x = -0.17 + i * (0.30 / 23) + (i // 6) * 0.004
        zc = SW_z + U * 0.98 * (0.3 + r * 0.4)
        sw_ports.append((x, zc))
instance(PROTOS['sw'], (0, HY + 0.03, SW_z), 0, hero, 'hero_switch')
for k in ['b1', 's2', 's1', 's1', 'sw', 's2', 's1', 'b1', 's2', 's1', 's1', 's1']:
    if z + HEIGHT[k] * U > RH - 0.07: break
    instance(PROTOS[k], (0, HY + 0.03, z), 0, hero, k); z += HEIGHT[k] * U

# patch cords from patch panel down/up to switch (skip hero port 11)
HERO_PORT = 11
cable_cols = [(0.02, 0.16, 0.65), (0.02, 0.16, 0.65), (0.75, 0.6, 0.03), (0.85, 0.85, 0.85), (0.02, 0.16, 0.65), (0.6, 0.05, 0.05)]
M_boot = principled('boot', (0.5, 0.55, 0.6), rough=0.15, transmission=0.6)
for i, (x, zc) in enumerate(port_xy):
    if i == HERO_PORT or i in (17, 22): continue
    col = cable_cols[(i * 7) % len(cable_cols)] if i % 5 else (0.75, 0.6, 0.03)
    cm = grime(principled(f'cord{col}', col, rough=0.38, spec=0.5), 0.08, 40)
    tx, tz = sw_ports[i % 24 + (24 if i % 2 else 0)]
    y0 = HY + 0.022
    sag = 0.05 + (i % 4) * 0.012
    pts = [(x, y0 - 0.005, zc), (x, y0 - 0.045, zc + 0.004), (x * 0.9 + tx * 0.1, HY - 0.075 - sag * 0.4, CM2_z + U * 0.6),
           (tx, HY - 0.06 - sag * 0.2, tz + 0.02), (tx, y0 - 0.03, tz), (tx, y0 - 0.005 + 0.0, tz)]
    curve_tube(f'cord{i}', [Vector(p) for p in pts], 0.0028, cm, coll=hero)
    for (bx, bz) in ((x, zc), (tx, tz)):
        o = box('plug', (0.0115, 0.022, 0.0095), (bx, y0 - 0.008, bz), M_boot, 0.0012); move_to(o, hero)

# hero rack top: a few rack lights + a label plate
plate = box('plate', (0.1, 0.002, 0.025), (0.18, HY - 0.001, 1.93), M_label, 0.001); move_to(plate, hero)

# ---------------- camera ----------------
hx, hz = port_xy[HERO_PORT]
port_front = HY + 0.025
cam_d = bpy.data.cameras.new('CAM'); cam = bpy.data.objects.new('CAM', cam_d); scene_coll.objects.link(cam)
s.camera = cam
cam_d.lens = 26; cam_d.clip_start = 0.0005; cam_d.clip_end = 60
cam_d.sensor_fit = 'AUTO'
cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 2.2
focus = bpy.data.objects.new('FOCUS', None); scene_coll.objects.link(focus)
cam_d.dof.focus_object = focus

target = bpy.data.objects.new('TARGET', None); scene_coll.objects.link(target)
tr = cam.constraints.new('TRACK_TO'); tr.target = target; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'

F = 72
s.frame_start = 1; s.frame_end = F
keys_cam = [
    (1, (0.25, -1.6, 1.45), (0.05, HY, 1.35), 26),
    (24, (0.12, 2.6, 1.55), (0.0, HY, 1.55), 27),
    (44, (0.04, HY - 1.05, hz + 0.06), (hx, HY, hz), 30),
    (56, (hx, port_front - 0.26, hz + 0.01), (hx, port_front + 0.03, hz), 32),
    (65, (hx, port_front - 0.05, hz + 0.001), (hx, port_front + 0.03, hz), 32),
    (72, (hx, port_front + 0.018, hz), (hx, port_front + 0.06, hz), 30),
]
for f, cl, tl, lens in keys_cam:
    cam.location = cl; cam.keyframe_insert('location', frame=f)
    target.location = tl; target.keyframe_insert('location', frame=f)
    cam_d.lens = lens; cam_d.keyframe_insert('lens', frame=f)
    focus.location = tl if f < 44 else (hx, port_front + (0.02 if f == 72 else 0.0), hz)
    focus.keyframe_insert('location', frame=f)
# aperture: wide at start (bokeh LEDs), tighter close-up
for f, fs in ((1, 2.0), (40, 2.8), (60, 5.6), (72, 8)):
    cam_d.dof.aperture_fstop = fs; cam_d.dof.keyframe_insert('aperture_fstop', frame=f)
for o in (cam, target, focus):
    if o.animation_data and o.animation_data.action:
        try:
            for fc in o.animation_data.action.fcurves:
                for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'; kp.easing = 'AUTO'
        except Exception: pass

# small fill light near hero rack so the port reads in the close-up
ld = bpy.data.lights.new('fill', 'AREA'); ld.energy = 6; ld.size = 0.4; ld.color = (0.75, 0.88, 1.0)
lo = bpy.data.objects.new('fill', ld); scene_coll.objects.link(lo)
lo.location = (0.25, HY - 0.7, hz + 0.35); lo.rotation_euler = (math.radians(70), 0, math.radians(20))
ld2 = bpy.data.lights.new('rim', 'AREA'); ld2.energy = 30; ld2.size = 1.2; ld2.color = (0.3, 0.6, 1.0)
lo2 = bpy.data.objects.new('rim', ld2); scene_coll.objects.link(lo2)
lo2.location = (0, HY - 2.0, 2.9); lo2.rotation_euler = (math.radians(35), 0, 0)

bpy.context.view_layer.layer_collection.children['PROTOTYPES'].exclude = True
json.dump({'hero_port': [hx, port_front, hz]}, open('/home/claude/blend/scene_a_meta.json', 'w'))
bpy.ops.wm.save_as_mainfile(filepath='/home/claude/blend/A_datacenter.blend')
print('SAVED A')
