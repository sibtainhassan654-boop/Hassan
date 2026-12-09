"""Render expression stills of the HD face (front + 3/4) for likeness review.
    python3 tools/face_stills.py [out.png]"""
import math, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import bpy
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont
from lib import core as C, character as CH, face as FC

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'build', 'face_stills.png')
TMP = os.path.join(ROOT, 'build', 'stills'); os.makedirs(TMP, exist_ok=True)
C.clear_scene()
ch = CH.build_person('chacha', CH.CHACHA_HD)
face = ch.face
names = ['neutral', 'smile', 'angry', 'confused', 'surprised', 'blink', 'talk_A', 'talk_O']
def layer(f):
    n = names[f - 1]
    if n == 'blink': return dict(blinkL=1, blinkR=1)
    if n.startswith('talk_'): return dict(FC.VISEMES[n[5:]])
    return dict(FC.EXPRESSIONS[n])
face.bake(1, len(names), layer)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = 16
sc.render.resolution_x, sc.render.resolution_y = 360, 450
sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('w'); sc.world = w; w.color = (0.42, 0.47, 0.52)
for nm, rot, en, col in (('key', (55, 0, -35), 3.5, (1, 0.95, 0.85)), ('fill', (70, 0, 50), 1.2, (0.8, 0.9, 1)), ('rim', (110, 0, 170), 2.5, (1, 1, 1))):
    L = bpy.data.objects.new(nm, bpy.data.lights.new(nm, 'SUN')); L.data.energy = en; L.data.color = col
    L.rotation_euler = [math.radians(a) for a in rot]; sc.collection.objects.link(L)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 70
tgt = Vector((0, -0.05, 1.62))
tiles = []
for view, pos in (('front', (0, -1.75, 1.68)), ('34', (-0.95, -1.5, 1.7))):
    cam.location = pos
    cam.rotation_euler = (tgt - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    for i, n in enumerate(names):
        if view == '34' and n not in ('neutral', 'smile', 'angry', 'confused'): continue
        sc.frame_set(i + 1)
        sc.render.filepath = os.path.join(TMP, f'{view}_{n}.png')
        bpy.ops.render.render(write_still=True)
        tiles.append((f'{n} ({view})', sc.render.filepath))
ref = Image.open('/root/.claude/uploads/e4c42298-bcf3-56d1-8c4a-4aae83c96140/75841117-image.jpg').convert('RGB').crop((100, 90, 380, 440)).resize((360, 450))
cols = 5
sheet = Image.new('RGB', (cols * 360, 3 * 450), (20, 20, 20))
sheet.paste(ref, (0, 0))
f = ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf', 22)
d = ImageDraw.Draw(sheet); d.text((8, 8), 'REFERENCE', font=f, fill=(255, 220, 0))
for k, (lab, p) in enumerate(tiles):
    x, y = ((k + 1) % cols) * 360, ((k + 1) // cols) * 450
    sheet.paste(Image.open(p).convert('RGB'), (x, y)); d.text((x + 8, y + 8), lab, font=f, fill=(255, 220, 0))
sheet.save(OUT); print('saved', OUT)
