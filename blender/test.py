import bpy, time
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES'
s.cycles.device='CPU'
s.cycles.samples=32
s.cycles.use_denoising=True
print("denoisers", [d for d in ('OPENIMAGEDENOISE','OPTIX')])
bpy.ops.mesh.primitive_monkey_add()
bpy.ops.object.light_add(type='AREA', location=(2,-2,3))
bpy.ops.object.camera_add(location=(0,-4,0.5), rotation=(1.45,0,0))
s.camera=bpy.context.object
s.render.resolution_x=640; s.render.resolution_y=360
s.render.filepath='/home/claude/renders/test.png'
t=time.time(); bpy.ops.render.render(write_still=True); print("time",time.time()-t)
print(bpy.app.version_string)
