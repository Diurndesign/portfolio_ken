"""Compute the monitor's screen corners in image space (0..1) for the last frame of each camera."""
import bpy, json
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
# run inside Blender with C_desk.blend open (Scripting tab)
s = bpy.context.scene
scr = bpy.data.objects['SCREEN']
corners = [scr.matrix_world @ Vector(v.co) for v in scr.data.vertices]
out = {}
for cam in ('CAM_D', 'CAM_M'):
    s.camera = bpy.data.objects[cam]; s.frame_set(s.frame_end)
    pts = [world_to_camera_view(s, s.camera, c) for c in corners]
    xs = [p.x for p in pts]; ys = [1 - p.y for p in pts]
    out[cam] = [[min(xs), min(ys)], [max(xs), min(ys)], [max(xs), max(ys)], [min(xs), max(ys)]]
print(json.dumps(out, indent=1))
