"""Scene A, v2 of the hero port: a real fibre section in the keystone patch panel.
Ports 8-11 of the panel become aqua LC duplex keystone couplers (OM3/OM4 colour code):
 - ports 8, 9, 10: aqua LC duplex patch cords plugged in, routed down through the cable manager
 - port 11 (hero): left LC port open (the camera dives in: aperture -> zirconia split sleeve ->
   end face of the rear patch cord ferrule), right LC port closed by a black dust cap.
No light comes out of a fibre port in reality (850 nm is infrared): only a faint cyan hint deep
inside the sleeve. Run on the ORIGINAL RJ45 scene (backup_rj45/*.blend):
    fibre_section(path_in, path_out)"""
import bpy, bmesh, math
from mathutils import Vector

HY = 7.65
PF = HY + 0.025                     # front plane of the keystone ports
PORTS = {8: -0.0576, 9: -0.0418, 10: -0.0260, 11: -0.0102}
HX, HZ = PORTS[11], 1.456614
P = 0.003125                        # half pitch of an LC duplex (6.25 mm)
AX = HX - P                         # camera axis = left LC port of the hero coupler
FACE = PF + 0.022                   # end face of the rear ferrule (hero, left port)
W, H, A = 0.0118, 0.0102, 0.0046    # coupler body (fills the keystone opening), LC port opening
FRONT = PF - 0.0035                 # coupler front face (3.5 mm proud of the keystone)


# ---------------------------------------------------------------- helpers
def mat(name, color, rough=0.4, emit=None, es=0.0, sss=0.0, metal=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = es
    if sss: b.inputs['Subsurface Weight'].default_value = sss
    return m


def obj(name, bm, m, coll, smooth=False):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    me.materials.append(m)
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    return o


def bbox(name, size, loc, m, coll, bevel=0.0, rot_x=0.0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect='EDGES', profile=0.5)
    o = obj(name, bm, m, coll, smooth=bevel > 0)
    o.location = loc; o.rotation_euler.x = rot_x
    return o


def ring(bm, r, y, cx, cz, seg, a0=0.0, a1=2 * math.pi):
    full = a1 - a0 >= 2 * math.pi - 1e-6
    n = seg if full else seg + 1
    return [bm.verts.new((cx + r * math.cos(a0 + (a1 - a0) * i / seg), y, cz + r * math.sin(a0 + (a1 - a0) * i / seg))) for i in range(n)]


def bridge(bm, a, b, closed=True):
    n = len(a)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))


def lathe(name, prof, cx, cz, m, coll, seg=48, cap_end=False):
    """revolve (r, y) points around an axis parallel to Y through (cx, cz)"""
    bm = bmesh.new(); rs = [ring(bm, r, y, cx, cz, seg) for r, y in prof]
    for a, b in zip(rs[:-1], rs[1:]): bridge(bm, a, b)
    if cap_end: bm.faces.new(list(reversed(rs[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj(name, bm, m, coll, smooth=True)


def tube(name, rin, rout, y0, y1, cx, cz, m, coll, gap_deg=0.0, seg=72):
    bm = bmesh.new(); g = math.radians(gap_deg) / 2
    a0, a1 = (0.0, 2 * math.pi) if gap_deg == 0 else (math.pi / 2 + g, math.pi / 2 + 2 * math.pi - g)
    closed = gap_deg == 0
    oi, oo = ring(bm, rin, y0, cx, cz, seg, a0, a1), ring(bm, rout, y0, cx, cz, seg, a0, a1)
    ei, eo = ring(bm, rin, y1, cx, cz, seg, a0, a1), ring(bm, rout, y1, cx, cz, seg, a0, a1)
    bridge(bm, oo, eo, closed); bridge(bm, ei, oi, closed); bridge(bm, oi, oo, closed); bridge(bm, eo, ei, closed)
    if not closed:
        for k in (0, -1): bm.faces.new((oi[k], oo[k], eo[k], ei[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj(name, bm, m, coll, smooth=True)


def disc(name, r0, r1, y, cx, cz, m, coll, seg=64):
    bm = bmesh.new(); out = ring(bm, r1, y, cx, cz, seg)
    if r0 > 0: bridge(bm, out, ring(bm, r0, y, cx, cz, seg))
    else: bm.faces.new(out)
    for f in bm.faces:
        f.normal_update()
        if f.normal.y > 0: f.normal_flip()
    return obj(name, bm, m, coll)


def cable(name, pts, r, m, coll):
    cd = bpy.data.curves.new(name, 'CURVE'); cd.dimensions = '3D'
    cd.bevel_depth = r; cd.bevel_resolution = 3; cd.resolution_u = 12; cd.use_fill_caps = True
    sp = cd.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    o = bpy.data.objects.new(name, cd); coll.objects.link(o); cd.materials.append(m)
    return o


# ---------------------------------------------------------------- build
def build(coll):
    aqua = mat('om4_aqua', (0.02, 0.42, 0.46), 0.33, sss=0.15)
    aqua_in = mat('om4_aqua_inner', (0.006, 0.07, 0.08), 0.5)
    aqua_glow = mat('om4_sleeve_glow', (0.006, 0.07, 0.08), 0.5, emit=(0.1, 0.65, 1.0), es=0.12)
    jacket = mat('om4_jacket', (0.02, 0.38, 0.42), 0.5)
    cap_black = mat('dust_cap', (0.012, 0.012, 0.013), 0.55)
    zirc = mat('zirconia_a', (0.80, 0.78, 0.74), 0.2, sss=0.15)
    zirc_tip = mat('zirconia_tip_a', (0.82, 0.80, 0.76), 0.06)
    clad = mat('cladding_a', (0.006, 0.012, 0.016), 0.03, emit=(0.18, 0.72, 1.0), es=0.05)
    epoxy = mat('epoxy_a', (0.12, 0.06, 0.01), 0.1)
    core = bpy.data.materials.get('core_a') or bpy.data.materials.new('core_a')
    core.use_nodes = True; nt = core.node_tree; nt.nodes.clear()
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (0.18, 0.72, 1.0, 1); em.inputs[1].default_value = 40.0
    nt.links.new(em.outputs[0], nt.nodes.new('ShaderNodeOutputMaterial').inputs[0])
    cutter_m = mat('cutter_hidden', (1, 0, 1))

    # 1) remove the RJ45 jacks, cords and plugs of ports 8-11
    ends = []
    for i in (8, 9, 10):
        c = bpy.data.objects.get(f'cord{i}')
        if c:
            bps = c.data.splines[0].bezier_points
            ends += [Vector(bps[0].co), Vector(bps[-1].co)]
            route = [Vector(bp.co) for bp in bps]
            PORTS_ROUTE[i] = route
            bpy.data.objects.remove(c, do_unlink=True)
    for o in list(bpy.data.objects):
        n = o.name.split('.')[0]
        if n == 'plug' and any(abs(o.location.x - e.x) < 0.003 and abs(o.location.z - e.z) < 0.003 for e in ends):
            bpy.data.objects.remove(o, do_unlink=True); continue
        if n in ('wall', 'back', 'pin', 'port_glow') and PF - 0.002 < o.location.y < PF + 0.045 \
                and abs(o.location.z - HZ) < 0.009 and any(abs(o.location.x - x) < 0.0066 for x in PORTS.values()):
            bpy.data.objects.remove(o, do_unlink=True)

    for i, x in PORTS.items():
        # 2) coupler body: bevelled aqua block, two square LC ports cut through it
        depth = PF + 0.012 - FRONT
        body = bbox(f'lc_cpl{i}', (W, depth, H), (x, FRONT + depth / 2, HZ), aqua, coll, bevel=0.0006)
        for k, s in enumerate((-1, 1)):
            cut = bbox(f'lc_cut{i}_{k}', (A, depth * 3, A), (x + s * P, FRONT + depth / 2, HZ), cutter_m, coll)
            cut.hide_render = True; cut.hide_viewport = True; cut.display_type = 'WIRE'
            bo = body.modifiers.new(f'port{k}', 'BOOLEAN'); bo.object = cut; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
        # side flanges / latch ears of the keystone coupler
        for s in (-1, 1):
            bbox(f'lc_ear{i}', (0.0012, 0.006, H * 0.7), (x + s * (W / 2 + 0.0004), PF + 0.002, HZ), aqua, coll, bevel=0.0003)
        for k, s in enumerate((-1, 1)):
            cx = x + s * P
            hero_port = (i == 11 and k == 0)
            # inside of each port: dark back plate with the sleeve holder and the zirconia split sleeve
            disc(f'lc_back{i}_{k}', 0.0008, 0.0033, PF + 0.012, cx, HZ, aqua_glow if hero_port else aqua_in, coll)
            tube(f'lc_holder{i}_{k}', 0.00078, 0.0016, PF + 0.006, PF + 0.034, cx, HZ, aqua_in, coll)
            tube(f'lc_sleeve{i}_{k}', 0.000626, 0.00075, PF + 0.0065, PF + 0.034, cx, HZ, zirc, coll, gap_deg=7)
            if hero_port:
                continue
            if i == 11:
                # black dust cap in the unused port
                bbox('lc_dustcap', (A * 0.98, 0.006, A * 0.98), (cx, FRONT + 0.0018, HZ), cap_black, coll, bevel=0.0004)
                bbox('lc_dustcap_tab', (A * 0.7, 0.0025, A * 1.25), (cx, FRONT - 0.0018, HZ), cap_black, coll, bevel=0.0004)
                continue
            # 3) plugged LC connector (aqua): body, latch, boot, then the 2 mm cable
            bbox(f'lc_plug{i}_{k}', (0.0044, 0.012, 0.0044), (cx, FRONT - 0.006 + 0.002, HZ), aqua, coll, bevel=0.0003)
            bbox(f'lc_latch{i}_{k}', (0.0030, 0.0095, 0.0007), (cx, FRONT - 0.0055, HZ + 0.0029), aqua, coll, bevel=0.0002, rot_x=math.radians(-8))
            yb = FRONT - 0.010
            lathe(f'lc_boot{i}_{k}', [(0.0021, yb), (0.0020, yb - 0.004), (0.0016, yb - 0.010), (0.0011, yb - 0.017)], cx, HZ, aqua, coll, seg=32)
            route = PORTS_ROUTE.get(i)
            mid = route[2] if route else Vector((x * 0.9, HY - 0.09, HZ - 0.16))
            pts = [Vector((cx, yb - 0.016, HZ)), Vector((cx, yb - 0.04, HZ - 0.004)),
                   Vector((mid.x + s * 0.0012, mid.y, mid.z)), Vector((mid.x + s * 0.0012 + 0.004, mid.y + 0.01, mid.z - 0.18))]
            cable(f'om4_cord{i}_{k}', pts, 0.001, jacket, coll)
        if i != 11:
            # duplex clip holding the two connectors
            bbox(f'lc_clip{i}', (2 * P + 0.0046, 0.004, 0.0012), (x, FRONT - 0.011, HZ + 0.0029), aqua, coll, bevel=0.0003)

    # 4) hero: rear patch cord ferrule in the left sleeve, its fibre end face with the glowing core
    s = 25e-6
    prof = [(2.6, 0), (10, 0.12), (18, 0.45), (22.5, 1.2), (24.4, 2.6), (25, 4), (25, 520)]
    fe = lathe('lc_rear_ferrule', [(r * s, FACE + yy * s) for r, yy in prof], AX, HZ, zirc, coll, seg=96)
    fe.data.materials.append(zirc_tip)
    for p in fe.data.polygons:
        if p.center.y < FACE + 3 * s: p.material_index = 1
    disc('lc_core', 0, 1 * s, FACE - 1e-7, AX, HZ, core, coll)
    disc('lc_clad', 1 * s, 2.5 * s, FACE - 1e-7, AX, HZ, clad, coll)
    disc('lc_epoxy', 2.5 * s, 2.6 * s, FACE - 0.5e-7, AX, HZ, epoxy, coll)
    lo = bpy.data.objects.get('port_light')
    if lo:
        lo.location = (AX, FACE - 0.0028, HZ); lo.data.energy = 0.00001; lo.data.shadow_soft_size = 0.00008
        lo.data.color = (0.45, 0.85, 1.0)
        try: lo.visible_camera = False
        except Exception: pass


PORTS_ROUTE = {}


def set_key(ob, path, idx, frame, value):
    v = getattr(ob, path); v[idx] = value; ob.keyframe_insert(path, index=idx, frame=frame)


def camera_keys():
    cam, tgt, foc = bpy.data.objects['CAM'], bpy.data.objects['TARGET'], bpy.data.objects['FOCUS']
    for f in (56, 65, 72):
        bpy.context.scene.frame_set(f)
        for o in (cam, tgt, foc): set_key(o, 'location', 0, f, AX)
    set_key(cam, 'location', 2, 65, HZ); set_key(cam, 'location', 2, 72, HZ); set_key(tgt, 'location', 2, 72, HZ)
    set_key(foc, 'location', 1, 72, FACE)
    cd = cam.data
    for f, v in ((60, 8.0), (66, 16.0), (72, 22.0)):
        cd.dof.aperture_fstop = v; cd.dof.keyframe_insert('aperture_fstop', frame=f)


def fibre_section(path_in, path_out):
    bpy.ops.wm.open_mainfile(filepath=path_in)
    coll = bpy.data.collections.get('hero') or bpy.context.scene.collection
    PORTS_ROUTE.clear()
    build(coll)
    camera_keys()
    bpy.ops.wm.save_as_mainfile(filepath=path_out)
