import bpy, bmesh, math, random
from mathutils import Vector

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.samples = 24
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = 0.03
    s.cycles.use_denoising = True
    s.cycles.denoiser = 'OPENIMAGEDENOISE'
    s.cycles.max_bounces = 6
    s.cycles.diffuse_bounces = 2
    s.cycles.glossy_bounces = 3
    s.cycles.transmission_bounces = 4
    s.cycles.transparent_max_bounces = 4
    s.cycles.caustics_reflective = False
    s.cycles.caustics_refractive = False
    s.cycles.blur_glossy = 1.0
    s.render.use_persistent_data = True
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_depth = '8'
    s.render.film_transparent = False
    try:
        s.view_settings.view_transform = 'AgX'
        s.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    w = bpy.data.worlds.new('World'); s.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.002, 0.0025, 0.003, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
    return s

_mats = {}

def frame_driver(node_value):
    """drive a Value node with the current frame"""
    fc = node_value.outputs[0].driver_add('default_value')
    fc.driver.type = 'SCRIPTED'
    fc.driver.expression = 'frame'
    return fc

def principled(name, color, rough=0.5, metal=0.0, spec=0.5, coat=0.0, emit=None, emit_strength=0.0, alpha=1.0, transmission=0.0, ior=1.45):
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    try: b.inputs['Specular IOR Level'].default_value = spec
    except Exception: pass
    if coat:
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = 0.08
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = emit_strength
    if transmission:
        b.inputs['Transmission Weight'].default_value = transmission
        b.inputs['IOR'].default_value = ior
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
    _mats[name] = m
    return m

def emission(name, color, strength):
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*color, 1); e.inputs[1].default_value = strength
    o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0])
    _mats[name] = m
    return m

def blink_led(name, color, strength=12.0, speed=0.35, duty=0.5, steady=False):
    """LED material, each mesh island/instance blinks differently."""
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links; N.clear()
    out = N.new('ShaderNodeOutputMaterial')
    em = N.new('ShaderNodeEmission'); em.inputs[0].default_value = (*color, 1)
    geo = N.new('ShaderNodeNewGeometry')
    oi = N.new('ShaderNodeObjectInfo')
    fr = N.new('ShaderNodeValue'); frame_driver(fr)
    add1 = N.new('ShaderNodeMath'); add1.operation = 'MULTIPLY_ADD'
    # W = frame*speed + (islandRandom*91 + objRandom*57)
    r1 = N.new('ShaderNodeMath'); r1.operation = 'MULTIPLY_ADD'; r1.inputs[1].default_value = 91.0
    L.new(geo.outputs['Random Per Island'], r1.inputs[0])
    r2 = N.new('ShaderNodeMath'); r2.operation = 'MULTIPLY'; r2.inputs[1].default_value = 57.0
    L.new(oi.outputs['Random'], r2.inputs[0]); L.new(r2.outputs[0], r1.inputs[2])
    L.new(fr.outputs[0], add1.inputs[0]); add1.inputs[1].default_value = speed
    L.new(r1.outputs[0], add1.inputs[2])
    nz = N.new('ShaderNodeTexNoise'); nz.noise_dimensions = '1D'; nz.inputs['Scale'].default_value = 1.6
    L.new(add1.outputs[0], nz.inputs['W'])
    gt = N.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 1.0 - duty
    L.new(nz.outputs['Fac'], gt.inputs[0])
    if steady:
        gt.inputs[1].default_value = -1
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY_ADD'; mul.inputs[1].default_value = strength; mul.inputs[2].default_value = strength * 0.06
    L.new(gt.outputs[0], mul.inputs[0])
    L.new(mul.outputs[0], em.inputs[1])
    L.new(em.outputs[0], out.inputs[0])
    _mats[name] = m
    return m

def perforated(name, base, scale=260.0, radius=0.32, axes='XZ', rough=0.35, metal=0.9, hole_color=(0.004,0.004,0.005)):
    """metal sheet with a hex-ish grid of round holes (object coords)."""
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord')
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    comb = N.new('ShaderNodeCombineXYZ')
    a1, a2 = axes[0], axes[1]
    L.new(sep.outputs[a1], comb.inputs[0]); L.new(sep.outputs[a2], comb.inputs[1])
    sc = N.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; sc.inputs['Scale'].default_value = scale
    L.new(comb.outputs[0], sc.inputs[0])
    # offset every other row by 0.5 (hex)
    sep2 = N.new('ShaderNodeSeparateXYZ'); L.new(sc.outputs[0], sep2.inputs[0])
    rowf = N.new('ShaderNodeMath'); rowf.operation = 'FLOOR'; L.new(sep2.outputs['Y'], rowf.inputs[0])
    par = N.new('ShaderNodeMath'); par.operation = 'MODULO'; par.inputs[1].default_value = 2.0; L.new(rowf.outputs[0], par.inputs[0])
    half = N.new('ShaderNodeMath'); half.operation = 'MULTIPLY'; half.inputs[1].default_value = 0.5; L.new(par.outputs[0], half.inputs[0])
    xo = N.new('ShaderNodeMath'); xo.operation = 'ADD'; L.new(sep2.outputs['X'], xo.inputs[0]); L.new(half.outputs[0], xo.inputs[1])
    comb2 = N.new('ShaderNodeCombineXYZ'); L.new(xo.outputs[0], comb2.inputs[0]); L.new(sep2.outputs['Y'], comb2.inputs[1])
    fr = N.new('ShaderNodeVectorMath'); fr.operation = 'FRACTION'; L.new(comb2.outputs[0], fr.inputs[0])
    sub = N.new('ShaderNodeVectorMath'); sub.operation = 'SUBTRACT'; sub.inputs[1].default_value = (0.5, 0.5, 0)
    L.new(fr.outputs[0], sub.inputs[0])
    ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L.new(sub.outputs[0], ln.inputs[0])
    hole = N.new('ShaderNodeMath'); hole.operation = 'LESS_THAN'; hole.inputs[1].default_value = radius
    L.new(ln.outputs['Value'], hole.inputs[0])
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    L.new(hole.outputs[0], mix.inputs['Factor'])
    mix.inputs['A'].default_value = (*base, 1); mix.inputs['B'].default_value = (*hole_color, 1)
    L.new(mix.outputs['Result'], b.inputs['Base Color'])
    mr = N.new('ShaderNodeMath'); mr.operation = 'MULTIPLY_ADD'; mr.inputs[1].default_value = -metal; mr.inputs[2].default_value = metal
    L.new(hole.outputs[0], mr.inputs[0]); L.new(mr.outputs[0], b.inputs['Metallic'])
    rr = N.new('ShaderNodeMath'); rr.operation = 'MULTIPLY_ADD'; rr.inputs[1].default_value = 1.0 - rough; rr.inputs[2].default_value = rough
    L.new(hole.outputs[0], rr.inputs[0]); L.new(rr.outputs[0], b.inputs['Roughness'])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.6; bump.inputs['Distance'].default_value = 0.0008
    inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    L.new(hole.outputs[0], inv.inputs[1]); L.new(inv.outputs[0], bump.inputs['Height'])
    L.new(bump.outputs[0], b.inputs['Normal'])
    _mats[name] = m
    return m

def grime(mat, amount=0.15, scale=8.0):
    """add subtle roughness variation (fingerprints/dust) to a principled material."""
    nt = mat.node_tree; N = nt.nodes; L = nt.links
    b = N['Principled BSDF']
    if b.inputs['Roughness'].is_linked: return mat
    base = b.inputs['Roughness'].default_value
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 8
    mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = max(0, base - amount); mr.inputs['To Max'].default_value = min(1, base + amount)
    L.new(nz.outputs['Fac'], mr.inputs['Value']); L.new(mr.outputs['Result'], b.inputs['Roughness'])
    return mat

def box(name, size, loc, mat=None, bevel=0.0, segs=2, parent=None, coll=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        md = o.modifiers.new('bev', 'BEVEL'); md.width = bevel; md.segments = segs; md.limit_method = 'ANGLE'
        md.harden_normals = False
    if mat: o.data.materials.append(mat)
    if parent: o.parent = parent
    if coll: move_to(o, coll)
    for p in o.data.polygons: p.use_smooth = False
    return o

def move_to(o, coll):
    for c in list(o.users_collection): c.objects.unlink(o)
    coll.objects.link(o)

def new_coll(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c

def join(objs, name):
    """apply modifiers and join into one mesh (keeps islands)."""
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        bpy.context.view_layer.objects.active = o
        for md in list(o.modifiers):
            bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.object; o.name = name
    return o

def curve_tube(name, pts, radius, mat, res=12, coll=None, handle='AUTO'):
    cd = bpy.data.curves.new(name, 'CURVE'); cd.dimensions = '3D'
    cd.bevel_depth = radius; cd.bevel_resolution = 3; cd.resolution_u = res
    cd.use_fill_caps = True
    sp = cd.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p; bp.handle_left_type = handle; bp.handle_right_type = handle
    o = bpy.data.objects.new(name, cd)
    (coll or bpy.context.scene.collection).objects.link(o)
    cd.materials.append(mat)
    return o
