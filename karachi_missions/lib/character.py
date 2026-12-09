"""Reusable rigged low-poly people.

`build_person(name, cfg)` makes an armature with a full body bone chain
(hips, spine, neck, head, jaw, brows, arms, legs, feet) and attaches
segmented low-poly body parts to the bones, PS2 style (rigid skinning).
The same builder makes the hero (Chacha Jani) and every street NPC.
The rig faces -Y; its left side is +X.
"""
import math
import bpy
from mathutils import Vector
from . import core as C

BONES = {
    # name: (head, tail, parent)
    'hips': ((0, 0, 0.95), (0, 0, 1.08), None),
    'spine': ((0, 0, 1.08), (0, 0, 1.40), 'hips'),
    'neck': ((0, 0, 1.40), (0, 0, 1.50), 'spine'),
    'head': ((0, 0, 1.50), (0, 0, 1.90), 'neck'),
    'jaw': ((0, -0.05, 1.62), (0, -0.13, 1.56), 'head'),
    'brow.L': ((0.075, -0.19, 1.745), (0.075, -0.25, 1.745), 'head'),
    'brow.R': ((-0.075, -0.19, 1.745), (-0.075, -0.25, 1.745), 'head'),
    'upperarm.L': ((0.24, 0, 1.37), (0.27, 0, 1.10), 'spine'),
    'forearm.L': ((0.27, 0, 1.10), (0.28, 0, 0.85), 'upperarm.L'),
    'hand.L': ((0.28, 0, 0.85), (0.28, 0, 0.76), 'forearm.L'),
    'upperarm.R': ((-0.24, 0, 1.37), (-0.27, 0, 1.10), 'spine'),
    'forearm.R': ((-0.27, 0, 1.10), (-0.28, 0, 0.85), 'upperarm.R'),
    'hand.R': ((-0.28, 0, 0.85), (-0.28, 0, 0.76), 'forearm.R'),
    'thigh.L': ((0.1, 0, 0.95), (0.1, 0, 0.52), 'hips'),
    'shin.L': ((0.1, 0, 0.52), (0.1, 0, 0.1), 'thigh.L'),
    'foot.L': ((0.1, 0, 0.1), (0.1, -0.15, 0.03), 'shin.L'),
    'thigh.R': ((-0.1, 0, 0.95), (-0.1, 0, 0.52), 'hips'),
    'shin.R': ((-0.1, 0, 0.52), (-0.1, 0, 0.1), 'thigh.R'),
    'foot.R': ((-0.1, 0, 0.1), (-0.1, -0.15, 0.03), 'shin.R'),
}

# Hero preset: a fictional parody character ("Chacha Jani").
CHACHA = dict(
    skin='#c79a78', kameez='#36c24a', shalwar='#2fae42', placket='#279136',
    cap='tall_black', beard='long_white', mustache='#ececec', brows='#d8d8d8',
    glasses=True, belly=0.45, hair='#e8e8e8', shoes='#5a3b22',
)
# Hero with the high-detail acting face (used from the face-test onwards).
# Hero with the user's reference photo mapped onto a 3D relief head (face kept identical to the picture).
CHACHA_PHOTO = dict(CHACHA, face='photo')
CHACHA_HD = dict(CHACHA, face='hd', skin_hd='#c99c82', lid_hd='#c0927a', moustache_hd='#b0aaa3')


def _make_armature(name, loc):
    arm = bpy.data.armatures.new(name + '_arm')
    rig = bpy.data.objects.new(name, arm)
    C._collection('Characters').objects.link(rig)
    rig.location = loc
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.edit_bones
    for bname, (h, t, par) in BONES.items():
        b = eb.new(bname)
        b.head, b.tail = Vector(h), Vector(t)
        b.roll = 0.0
        if par:
            b.parent = eb[par]
            b.use_connect = False
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in rig.pose.bones:
        pb.rotation_mode = 'XYZ'
    arm.display_type = 'STICK'
    rig.show_in_front = True
    return rig


def build_person(name, cfg, loc=(0, 0, 0), heading=0.0):
    """Build a rigged person. heading in degrees (0 = facing -Y)."""
    rig = _make_armature(name, (0, 0, 0))
    M = lambda k, c: C.mat(f'{name}_{k}', c)
    skin = M('skin', cfg['skin'])
    kam = M('kameez', cfg['kameez'])
    sha = M('shalwar', cfg['shalwar'])
    dark = M('placket', cfg.get('placket', '#222222'))
    black = C.mat('black', '#101010')
    white = C.mat('eye_white', '#f4f4f0')
    mouth_m = C.mat('mouth', '#3a0d0d')
    co = 'Characters'
    parts = {}

    def P(ob, bone):
        C.set_bone_parent(ob, rig, bone)
        return ob

    belly = cfg.get('belly', 0.6)
    # --- torso -----------------------------------------------------------
    P(C.cyl(f'{name}_torso', 0.20, 0.48, (0, 0, 1.17), m=kam, r2=0.235, verts=8,
            scale=(1, 0.68, 1), coll=co), 'spine')
    P(C.sphere(f'{name}_belly', 0.16, (0, -0.05 - 0.04 * belly, 1.08), m=kam, seg=8, rings=6,
               scale=(1.05, 0.45 + 0.35 * belly, 0.9), coll=co), 'hips')
    P(C.box(f'{name}_placket', (0.05, 0.02, 0.26), (0, -0.165, 1.27), m=dark, coll=co), 'spine')
    for i in range(3):
        P(C.sphere(f'{name}_btn{i}', 0.011, (0, -0.178, 1.36 - i * 0.07), m=C.mat('button', '#f0e6c8'),
                   seg=6, rings=4, coll=co), 'spine')
    P(C.cyl(f'{name}_collar', 0.085, 0.05, (0, -0.01, 1.42), m=dark, verts=8, coll=co), 'spine')
    P(C.cyl(f'{name}_skirt', 0.30, 0.50, (0, 0, 0.74), m=kam, r2=0.21, verts=10,
            scale=(1, 0.8, 1), coll=co), 'hips')
    # --- legs (shalwar) ------------------------------------------------------
    for s, sx in (('L', 1), ('R', -1)):
        P(C.cyl(f'{name}_thigh.{s}', 0.095, 0.46, (0.1 * sx, 0, 0.74), m=sha, r2=0.11, verts=8, coll=co), f'thigh.{s}')
        P(C.cyl(f'{name}_shin.{s}', 0.06, 0.44, (0.1 * sx, 0, 0.31), m=sha, r2=0.09, verts=8, coll=co), f'shin.{s}')
        P(C.box(f'{name}_foot.{s}', (0.1, 0.24, 0.05), (0.1 * sx, -0.05, 0.03), m=C.mat(f'{name}_shoe', cfg.get('shoes', '#4a3020')), coll=co), f'foot.{s}')
        P(C.box(f'{name}_toes.{s}', (0.085, 0.12, 0.04), (0.1 * sx, -0.09, 0.07), m=skin, coll=co), f'foot.{s}')
        # --- arms --------------------------------------------------------------
        P(C.cyl(f'{name}_uarm.{s}', 0.07, 0.30, (0.255 * sx, 0, 1.235), m=kam, r2=0.075, verts=8,
                rot=(0, 6 * sx, 0), coll=co), f'upperarm.{s}')
        P(C.cyl(f'{name}_farm.{s}', 0.068, 0.27, (0.275 * sx, 0, 0.975), m=kam, r2=0.066, verts=8, coll=co), f'forearm.{s}')
        P(C.sphere(f'{name}_hand.{s}', 0.055, (0.28 * sx, -0.01, 0.80), m=skin, seg=8, rings=5,
                   scale=(0.8, 1, 1.15), coll=co), f'hand.{s}')
        P(C.sphere(f'{name}_thumb.{s}', 0.022, (0.26 * sx, -0.05, 0.82), m=skin, seg=6, rings=4, coll=co), f'hand.{s}')
    # --- head ------------------------------------------------------------------
    P(C.cyl(f'{name}_neck', 0.07, 0.14, (0, 0, 1.47), m=skin, verts=8, coll=co), 'neck')
    if cfg.get('face') == 'photo':
        from .photoface import PhotoFace
        face = PhotoFace(name, cfg)
        face.root.location = (0, -0.02, 1.68)
        C.set_bone_parent(face.root, rig, 'head')
        parts['face'] = face
    elif cfg.get('face') == 'hd':
        from .face import HDFace
        face = HDFace(name, cfg, scale=0.2)
        face.root.location = (0, -0.02, 1.68)
        C.set_bone_parent(face.root, rig, 'head')
        parts['face'] = face
    else:
        head = P(C.sphere(f'{name}_head', 0.19, (0, -0.02, 1.68), m=skin, seg=12, rings=8,
                          scale=(0.98, 0.95, 1.12), coll=co), 'head')
        P(C.cyl(f'{name}_nose', 0.042, 0.09, (0, -0.215, 1.665), rot=(90, 0, 0), m=skin, r2=0.018, verts=6, coll=co), 'head')
        for s, sx in (('L', 1), ('R', -1)):
            P(C.sphere(f'{name}_ear.{s}', 0.045, (0.19 * sx, -0.01, 1.68), m=skin, seg=6, rings=4,
                       scale=(0.45, 0.9, 1.3), coll=co), 'head')
            eye = P(C.sphere(f'{name}_eye.{s}', 0.037, (0.07 * sx, -0.165, 1.715), m=white, seg=8, rings=6,
                             scale=(1, 0.65, 1.05), coll=co), 'head')
            pup = P(C.sphere(f'{name}_pupil.{s}', 0.017, (0.07 * sx, -0.2, 1.71), m=black, seg=6, rings=4,
                             scale=(1, 0.6, 1), coll=co), 'head')
            brow = P(C.box(f'{name}_brow.{s}', (0.075, 0.025, 0.02), (0.075 * sx, -0.2, 1.765),
                           m=C.mat(f'{name}_brows', cfg.get('brows', '#202020')), coll=co), f'brow.{s}')
            parts[f'eye.{s}'] = eye
            parts[f'pupil.{s}'] = pup
            parts[f'brow.{s}'] = brow
        mouth = P(C.sphere(f'{name}_mouth', 0.045, (0, -0.19, 1.585), m=mouth_m, seg=8, rings=5,
                           scale=(1.2, 0.45, 0.45), coll=co), 'jaw')
        parts['mouth'] = mouth
        if cfg.get('mustache'):
            P(C.box(f'{name}_mustache', (0.15, 0.05, 0.035), (0, -0.205, 1.618), m=C.mat(f'{name}_must', cfg['mustache']),
                    taper=(0.7, 0.9), coll=co), 'head')
        beard = cfg.get('beard')
        if beard == 'long_white':
            bm = C.mat(f'{name}_beard', '#eeeeee')
            P(C.cyl(f'{name}_beard', 0.07, 0.56, (0, -0.15, 1.33), m=bm, r2=0.18, verts=9,
                    scale=(1, 0.62, 1), coll=co), 'jaw')
            P(C.sphere(f'{name}_cheekbeard', 0.17, (0, -0.07, 1.56), m=bm, seg=10, rings=6,
                       scale=(1.08, 0.82, 0.55), coll=co), 'jaw')
        elif beard == 'short_black':
            P(C.sphere(f'{name}_beard', 0.17, (0, -0.06, 1.55), m=C.mat(f'{name}_beard', '#1c1714'), seg=10, rings=6,
                       scale=(1.08, 0.85, 0.6), coll=co), 'jaw')
        if cfg.get('glasses'):
            gl = C.mat('glasses', '#0c0c0c')
            for s, sx in (('L', 1), ('R', -1)):
                fr = C.torus_rect(f'{name}_lens.{s}', 0.115, 0.075, 0.016, (0.075 * sx, -0.212, 1.712), m=gl, coll=co)
                P(fr, 'head')
                P(C.box(f'{name}_temple.{s}', (0.012, 0.2, 0.012), (0.18 * sx, -0.12, 1.735), m=gl, coll=co), 'head')
            P(C.box(f'{name}_bridge', (0.04, 0.012, 0.012), (0, -0.212, 1.725), m=gl, coll=co), 'head')
        cap = cfg.get('cap')
        if cap == 'tall_black':
            cm = C.mat('cap_black', '#151515')
            P(C.cyl(f'{name}_cap', 0.168, 0.17, (0, 0.0, 1.86), m=cm, r2=0.158, verts=12,
                    scale=(1, 0.97, 1), coll=co), 'head')
            P(C.cyl(f'{name}_captop', 0.158, 0.02, (0, 0.0, 1.95), m=C.mat('cap_top', '#262626'), verts=12, coll=co), 'head')
        elif cap == 'white_topi':
            P(C.sphere(f'{name}_cap', 0.17, (0, 0.0, 1.81), m=C.mat('topi', '#f2f2f2'), seg=10, rings=6,
                       scale=(1, 0.97, 0.55), coll=co), 'head')
        elif cap == 'hair':
            P(C.sphere(f'{name}_hair', 0.192, (0, 0.01, 1.74), m=C.mat(f'{name}_hair', cfg.get('hair', '#151210')),
                       seg=10, rings=6, scale=(1.0, 0.98, 0.9), coll=co), 'head')
        if cfg.get('hair') and cap == 'tall_black':
            hm = C.mat(f'{name}_hairs', cfg['hair'])
            for s, sx in (('L', 1), ('R', -1)):
                P(C.box(f'{name}_sidehair.{s}', (0.03, 0.12, 0.09), (0.185 * sx, 0.04, 1.75), m=hm, coll=co), 'head')

    if cfg.get('scarf'):
        P(C.box(f'{name}_scarf', (0.12, 0.05, 0.5), (0.16, -0.02, 1.2), m=C.mat(f'{name}_scarf', cfg['scarf']),
                rot=(0, -8, 0), coll=co), 'spine')

    rig.location = loc
    rig.rotation_euler = (0, 0, math.radians(heading))
    actor = Actor(rig, parts, cfg)
    actor.face = parts.get('face')
    return actor


class Actor:
    """Collects pose keys per frame, then bakes them into the rig."""

    def __init__(self, rig, parts, cfg):
        self.rig, self.parts, self.cfg = rig, parts, cfg
        self.bone_keys = {}     # bone -> {frame: (x,y,z) degrees}
        self.bone_locs = {}     # bone -> {frame: (x,y,z)}
        self.root_keys = {}     # frame -> (x, y, z, heading)
        self.part_scale = {}    # part name -> {frame: s}
        self.face = None        # acting face (PhotoFace / HDFace), driven by facedrive at bake time
        self.face_expr = []     # (frame, kind, ramp)
        self.face_talk = []     # (start, env, gain, urdu text)
        self.face_range = None  # (f0, f1) to bake the face over

    # ---- low level -----------------------------------------------------------
    def rot(self, frame, bone, xyz):
        self.bone_keys.setdefault(bone, {})[frame] = tuple(xyz)

    def bloc(self, frame, bone, xyz):
        self.bone_locs.setdefault(bone, {})[frame] = tuple(xyz)

    def pose(self, frame, pose):
        for bone, xyz in pose.items():
            self.rot(frame, bone, xyz)

    def at(self, frame, x, y, z=0.0, heading=0.0, pitch=0.0, roll=0.0):
        self.root_keys[frame] = (x, y, z, heading, pitch, roll)

    def scale_part(self, frame, part, s):
        self.part_scale.setdefault(part, {})[frame] = s

    # ---- bake ---------------------------------------------------------------------
    def bake(self):
        rig = self.rig
        for f, (x, y, z, h, p, r) in sorted(self.root_keys.items()):
            rig.location = (x, y, z)
            rig.keyframe_insert('location', frame=f)
            rig.rotation_euler = (math.radians(p), math.radians(r), math.radians(h))
            rig.keyframe_insert('rotation_euler', frame=f)
        for bone, keys in self.bone_keys.items():
            pb = rig.pose.bones[bone]
            for f, xyz in sorted(keys.items()):
                pb.rotation_euler = [math.radians(a) for a in xyz]
                pb.keyframe_insert('rotation_euler', frame=f)
        for bone, keys in self.bone_locs.items():
            pb = rig.pose.bones[bone]
            for f, xyz in sorted(keys.items()):
                pb.location = xyz
                pb.keyframe_insert('location', frame=f)
        for part, keys in self.part_scale.items():
            ob = self.parts[part]
            base = ob.scale.copy()
            for f, s in sorted(keys.items()):
                ob.scale = (base[0] * s, base[1] * s, base[2] * s)
                ob.keyframe_insert('scale', frame=f)
        if self.face is not None and self.face_range:
            from . import facedrive
            facedrive.bake(self, *self.face_range)
