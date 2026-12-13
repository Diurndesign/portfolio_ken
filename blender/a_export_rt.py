"""Export the server room (chapter A) for the real-time site version (rt/).

Run inside Blender 5.3 (Scripting tab, or through the MCP addon) on the PC:
    exec(open(r"...\\blender\\a_export_rt.py").read())

What it writes into Documents/Lipatech-3D/rt/ :
  A_rt.blend      working copy (curves converted, lightmap UVs added)
  A_meta.json     camera track (4 samples per frame, three.js Y-up), lights, emission strengths
  A_room.glb      the scene (collection instances kept as shared meshes, _rnd = random per LED)
  A_env.hdr       equirectangular environment from the middle of the aisle, ceiling tubes hidden
                  (they come back as live area lights); the site uses a desaturated 512x256 copy
  LM_*.hdr        Cycles diffuse light (direct + bounce) baked on floor, ceiling and end wall

Then, on the dev machine: convert LM_*.hdr to sRGB PNG with the scales of room.js (LMK: floor 1.1,
ceil 0.5, wall 2.0), shrink A_env.hdr to 512x256 (A_env_s.hdr) and rebuild rt/room.js:
    npm i three@0.187.0 esbuild && npx esbuild room.js --bundle --minify --format=iife --outfile=rt/room.js
"""
import bpy, bmesh, json, os, random, math, time
from mathutils import Matrix

SRC = os.path.join(os.path.expanduser('~'), 'Documents', 'Lipatech-3D', 'blend', 'A_leds_on.blend')
OUT = os.path.join(os.path.expanduser('~'), 'Documents', 'Lipatech-3D', 'rt')
os.makedirs(OUT, exist_ok=True)


def ctx():
    win = bpy.context.window_manager.windows[0]
    area = next((a for a in win.screen.areas if a.type == 'VIEW_3D'), win.screen.areas[0])
    return bpy.context.temp_override(window=win, area=area, screen=win.screen)


bpy.ops.wm.open_mainfile(filepath=SRC)
s = bpy.context.scene

# 1. one random value per LED (mesh island) -> glTF attribute _rnd, drives the blinking in the browser
led_mats = {m.name for m in bpy.data.materials if m.name.startswith('led_')}
done = set()
for o in bpy.data.objects:
    if o.type != 'MESH' or o.data.name in done:
        continue
    if not any(sl.material and sl.material.name in led_mats for sl in o.material_slots):
        continue
    me = o.data; done.add(me.name)
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    vals = [0.0] * len(bm.verts); seen = set(); rng = random.Random(len(me.name) * 7919 + len(bm.verts))
    for f in bm.faces:
        if f.index in seen:
            continue
        stack, isl = [f], []; seen.add(f.index)
        while stack:
            g = stack.pop(); isl.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen:
                        seen.add(h.index); stack.append(h)
        r = rng.random()
        for g in isl:
            for v in g.verts:
                vals[v.index] = r
    bm.free()
    a = me.attributes.get('_rnd') or me.attributes.new('_rnd', 'FLOAT', 'POINT')
    a.data.foreach_set('value', vals)

# 2. camera track + lights + emission strengths (Blender Z-up -> glTF Y-up)
C = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
cam = s.camera; cd = cam.data; foc = cd.dof.focus_object
trk = []; f = 1.0
while f <= 72.0001:
    s.frame_set(int(math.floor(f)), subframe=f - math.floor(f))
    M = C @ cam.matrix_world
    fd = (foc.matrix_world.translation - cam.matrix_world.translation).length if foc else cd.dof.focus_distance
    trk.append({'f': round(f, 3), 'm': [round(M[r][c], 6) for c in range(4) for r in range(4)], 'lens': round(cd.lens, 4), 'fd': round(fd, 5), 'fs': round(cd.dof.aperture_fstop, 3)})
    f += 0.25
lights = []
for o in s.objects:
    if o.type == 'LIGHT':
        L = o.data; M = C @ o.matrix_world
        lights.append({'name': o.name, 'type': L.type, 'energy': L.energy, 'color': list(L.color), 'size': [getattr(L, 'size', 0), getattr(L, 'size_y', 0)], 'shape': getattr(L, 'shape', ''), 'm': [M[r][c] for c in range(4) for r in range(4)]})
emis = {}
for m in bpy.data.materials:
    if m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type == 'EMISSION':
                emis[m.name] = [list(n.inputs['Color'].default_value), n.inputs['Strength'].default_value]
w = s.world.node_tree.nodes.get('Background')
json.dump({'cam': trk, 'lights': lights, 'emis': emis, 'world': [list(w.inputs[0].default_value), w.inputs[1].default_value], 'sensor': cd.sensor_width, 'clip': [cd.clip_start, cd.clip_end]}, open(os.path.join(OUT, 'A_meta.json'), 'w'))
s.frame_set(1)

# 3. curves (patch cords) -> meshes
dg = bpy.context.evaluated_depsgraph_get()
for o in [o for o in bpy.data.objects if o.type == 'CURVE']:
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    no = bpy.data.objects.new(o.name + '_m', me)
    for c in o.users_collection:
        c.objects.link(no)
    no.hide_render = o.hide_render; no.parent = o.parent
    no.matrix_parent_inverse = o.matrix_parent_inverse.copy(); no.matrix_basis = o.matrix_basis.copy()
    bpy.data.objects.remove(o)

# 4. lightmaps: floor, ceiling, end wall (planar UV "LM" = glTF TEXCOORD_1)
s.render.engine = 'CYCLES'; s.cycles.device = 'GPU'; s.cycles.samples = 768
for name, (a, b, wpx, hpx) in {'floor': (0, 1, 768, 2112), 'ceiling': (0, 1, 256, 704), 'endwall': (0, 2, 1024, 424)}.items():
    o = bpy.data.objects[name]; me = o.data
    lm = me.uv_layers.get('LM') or me.uv_layers.new(name='LM')
    cs = [o.matrix_world @ v.co for v in me.vertices]
    lo = [min(c[i] for c in cs) for i in range(3)]; hi = [max(c[i] for c in cs) for i in range(3)]
    for poly in me.polygons:
        for li in poly.loop_indices:
            c = cs[me.loops[li].vertex_index]
            lm.data[li].uv = ((c[a] - lo[a]) / (hi[a] - lo[a]), (c[b] - lo[b]) / (hi[b] - lo[b]))
    me.uv_layers.active = lm
    img = bpy.data.images.new('LM_' + name, wpx, hpx, float_buffer=True)
    nt = o.material_slots[0].material.node_tree
    n = nt.nodes.new('ShaderNodeTexImage'); n.image = img; nt.nodes.active = n
    for ob in s.objects:
        ob.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    with ctx():
        bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=4, use_clear=True)
    img.filepath_raw = os.path.join(OUT, 'LM_' + name + '.hdr'); img.file_format = 'HDR'; img.save()
    me.uv_layers.active = me.uv_layers['UVMap']; nt.nodes.remove(n)

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'A_rt.blend'))

# 5. glTF (only what the camera can see: the PROTOTYPES collection is excluded, its instances are kept)
with ctx():
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'A_room.glb'), export_format='GLB', use_visible=True, use_renderable=True,
                              export_apply=True, export_gpu_instances=True, export_cameras=False, export_lights=False,
                              export_animations=False, export_yup=True, export_attributes=True, export_texcoords=True,
                              export_normals=True, export_materials='EXPORT', export_meshopt_compression_enable=False)

# 6. environment for reflections / ambient: from the middle of the aisle, ceiling tubes hidden
for o in bpy.data.objects:
    if o.type == 'MESH' and any(sl.material and sl.material.name == 'ceiling_led' for sl in o.material_slots):
        o.visible_camera = False; o.visible_glossy = False
pd = bpy.data.cameras.new('PANO'); pd.type = 'PANO'
try:
    pd.panorama_type = 'EQUIRECTANGULAR'
except Exception:
    pd.cycles.panorama_type = 'EQUIRECTANGULAR'
pc = bpy.data.objects.new('PANO', pd); s.collection.objects.link(pc)
pc.location = (0, 3.9, 1.5); pc.rotation_euler = (math.pi / 2, 0, 0); s.camera = pc
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 1024, 512, 100
s.cycles.samples = 256; s.cycles.use_denoising = True; s.render.use_motion_blur = False
s.render.image_settings.file_format = 'HDR'; s.view_settings.view_transform = 'Standard'; s.view_settings.look = 'None'
s.render.filepath = os.path.join(OUT, 'A_env.hdr')
bpy.ops.render.render(write_still=True)
print('done', OUT)
