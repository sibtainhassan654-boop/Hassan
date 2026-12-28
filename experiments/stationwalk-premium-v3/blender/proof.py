"""Proof that Blender renders on this processor. python blender/proof.py <out.png>"""
import bpy, sys, time
s = bpy.context.scene
s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = 32; s.cycles.use_denoising = True
s.render.resolution_x, s.render.resolution_y = 720, 1280
s.render.filepath = sys.argv[1]
print('denoisers', [i.identifier for i in s.cycles.bl_rna.properties['denoiser'].enum_items] )
t = time.time(); bpy.ops.render.render(write_still=True); print('CYCLES s', round(time.time() - t, 2))
