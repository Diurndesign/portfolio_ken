import sys; sys.argv = sys.argv
import bpy, time, os
argv = sys.argv[sys.argv.index('--')+1:]
blend, outdir, w, h, samples = argv[0], argv[1], int(argv[2]), int(argv[3]), int(argv[4])
frames = [int(x) for x in argv[5].split(',')] if len(argv) > 5 and argv[5] != 'all' else None
bpy.ops.wm.open_mainfile(filepath=blend)
s = bpy.context.scene
if os.environ.get('CAM') and os.environ['CAM'] in bpy.data.objects: s.camera = bpy.data.objects[os.environ['CAM']]
s.render.resolution_x, s.render.resolution_y = w, h
s.render.resolution_percentage = 100
s.cycles.samples = samples
s.render.threads_mode = 'AUTO'
os.makedirs(outdir, exist_ok=True)
fr = frames or list(range(s.frame_start, s.frame_end + 1))
skip = len(argv) > 6 and argv[6] == 'skip'
for f in fr:
    out = f'{outdir}/f{f:04d}.png'
    if skip and os.path.exists(out): continue
    t = time.time()
    s.frame_set(f)
    s.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print(f'FRAME {f} {time.time()-t:.1f}s', flush=True)
