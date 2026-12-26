"""Environment test still for the 'normal video' style (Karachi main road, EEVEE).
    python3 episodes/road_test/env_still.py [--res 540x960] [--out file.png]"""
import argparse, math, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import bpy
from mathutils import Vector
from lib import core as C, character as CH, road as RD, anim as A

ap = argparse.ArgumentParser()
ap.add_argument('--res', default='540x960')
ap.add_argument('--out', default=os.path.join(ROOT, 'output', 'road_env_test.png'))
ap.add_argument('--samples', type=int, default=24)
a = ap.parse_args()

t0 = time.time()
C.clear_scene()
sc = bpy.context.scene
RD.build()
RD.lighting(sc)
sc.eevee.taa_render_samples = a.samples
# cars: one stopped beside the camera (left), others ahead in the lanes
RD.hatchback('car_near', (-3.4, 0.5, 0), heading=0)
RD.hatchback('car_a', (-1.6, -9.0, 0), heading=0)
RD.hatchback('car_b', (2.4, -13.0, 0), heading=0)
RD.hatchback('car_c', (2.2, -38.0, 0), heading=0)
RD.hatchback('car_d', (-1.8, -55.0, 0), heading=0, color='#c9ccd0')
RD.hatchback('car_e', (-14.0, -40.0, 0), heading=180, color='#8b1d1d')
RD.hatchback('car_f', (-12.5, -90.0, 0), heading=180)
# Chacha walking away from the camera along the lane
ch = CH.build_person('chacha', CH.CHACHA_PHOTO)
walk = dict(A.IDLE, **{'thigh.L': (-22, 0, 0), 'shin.L': (18, 0, 0), 'thigh.R': (16, 0, 0), 'shin.R': (10, 0, 0),
                       'upperarm.L': (18, 0, -4), 'upperarm.R': (-18, 0, 4)})
ch.pose(1, walk)
ch.at(1, 0.2, -2.0, 0, 0)
ch.face.bake(1, 1, lambda f: {})
ch.bake()
# a couple of pedestrians on the median
for i, (x, y) in enumerate(((-6.6, -16.0), (-7.6, -30.0))):
    p = CH.build_person(f'ped{i}', dict(skin='#a8744f', kameez=['#c0662e', '#e8e2d2'][i], shalwar=['#c9b79a', '#e2dccb'][i],
                                         cap='hair', mustache='#161210', brows='#161210', belly=0.3))
    p.pose(1, A.IDLE); p.at(1, x, y, 0.17, 160 if i == 0 else 20); p.bake()

cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 24
cam.data.clip_end = 1000
pos, tgt = Vector((0.6, 3.6, 1.75)), Vector((-0.4, -25.0, 1.9))
cam.location = pos; cam.rotation_euler = (tgt - pos).to_track_quat('-Z', 'Y').to_euler()
w, h = (int(v) for v in a.res.split('x'))
sc.render.resolution_x, sc.render.resolution_y = w, h
sc.render.film_transparent = False
sc.render.image_settings.file_format = 'PNG'
sc.frame_set(1)
sc.render.filepath = a.out
print(f'built in {time.time()-t0:.1f}s, {len(bpy.data.objects)} objects', flush=True)
t1 = time.time()
bpy.ops.render.render(write_still=True)
print(f'rendered {a.out} in {time.time()-t1:.1f}s', flush=True)
