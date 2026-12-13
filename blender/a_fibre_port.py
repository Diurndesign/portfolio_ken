"""Turn the hero port of the patch panel (scene A) into an aqua LC duplex keystone coupler
(OM3/OM4 fibre), so the camera dives into a fibre port: aperture -> zirconia split sleeve ->
end face of the patch cord ferrule plugged from the rear (with its glowing 50 µm core).
Same geometry as the start of scene B (B_fibre.blend), so the cut between A and B is a match cut.
Usage inside Blender: fibre_port(path_in, path_out)"""
import bpy, bmesh, math
from mathutils import Vector

HX, PF, HZ = -0.0102, 7.675, 1.456614      # hero port centre / front plane (from scene_a_meta.json)
AX = HX - 0.003125                           # left LC aperture = camera axis
FACE = PF + 0.022                            # end face of the rear ferrule


def _mat(name, color, rough=0.4, emit=None, es=0.0, sss=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = es
    if sss: b.inputs['Subsurface Weight'].default_value = sss
    return m


def _obj(name, bm, mat, coll, smooth=False):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    return o


def _box(name, size, loc, mat, coll):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0] + loc[0], v.co.y * size[1] + loc[1], v.co.z * size[2] + loc[2]))
    return _obj(name, bm, mat, coll)


def _ring(r, y, cx, cz, seg, a0=0.0, a1=2 * math.pi, bm=None):
    n = seg + 1 if a1 - a0 < 2 * math.pi - 1e-6 else seg
    return [bm.verts.new((cx + r * math.cos(a0 + (a1 - a0) * i / seg), y, cz + r * math.sin(a0 + (a1 - a0) * i / seg))) for i in range(n)]


def _faces(bm, a, b, closed):
    n = len(a)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))


def _tube(name, rin, rout, y0, y1, mat, coll, gap_deg=0.0, seg=96):
    bm = bmesh.new()
    closed = gap_deg == 0
    g = math.radians(gap_deg) / 2
    a0, a1 = (0.0, 2 * math.pi) if closed else (math.pi / 2 + g, math.pi / 2 + 2 * math.pi - g)
    oi, oo = _ring(rin, y0, AX, HZ, seg, a0, a1, bm), _ring(rout, y0, AX, HZ, seg, a0, a1, bm)
    ei, eo = _ring(rin, y1, AX, HZ, seg, a0, a1, bm), _ring(rout, y1, AX, HZ, seg, a0, a1, bm)
    _faces(bm, oo, eo, closed); _faces(bm, ei, oi, closed)
    _faces(bm, oi, oo, closed); _faces(bm, eo, ei, closed)
    if not closed:
        for k in (0, -1):
            bm.faces.new((oi[k], oo[k], eo[k], ei[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _obj(name, bm, mat, coll, smooth=True)


def _disc(name, r0, r1, y, mat, coll, seg=96, cx=None):
    cx = AX if cx is None else cx
    bm = bmesh.new()
    out = _ring(r1, y, cx, HZ, seg, bm=bm)
    if r0 > 0:
        inn = _ring(r0, y, cx, HZ, seg, bm=bm); _faces(bm, out, inn, True)
    else:
        bm.faces.new(out)
    for f in bm.faces:
        f.normal_update()
        if f.normal.y > 0: f.normal_flip()
    return _obj(name, bm, mat, coll)


def _lathe(name, prof, mat, coll, seg=128):
    bm = bmesh.new(); rings = [_ring(r, PF + 0.022 + y, AX, HZ, seg, bm=bm) for r, y in prof]
    for a, b in zip(rings[:-1], rings[1:]): _faces(bm, a, b, True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _obj(name, bm, mat, coll, smooth=True)


def _set_key(ob, path, idx, frame, value):
    v = getattr(ob, path); v[idx] = value
    ob.keyframe_insert(path, index=idx, frame=frame)


def build(coll):
    # remove the RJ45 jack of the hero port (cavity walls, back, gold pins, glow plane)
    for o in list(bpy.data.objects):
        n = o.name.split('.')[0]
        if n in ('wall', 'back', 'pin', 'port_glow') and abs(o.location.x - HX) < 0.0066 \
                and abs(o.location.z - HZ) < 0.009 and PF - 0.002 < o.location.y < PF + 0.045:
            bpy.data.objects.remove(o, do_unlink=True)
    aqua = _mat('lc_aqua_a', (0.03, 0.52, 0.56), 0.32, sss=0.2)
    aqua_d = _mat('lc_aqua_dark_a', (0.012, 0.16, 0.18), 0.45)
    aqua_glow = _mat('lc_aqua_glow_a', (0.012, 0.16, 0.18), 0.45, emit=(0.1, 0.7, 1.0), es=0.8)
    zirc = _mat('zirconia_a', (0.80, 0.78, 0.74), 0.2, sss=0.15)
    zirc_tip = _mat('zirconia_tip_a', (0.82, 0.80, 0.76), 0.06)
    clad = _mat('cladding_a', (0.006, 0.012, 0.016), 0.03, emit=(0.18, 0.72, 1.0), es=0.05)
    core = bpy.data.materials.get('core_a') or bpy.data.materials.new('core_a')
    core.use_nodes = True; nt = core.node_tree; nt.nodes.clear()
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (0.18, 0.72, 1.0, 1); em.inputs[1].default_value = 40.0
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], o_.inputs[0])
    epoxy = _mat('epoxy_a', (0.12, 0.06, 0.01), 0.1)

    W, H, A, P = 0.0118, 0.0102, 0.0046, 0.003125
    y = PF + 0.00025
    _box('lc_cpl_top', (W, 0.0015, (H - A) / 2), (HX, y, HZ + A / 2 + (H - A) / 4), aqua, coll)
    _box('lc_cpl_bot', (W, 0.0015, (H - A) / 2), (HX, y, HZ - A / 2 - (H - A) / 4), aqua, coll)
    side = W / 2 - P - A / 2
    _box('lc_cpl_l', (side, 0.0015, A), (HX - W / 2 + side / 2, y, HZ), aqua, coll)
    _box('lc_cpl_r', (side, 0.0015, A), (HX + W / 2 - side / 2, y, HZ), aqua, coll)
    _box('lc_cpl_m', (2 * P - A, 0.0015, A), (HX, y, HZ), aqua, coll)
    for k, cx in enumerate((HX - P, HX + P)):
        d0, d1 = PF + 0.001, PF + 0.011
        t = 0.0003
        for (sx, sz, w, h) in ((0, 1, A, t), (0, -1, A, t), (1, 0, t, A), (-1, 0, t, A)):
            _box('lc_ap', (w, d1 - d0, h), (cx + sx * (A / 2 + t / 2), (d0 + d1) / 2, HZ + sz * (A / 2 + t / 2)), aqua_d, coll)
        _disc('lc_ap_back', 0.0016, 0.0036, d1, aqua_glow if k == 0 else aqua_d, coll, cx=cx)
    # sleeve holder + zirconia split sleeve (slit at the top)
    _tube('lc_sleeve_holder', 0.00078, 0.0016, PF + 0.011, PF + 0.034, aqua_d, coll)
    _tube('lc_split_sleeve', 0.000626, 0.00075, PF + 0.0112, PF + 0.034, zirc, coll, gap_deg=7)
    # rear patch cord ferrule: domed PC polish, fibre glued in the bore
    s = 25e-6
    prof = [(2.6, 0), (10, 0.12), (18, 0.45), (22.5, 1.2), (24.4, 2.6), (25, 4), (25, 520)]
    fe = _lathe('lc_rear_ferrule', [(r * s, yy * s) for r, yy in prof], zirc, coll)
    fe.data.materials.append(zirc_tip)
    for p in fe.data.polygons:
        if p.center.y < FACE + 3 * s: p.material_index = 1
    _disc('lc_core', 0, 1 * s, FACE - 1e-7, core, coll)
    _disc('lc_clad', 1 * s, 2.5 * s, FACE - 1e-7, clad, coll)
    _disc('lc_epoxy', 2.5 * s, 2.6 * s, FACE - 0.5e-7, epoxy, coll)
    # the small hero light moves into the sleeve, in front of the face
    lo = bpy.data.objects.get('port_light')
    if lo:
        lo.location = (AX, FACE - 0.0028, HZ); lo.data.energy = 0.00001; lo.data.shadow_soft_size = 0.00008
        lo.data.color = (0.45, 0.85, 1.0)
        try: lo.visible_camera = False
        except Exception: pass


def camera_keys():
    cam, tgt, foc = bpy.data.objects['CAM'], bpy.data.objects['TARGET'], bpy.data.objects['FOCUS']
    for f in (56, 65, 72):
        bpy.context.scene.frame_set(f)
        _set_key(cam, 'location', 0, f, AX); _set_key(tgt, 'location', 0, f, AX); _set_key(foc, 'location', 0, f, AX)
    _set_key(cam, 'location', 2, 65, HZ); _set_key(cam, 'location', 2, 72, HZ)
    _set_key(tgt, 'location', 2, 72, HZ)
    _set_key(foc, 'location', 1, 72, FACE)
    cd = cam.data
    for f, v in ((60, 8.0), (66, 16.0), (72, 22.0)):
        cd.dof.aperture_fstop = v; cd.dof.keyframe_insert('aperture_fstop', frame=f)


def fibre_port(path_in, path_out):
    bpy.ops.wm.open_mainfile(filepath=path_in)
    coll = bpy.data.collections.get('hero') or bpy.context.scene.collection
    build(coll)
    camera_keys()
    bpy.ops.wm.save_as_mainfile(filepath=path_out)
