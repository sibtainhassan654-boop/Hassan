"""Render a model sheet of Chacha Jani (front, 3/4, side, back + expressions)
so the character stays consistent across episodes.

    python3 tools/character_sheet.py  ->  output/chacha_model_sheet.png
"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from lib import core as C, character as CH, anim as A, render as R  # noqa: E402

OUT = os.path.join(ROOT, 'build', 'sheet')
os.makedirs(OUT, exist_ok=True)

C.clear_scene()
ch = CH.build_person('chacha', CH.CHACHA)
poses = [('front', 0, 'neutral', A.IDLE), ('three_quarter', -35, 'happy', A.IDLE), ('side', -90, 'neutral', A.IDLE),
         ('back', 180, 'neutral', A.IDLE), ('shock', 0, 'shock', A.SHOCK), ('angry', 0, 'angry', A.IDLE),
         ('sad', 0, 'sad', A.SINK), ('jump', -60, 'happy', A.JUMP)]
for i, (_, h, expr, pose) in enumerate(poses):
    f = i * 10 + 1
    ch.pose(f, pose)
    ch.at(f, 0, 0, 0, h)
    A.expression(ch, f, expr)
ch.bake()
sc = bpy.context.scene
R.setup(sc, 1, res=(400, 640), studio='outdoor.sl', exposure=0.6)
sc.render.film_transparent = False
sc.world = bpy.data.worlds.new('w')
sc.display.shading.background_type = 'WORLD'
sc.world.color = (0.75, 0.78, 0.8)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.lens = 50
cam.location = (0, -5.2, 1.15)
cam.rotation_euler = (Vector((0, 0, 1.0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
tiles = []
for i, (name, *_ ) in enumerate(poses):
    sc.frame_set(i * 10 + 1)
    sc.render.filepath = os.path.join(OUT, f'{name}.png')
    bpy.ops.render.render(write_still=True)
    tiles.append((name, sc.render.filepath))

font = ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoSansDisplay-Bold.ttf', 30)
sheet = Image.new('RGB', (4 * 400, 2 * 640 + 90), (24, 24, 24))
d = ImageDraw.Draw(sheet)
d.text((20, 20), 'CHACHA JANI  model sheet  (fictional parody character)', font=font, fill=(255, 214, 0))
for i, (name, path) in enumerate(tiles):
    im = Image.open(path).convert('RGB')
    x, y = (i % 4) * 400, 90 + (i // 4) * 640
    sheet.paste(im, (x, y))
    d.text((x + 12, y + 8), name.replace('_', ' ').upper(), font=font, fill=(20, 20, 20))
os.makedirs(os.path.join(ROOT, 'output'), exist_ok=True)
sheet.save(os.path.join(ROOT, 'output', 'chacha_model_sheet.png'))
print('saved model sheet')
