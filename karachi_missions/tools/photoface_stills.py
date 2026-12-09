"""Stills of the photo-mapped head (front, turns, expressions) for review.
    python3 tools/photoface_stills.py [out.png]"""
import math, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import bpy
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont
from lib import core as C, character as CH, face as FC

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'build', 'photoface_stills.png')
TMP = os.path.join(ROOT, 'build', 'pstills'); os.makedirs(TMP, exist_ok=True)
C.clear_scene()
ch = CH.build_person('chacha', CH.CHACHA_PHOTO)
face = ch.face
shots = [('neutral', {}, 0), ('turn L', {}, 28), ('turn R', {}, -28), ('blink', dict(blinkL=1, blinkR=1), 0),
         ('talk A', FC.VISEMES['A'], 0), ('talk O', FC.VISEMES['O'], 0), ('smile', FC.EXPRESSIONS['grin'], 0),
         ('angry', dict(FC.EXPRESSIONS['angry'], flush=0.35), 0), ('confused', FC.EXPRESSIONS['confused'], 0),
         ('look left', dict(gaze_x=1), 0), ('3/4 talk', FC.VISEMES['A'], 35)]
face.bake(1, len(shots), lambda f: dict(shots[f - 1][1]))
rig = ch.rig
for i, (_, _, yaw) in enumerate(shots):
    rig.rotation_euler = (0, 0, math.radians(yaw))
    rig.keyframe_insert('rotation_euler', frame=i + 1)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = 16
sc.render.resolution_x, sc.render.resolution_y = 360, 450
sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('w'); sc.world = w; w.color = (0.42, 0.47, 0.52)
for nm, rot, en, col in (('key', (55, 0, -35), 3.0, (1, 0.96, 0.9)), ('fill', (70, 0, 50), 1.2, (0.85, 0.9, 1)), ('rim', (110, 0, 170), 2.5, (1, 1, 1))):
    L = bpy.data.objects.new(nm, bpy.data.lights.new(nm, 'SUN')); L.data.energy = en; L.data.color = col
    L.rotation_euler = [math.radians(a) for a in rot]; sc.collection.objects.link(L)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 50
tgt = Vector((0, -0.05, 1.62)); pos = Vector((0, -2.0, 1.66))
cam.location = pos; cam.rotation_euler = (tgt - pos).to_track_quat('-Z', 'Y').to_euler()
tiles = []
for i, (n, _, _) in enumerate(shots):
    sc.frame_set(i + 1)
    sc.render.filepath = os.path.join(TMP, f'{i:02d}.png')
    bpy.ops.render.render(write_still=True)
    tiles.append((n, sc.render.filepath))
ref = Image.open(os.path.join(ROOT, 'assets', 'reference', 'chacha_ref.jpg')).convert('RGB').crop((60, 40, 420, 490)).resize((360, 450))
cols = 4
sheet = Image.new('RGB', (cols * 360, 3 * 450), (20, 20, 20))
sheet.paste(ref, (0, 0))
f = ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf', 22)
d = ImageDraw.Draw(sheet); d.text((8, 8), 'REFERENCE', font=f, fill=(255, 220, 0))
for k, (lab, p) in enumerate(tiles):
    x, y = ((k + 1) % cols) * 360, ((k + 1) // cols) * 450
    sheet.paste(Image.open(p).convert('RGB'), (x, y)); d.text((x + 8, y + 8), lab, font=f, fill=(255, 220, 0))
sheet.save(OUT); print('saved', OUT)
